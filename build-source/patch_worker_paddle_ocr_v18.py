from pathlib import Path
import shutil
import subprocess
import re

ROOT = Path(".")
HTML = ROOT / "app/src/main/assets/index.html"
GRADLE = ROOT / "app/build.gradle"
ACTIVITY = ROOT / "app/src/main/java/com/sarpi/roomcare/MainActivity.kt"
BRIDGE_FILE = ROOT / "app/src/main/java/com/sarpi/roomcare/PaddleCardOcrBridge.kt"
MARKER = "SARPI-WORKER-PADDLE-OCR-V6-SMALL-V18"
PADDLE_COMMIT = "5cf92330404ea5860077b488557bdce2268e980e"
SDK_SOURCE_REL = "deploy/ppocr-android/ppocr-sdk/src/main/java"

html = HTML.read_text(encoding="utf-8")
if MARKER in html:
    raise SystemExit("PaddleOCR V18 already applied")
if "SARPI-WORKER-NATIVE-MLKIT-OCR-19-0-2-V17" not in html:
    raise SystemExit("V17 native OCR base marker missing")

# Pull the official PaddleOCR Android SDK source at a fixed upstream commit.
repo = Path("/tmp/PaddleOCR-android-sdk")
if not repo.exists():
    subprocess.run([
        "git", "clone", "--filter=blob:none", "--no-checkout",
        "https://github.com/PaddlePaddle/PaddleOCR.git", str(repo)
    ], check=True)
subprocess.run(["git", "-C", str(repo), "fetch", "--depth", "1", "origin", PADDLE_COMMIT], check=True)
subprocess.run(["git", "-C", str(repo), "sparse-checkout", "init", "--cone"], check=True)
subprocess.run(["git", "-C", str(repo), "sparse-checkout", "set", SDK_SOURCE_REL], check=True)
subprocess.run(["git", "-C", str(repo), "checkout", "--detach", "FETCH_HEAD"], check=True)

sdk_java = repo / SDK_SOURCE_REL / "com/paddle/ocr"
if not sdk_java.is_dir():
    raise SystemExit("Official PaddleOCR Android SDK Java sources were not found.")
kt_files = list(sdk_java.rglob("*.kt"))
if len(kt_files) < 15:
    raise SystemExit("PaddleOCR Android SDK source set is incomplete: " + str(len(kt_files)))
target_java = ROOT / "app/src/main/java/com/paddle/ocr"
shutil.copytree(sdk_java, target_java, dirs_exist_ok=True)

# Download the official PP-OCRv6 small ONNX detector and recognizer plus the
# matching recognition dictionary. Keep the models in APK assets for offline use.
assets = ROOT / "app/src/main/assets/models/ppocrv6"
det_dir = assets / "det"
rec_dir = assets / "rec"
det_dir.mkdir(parents=True, exist_ok=True)
rec_dir.mkdir(parents=True, exist_ok=True)
models = [
    ( "https://huggingface.co/PaddlePaddle/PP-OCRv6_small_det_onnx/resolve/main/inference.onnx",
      det_dir / "inference.onnx", 5_000_000 ),
    ( "https://huggingface.co/PaddlePaddle/PP-OCRv6_small_rec_onnx/resolve/main/inference.onnx",
      rec_dir / "inference.onnx", 10_000_000 ),
    ( "https://huggingface.co/PaddlePaddle/PP-OCRv6_small_rec_onnx/resolve/main/inference.yml",
      rec_dir / "inference.yml", 100_000 ),
]
for url, dest, minimum in models:
    subprocess.run([
        "curl", "-fL", "--retry", "5", "--retry-delay", "2",
        "--connect-timeout", "30", "--max-time", "600", url, "-o", str(dest)
    ], check=True)
    if not dest.exists() or dest.stat().st_size < minimum:
        raise SystemExit("Downloaded PaddleOCR model file is incomplete: " + str(dest))

# Add the dependencies required by the official Android SDK.
g = GRADLE.read_text(encoding="utf-8")
deps = [
    "implementation 'com.microsoft.onnxruntime:onnxruntime-android:1.21.1'",
    "implementation 'com.quickbirdstudios:opencv:4.5.3'",
    "implementation 'org.jetbrains.kotlinx:kotlinx-coroutines-android:1.9.0'",
    "implementation 'androidx.core:core-ktx:1.15.0'",
]
m = re.search(r"dependencies\s*\{", g)
if not m:
    raise SystemExit("Gradle dependencies block missing.")
end = g.find("}", m.end())
if end < 0:
    raise SystemExit("Gradle dependencies block is incomplete.")
missing = [d for d in deps if d not in g]
if missing:
    g = g[:end] + "".join("\n    " + d for d in missing) + "\n" + g[end:]
# Paddle's documented Android deployment target is API 26.
g, n = re.subn(r"minSdk\s+24\b", "minSdk 26", g, count=1)
if n != 1:
    raise SystemExit("Expected minSdk 24 base was not found; refusing an uncontrolled Gradle change.")
# Package only Android phone ABIs; omit x86/x86_64 emulator libraries.
default_config = re.search(r"defaultConfig\\s*\\{", g)
if not default_config:
    raise SystemExit("Gradle defaultConfig block missing.")
if "abiFilters" not in g:
    g = g[:default_config.end()] + "\\n        ndk { abiFilters 'arm64-v8a', 'armeabi-v7a' }" + g[default_config.end():]
GRADLE.write_text(g, encoding="utf-8")

# Native bridge: run PaddleOCR entirely on-device, load the bundled models once,
# serialize inference, and return detected lines to the existing JS parser.
bridge = r'''package com.sarpi.roomcare

import android.content.Context
import android.util.Base64
import android.webkit.JavascriptInterface
import android.webkit.WebView
import org.json.JSONObject
import com.paddle.ocr.EngineConfig
import com.paddle.ocr.PaddleOCR
import com.paddle.ocr.PaddleOCRConfig
import com.paddle.ocr.util.OpenCVUtils
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock

class PaddleCardOcrBridge(
    context: Context,
    private val webView: WebView
) {
    private val appContext = context.applicationContext
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private val inferenceMutex = Mutex()
    @Volatile private var paddle: PaddleOCR? = null

    @JavascriptInterface
    fun recognizeCard(dataUrl: String, callbackId: String) {
        if (dataUrl.isBlank()) {
            deliver(callbackId, "", "Empty card image")
            return
        }
        scope.launch {
            try {
                val text = inferenceMutex.withLock {
                    withContext(Dispatchers.IO) {
                        val payload = dataUrl.substringAfter(",", dataUrl)
                        val bytes = Base64.decode(payload, Base64.DEFAULT)
                        if (bytes.isEmpty()) throw IllegalArgumentException("Invalid card image")
                        val engine = paddle ?: run {
                            if (!OpenCVUtils.init(appContext)) {
                                throw IllegalStateException("OpenCV initialization failed")
                            }
                            PaddleOCR.create(
                                context = appContext,
                                config = PaddleOCRConfig(
                                    detThresh = 0.28f,
                                    detBoxThresh = 0.55f,
                                    detMaxSideLimit = 4000,
                                    recScoreThresh = 0.0f,
                                    recBatchSize = 1
                                ),
                                engineConfig = EngineConfig(numThreads = 4),
                                detModelAssetPath = "models/ppocrv6/det/inference.onnx",
                                recModelAssetPath = "models/ppocrv6/rec/inference.onnx",
                                recConfigAssetPath = "models/ppocrv6/rec/inference.yml"
                            ).also { paddle = it }
                        }
                        engine.recognize(bytes).results
                            .map { it.text.trim() }
                            .filter { it.isNotEmpty() }
                            .joinToString("\n")
                    }
                }
                deliver(callbackId, text, "")
            } catch (error: Exception) {
                deliver(callbackId, "", error.message ?: "PaddleOCR recognition failed")
            }
        }
    }

    private fun deliver(callbackId: String, text: String, error: String) {
        val script = "window.sarpiPaddleOcrDone && window.sarpiPaddleOcrDone(" +
            JSONObject.quote(callbackId) + "," +
            JSONObject.quote(text) + "," +
            JSONObject.quote(error) + ")"
        webView.post { webView.evaluateJavascript(script, null) }
    }
}
'''
BRIDGE_FILE.parent.mkdir(parents=True, exist_ok=True)
BRIDGE_FILE.write_text(bridge, encoding="utf-8")

# Attach the Paddle bridge beside the existing ML Kit bridge.
k = ACTIVITY.read_text(encoding="utf-8")
bridge_anchor = 'webView.addJavascriptInterface(NativeCardOcrBridge(this, webView), "NativeCardOCR")'
paddle_attach = 'webView.addJavascriptInterface(PaddleCardOcrBridge(this, webView), "PaddleCardOCR")'
if paddle_attach not in k:
    if bridge_anchor not in k:
        raise SystemExit("V17 NativeCardOCR bridge attachment anchor missing.")
    k = k.replace(bridge_anchor, bridge_anchor + "\n        " + paddle_attach, 1)
ACTIVITY.write_text(k, encoding="utf-8")

# JS callback and image transport from both camera and gallery paths.
js_bridge = r'''
 const sarpiPaddleOcrWaiters=new Map();
 window.sarpiPaddleOcrDone=function(id,text,error){
  const pending=sarpiPaddleOcrWaiters.get(String(id));
  if(!pending)return;
  sarpiPaddleOcrWaiters.delete(String(id));
  clearTimeout(pending.timer);
  pending.resolve(error?'':String(text||'').trim());
 };
 async function sarpiRunPaddleCardOcr(cardCanvas){
  if(!window.PaddleCardOCR||typeof window.PaddleCardOCR.recognizeCard!=='function')return '';
  if(!cardCanvas||!cardCanvas.width||!cardCanvas.height)return '';
  const maxSide=2600,scale=Math.min(1,maxSide/Math.max(cardCanvas.width,cardCanvas.height));
  const image=document.createElement('canvas');
  image.width=Math.max(1,Math.round(cardCanvas.width*scale));
  image.height=Math.max(1,Math.round(cardCanvas.height*scale));
  const ctx=image.getContext('2d');
  if(!ctx)return '';
  ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
  ctx.drawImage(cardCanvas,0,0,image.width,image.height);
  const dataUrl=image.toDataURL('image/jpeg',.96);
  return new Promise(resolve=>{
   const id='paddle-'+Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,8);
   const timer=setTimeout(()=>{sarpiPaddleOcrWaiters.delete(id);resolve('')},120000);
   sarpiPaddleOcrWaiters.set(id,{resolve,timer});
   try{window.PaddleCardOCR.recognizeCard(dataUrl,id)}
   catch(error){clearTimeout(timer);sarpiPaddleOcrWaiters.delete(id);resolve('')}
  });
 }
'''
js_anchor = " const sarpiNativeOcrWaiters=new Map();"
if js_anchor not in html:
    raise SystemExit("V17 JavaScript native OCR callback anchor missing.")
html = html.replace(js_anchor, js_bridge + "\n" + js_anchor, 1)

# PaddleOCR becomes the primary on-device detector/recognizer. Re-run it on a
# text-focused crop if names are missing; keep ML Kit and Tesseract as fallbacks.
old_stage = """  const results=[];
  const nativeText=await sarpiRunNativeCardOcr(card);
  if(nativeText)results.push({raw:nativeText,confidence:98,engine:'ML Kit 19.0.2'});
  let merged=consensus(results);
  const needFallback=!merged.givenNames||!merged.surname||!merged.nationalId;
  if(needFallback){"""
new_stage = """  const results=[];
  const paddleText=await sarpiRunPaddleCardOcr(full);
  if(paddleText)results.push({raw:paddleText,confidence:98,engine:'PaddleOCR PP-OCRv6 small'});
  let merged=consensus(results);
  if(!merged.givenNames||!merged.surname){
   const focusedPaddleText=await sarpiRunPaddleCardOcr(textRegion);
   if(focusedPaddleText)results.push({raw:focusedPaddleText,confidence:98,engine:'PaddleOCR PP-OCRv6 focused crop'});
   merged=consensus(results);
  }
  if(!merged.givenNames||!merged.surname||!merged.nationalId){
   const nativeText=await sarpiRunNativeCardOcr(card);
   if(nativeText)results.push({raw:nativeText,confidence:96,engine:'ML Kit 19.0.2 fallback'});
   merged=consensus(results);
  }
  const needFallback=!merged.givenNames||!merged.surname||!merged.nationalId;
  if(needFallback){"""
if old_stage not in html:
    raise SystemExit("V17 analyzer OCR stage anchor missing.")
html = html.replace(old_stage, new_stage, 1)

analyzer_at = html.find("window.sarpiAnalyzeWorkerCard=async function")
focused_worker_anchor = html.find("\n   const worker=await getFallbackWorker();\n   const nameZone=document.createElement('canvas');", analyzer_at)
focus_start = html.rfind("\n  if(!merged.givenNames||!merged.surname){", analyzer_at, focused_worker_anchor) + 1 if focused_worker_anchor >= 0 else -1
score_start = html.find("  const scored=results.map", focus_start)
if analyzer_at < 0 or focused_worker_anchor < 0 or focus_start < analyzer_at or score_start < 0:
    raise SystemExit("Focused name-recovery block bounds were not found.")
focus_block = """  if(!merged.givenNames||!merged.surname){
   const nameZone=document.createElement('canvas');
   const zx=Math.round(full.width*.24),zy=Math.round(full.height*.12);
   const zw=Math.max(1,Math.round(full.width*.73)),zh=Math.max(1,Math.round(full.height*.58));
   nameZone.width=zw;nameZone.height=zh;
   const zctx=nameZone.getContext('2d');
   if(zctx){
    zctx.drawImage(full,zx,zy,zw,zh,0,0,zw,zh);
    const focused=upscale(nameZone);
    const paddleNameText=await sarpiRunPaddleCardOcr(focused);
    if(paddleNameText)results.push({raw:paddleNameText,confidence:98,engine:'PaddleOCR PP-OCRv6 name crop'});
    merged=consensus(results);
    if(!merged.givenNames||!merged.surname){
     const worker=await getFallbackWorker();
     for(const psm of ['6','11']){
      await worker.setParameters({tessedit_pageseg_mode:psm,preserve_interword_spaces:'1',user_defined_dpi:'350'});
      const attempt=await worker.recognize(makeVariant(focused,1.55,psm==='11'));
      const raw=String(attempt?.data?.text||'').trim();
      if(raw)results.push({raw,confidence:Number(attempt?.data?.confidence)||0,engine:'Tesseract focused fallback'});
      merged=consensus(results);
      if(merged.givenNames&&merged.surname)break;
     }
    }
   }
  }
"""
html = html[:focus_start] + focus_block + html[score_start:]

# Avoid a secondary null access when every engine returns an empty result.
html = html.replace(
    "  const best=scored[0];",
    "  const best=scored[0]||{raw:'',confidence:0,data:parseCardText('')};",
    1
)

html = html.replace(
    "/* SARPI-WORKER-NAME-OCR-RECOVERY-V16 */",
    "/* SARPI-WORKER-NAME-OCR-RECOVERY-V16 */\n/* " + MARKER + " */",
    1
)

required = [
    "async function sarpiRunPaddleCardOcr",
    "PaddleOCR PP-OCRv6 small",
    "PaddleOCR PP-OCRv6 focused crop",
    "PaddleOCR PP-OCRv6 name crop",
    "sarpiPaddleOcrDone=function",
    "const nativeText=await sarpiRunNativeCardOcr(card)",
    "engine:'Tesseract focused fallback'",
    "if(!data.givenNames||!data.surname)",
]
missing = [item for item in required if item not in html]
if missing:
    raise SystemExit("PaddleOCR V18 source validation failed: " + repr(missing))

HTML.write_text(html, encoding="utf-8")
if "onnxruntime-android:1.21.1" not in GRADLE.read_text(encoding="utf-8"):
    raise SystemExit("ONNX Runtime dependency verification failed.")
if not BRIDGE_FILE.exists() or "PaddleOCR.create(" not in BRIDGE_FILE.read_text(encoding="utf-8"):
    raise SystemExit("Paddle native bridge verification failed.")
print("PASS: PP-OCRv6 small Android SDK + ONNX Runtime + OpenCV integrated; official models bundled; camera/gallery OCR uses Paddle first, focused name crops next, then ML Kit/Tesseract fallbacks.")
print("PADDLE_SDK_COMMIT=" + PADDLE_COMMIT)
print("PADDLE_MODEL_BYTES=" + ",".join(str(path.stat().st_size) for _, path, _ in models))
print("PADDLE_KOTLIN_FILES=" + str(len(kt_files)))
