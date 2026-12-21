from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(".")
HTML = ROOT / "app/src/main/assets/index.html"
GRADLE = ROOT / "app/build.gradle"
ACTIVITY = ROOT / "app/src/main/java/com/sarpi/roomcare/MainActivity.kt"
BRIDGE_FILE = ROOT / "app/src/main/java/com/sarpi/roomcare/NuqtaCardOcrBridge.kt"
MAIN_CPP = ROOT / "app/src/main/cpp"
MAIN_JAVA = ROOT / "app/src/main/java/ai/nuqta/ocr"
NUQTA_CORE = ROOT / "app/src/main/nuqta-core"
MARKER = "SARPI-NUQTA-ARABIC-OCR-0.89B-LOCAL-V24"
LLAMA_COMMIT = "5aeac37a35b44fde4bdffaec9159f2fcb253b622"

html = HTML.read_text(encoding="utf-8")
if MARKER in html:
    raise SystemExit("Nuqta V22 is already applied.")
for required in (
    "SARPI-WORKER-PPOCRV5-ARABIC-MOBILE-V23",
    "SARPI-KEY-CABINET-INTERACTIVE-LEDS-V21",
):
    if required not in html:
        raise SystemExit("Required scanner/key-cabinet base marker missing: " + required)

def run(args, **kwargs):
    subprocess.run(args, check=True, **kwargs)

# Fetch the official Nuqta Android source and its tested llama.cpp revision.
# The 765 MB model weights are downloaded by the app only after user consent.
nuqta_repo = Path("/tmp/SARPI-Nuqta-OCR")
if not nuqta_repo.exists():
    run(["git", "clone", "--filter=blob:none", "--no-checkout",
         "https://github.com/SalahAlHaismawi/nuqta-ocr.git", str(nuqta_repo)])
run(["git", "-C", str(nuqta_repo), "fetch", "--depth", "1", "origin", "main"])
run(["git", "-C", str(nuqta_repo), "checkout", "--detach", "FETCH_HEAD"])

llama_repo = MAIN_CPP / "vendor/llama.cpp"
llama_repo.parent.mkdir(parents=True, exist_ok=True)
if not llama_repo.exists():
    run(["git", "clone", "--filter=blob:none", "--no-checkout",
         "https://github.com/ggml-org/llama.cpp.git", str(llama_repo)])
run(["git", "-C", str(llama_repo), "fetch", "--depth", "1", "origin", LLAMA_COMMIT])
run(["git", "-C", str(llama_repo), "checkout", "--detach", "FETCH_HEAD"])
if not (llama_repo / "CMakeLists.txt").is_file():
    raise SystemExit("Pinned llama.cpp source is incomplete.")

NUQTA_CORE.mkdir(parents=True, exist_ok=True)
MAIN_CPP.mkdir(parents=True, exist_ok=True)
MAIN_JAVA.mkdir(parents=True, exist_ok=True)
copies = {
    nuqta_repo / "apps/core/nuqta_core.cpp": NUQTA_CORE / "nuqta_core.cpp",
    nuqta_repo / "apps/core/nuqta_core.h": NUQTA_CORE / "nuqta_core.h",
    nuqta_repo / "apps/android/app/src/main/cpp/nuqta_jni.cpp": MAIN_CPP / "nuqta_jni.cpp",
    nuqta_repo / "apps/android/app/src/main/java/ai/nuqta/ocr/Engine.kt": MAIN_JAVA / "Engine.kt",
    nuqta_repo / "apps/android/app/src/main/java/ai/nuqta/ocr/ModelStore.kt": MAIN_JAVA / "ModelStore.kt",
    nuqta_repo / "LICENSE": ROOT / "app/src/main/assets/licenses/NUQTA-OCR-APACHE-2.0.txt",
    llama_repo / "LICENSE": ROOT / "app/src/main/assets/licenses/LLAMA-CPP-MIT.txt",
}
for source, target in copies.items():
    if not source.is_file():
        raise SystemExit("Missing upstream Nuqta/llama file: " + str(source))
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)

# The complete model files are downloaded and published by the APK release workflow.
# ModelStore uses the same permanent release so first-use downloads work on the phone.
store_path = MAIN_JAVA / "ModelStore.kt"
store_text = store_path.read_text(encoding="utf-8")
hf_base = 'private val base = "https://huggingface.co/SalahALHaismawi/Nuqta-Arabic-OCR-0.8B-GGUF/resolve/main/"'
release_base = 'private val base = "https://github.com/hasnimakaoui526-sketch/SARPI-RoomCare/releases/download/sarpi-roomcare-latest/"'
if store_text.count(hf_base) != 1:
    raise SystemExit("Nuqta model download URL changed unexpectedly.")
store_text = store_text.replace(hf_base, release_base, 1)
store_path.write_text(store_text, encoding="utf-8")

# Add a native unload method so model weights are freed after each scan.
engine_path = MAIN_JAVA / "Engine.kt"
engine = engine_path.read_text(encoding="utf-8")
read_decl = "    private external fun nativeRead(rgb: ByteArray, w: Int, h: Int, prompt: String, maxTokens: Int, l: Listener): String?\n"
if read_decl not in engine:
    raise SystemExit("Nuqta Engine JNI read declaration changed upstream.")
if "private external fun nativeUnload()" not in engine:
    engine = engine.replace(read_decl, read_decl + "    private external fun nativeUnload()\n", 1)
unload_anchor = "    val PROMPTS = linkedMapOf("
if "fun unload()" not in engine:
    if unload_anchor not in engine:
        raise SystemExit("Nuqta Engine unload insertion point missing.")
    engine = engine.replace(
        unload_anchor,
        "    fun unload() { if (isLoaded) { runCatching { nativeUnload() }; isLoaded = false } }\n\n" + unload_anchor,
        1
    )
engine = engine.replace(
    "return freqs.count { it >= top * 0.75 }.coerceIn(2, 6)",
    "return freqs.count { it >= top * 0.75 }.coerceIn(2, 3)",
    1
)
engine_path.write_text(engine, encoding="utf-8")

jni_path = MAIN_CPP / "nuqta_jni.cpp"
jni = jni_path.read_text(encoding="utf-8")
if "Java_ai_nuqta_ocr_Engine_nativeUnload" not in jni:
    jni += """

extern "C" JNIEXPORT void JNICALL
Java_ai_nuqta_ocr_Engine_nativeUnload(JNIEnv *, jobject) {
    nuqta::unload();
}
"""
jni_path.write_text(jni, encoding="utf-8")

# The CMake root is placed beside the llama.cpp source in this Android module.
dollar = chr(36)
cmake = f'''cmake_minimum_required(VERSION 3.22)
project(nuqta LANGUAGES C CXX)
set(CMAKE_CXX_STANDARD 17)

if(ANDROID_ABI STREQUAL "arm64-v8a")
    set(GGML_SYSTEM_ARCH "ARM")
    set(GGML_CPU_KLEIDIAI ON)
endif()

set(LLAMA_SRC "{dollar}{{CMAKE_CURRENT_LIST_DIR}}/vendor/llama.cpp")
set(NUQTA_CORE_DIR "{dollar}{{CMAKE_CURRENT_LIST_DIR}}/../nuqta-core")
if(NOT EXISTS "{dollar}{{LLAMA_SRC}}/CMakeLists.txt")
    message(FATAL_ERROR "Pinned llama.cpp source is missing.")
endif()
add_subdirectory("{dollar}{{LLAMA_SRC}}" build-llama)

add_library(nuqta SHARED "{dollar}{{NUQTA_CORE_DIR}}/nuqta_core.cpp" nuqta_jni.cpp)
target_include_directories(nuqta PRIVATE
    "{dollar}{{NUQTA_CORE_DIR}}"
    "{dollar}{{LLAMA_SRC}}/include"
    "{dollar}{{LLAMA_SRC}}/ggml/include"
    "{dollar}{{LLAMA_SRC}}/tools/mtmd"
)
target_link_libraries(nuqta llama mtmd ggml android log)
'''
(MAIN_CPP / "CMakeLists.txt").write_text(cmake, encoding="utf-8")

# Configure the Groovy Android module for Nuqta's supported 64-bit Android runtime.
g = GRADLE.read_text(encoding="utf-8")

def block_bounds(source, name, start=0):
    match = re.search(r"\b" + re.escape(name) + r"\s*\{", source[start:])
    if not match:
        return None
    open_at = start + match.end() - 1
    depth = 0
    quote = None
    escaped = False
    for i in range(open_at, len(source)):
        ch = source[i]
        if quote:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
            continue
        if ch in ("'", '"'):
            quote = ch
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return (match.start() + start, open_at, i)
    raise SystemExit("Unbalanced Gradle block: " + name)

android = block_bounds(g, "android")
if not android:
    raise SystemExit("Android Gradle block missing.")
if not re.search(r"\bndkVersion\b", g[android[1]:android[2]]):
    g = g[:android[1] + 1] + '\n    ndkVersion "28.2.13676358"\n' + g[android[1] + 1:]

android = block_bounds(g, "android")
default = block_bounds(g, "defaultConfig", android[1])
if not default:
    raise SystemExit("Gradle defaultConfig block missing.")
body = g[default[1] + 1:default[2]]
sdk_match = re.search(r"\bminSdk(?:Version)?\s+\d+", body)
if sdk_match:
    body = body[:sdk_match.start()] + "minSdk 28" + body[sdk_match.end():]
else:
    body = "\n        minSdk 28\n" + body
if re.search(r"\babiFilters\b", body):
    body = re.sub(r"\babiFilters\b[^\n}]*", "abiFilters 'arm64-v8a'", body, count=1)
else:
    body = "\n        ndk { abiFilters 'arm64-v8a' }\n" + body
native_args = r'''        externalNativeBuild {
            cmake {
                arguments "-DCMAKE_BUILD_TYPE=Release",
                    "-DBUILD_SHARED_LIBS=ON",
                    "-DLLAMA_BUILD_COMMON=OFF",
                    "-DLLAMA_BUILD_TOOLS=OFF",
                    "-DLLAMA_BUILD_EXAMPLES=OFF",
                    "-DLLAMA_BUILD_TESTS=OFF",
                    "-DLLAMA_BUILD_SERVER=OFF",
                    "-DLLAMA_BUILD_MTMD=ON",
                    "-DLLAMA_OPENSSL=OFF",
                    "-DLLAMA_CURL=OFF",
                    "-DGGML_NATIVE=OFF",
                    "-DGGML_BACKEND_DL=ON",
                    "-DGGML_CPU_ALL_VARIANTS=ON",
                    "-DGGML_LLAMAFILE=OFF",
                    "-DGGML_OPENMP=ON"
            }
        }
'''
if "LLAMA_BUILD_MTMD" not in body:
    body = body + "\n" + native_args
g = g[:default[1] + 1] + body + g[default[2]:]

android = block_bounds(g, "android")
android_body = g[android[1] + 1:android[2]]
if 'path file("src/main/cpp/CMakeLists.txt")' not in android_body:
    android_native = r'''
    externalNativeBuild {
        cmake {
            path file("src/main/cpp/CMakeLists.txt")
            version "3.31.6"
        }
    }
'''
    g = g[:android[2]] + android_native + g[android[2]:]
if "useLegacyPackaging" not in g:
    android = block_bounds(g, "android")
    g = g[:android[2]] + '\n    packagingOptions { jniLibs { useLegacyPackaging true } }\n' + g[android[2]:]
if 'path file("src/main/cpp/CMakeLists.txt")' not in g:
    raise SystemExit("Gradle CMake path is not configured; refusing a Kotlin-only Nuqta build.")
if "LLAMA_BUILD_MTMD" not in g:
    raise SystemExit("Gradle llama.cpp CMake arguments are missing.")
if 'ndkVersion "28.2.13676358"' not in g:
    raise SystemExit("Android NDK 28.2 is not configured.")
GRADLE.write_text(g, encoding="utf-8")

activity = ACTIVITY.read_text(encoding="utf-8")
anchor = 'webView.addJavascriptInterface(PaddleCardOcrBridge(this, webView), "PaddleCardOCR")'
attach = 'webView.addJavascriptInterface(NuqtaCardOcrBridge(this, webView), "NuqtaOCR")'
if attach not in activity:
    if anchor not in activity:
        raise SystemExit("Paddle OCR bridge attachment point missing in MainActivity.")
    activity = activity.replace(anchor, anchor + "\n        " + attach, 1)
ACTIVITY.write_text(activity, encoding="utf-8")

bridge = r'''package com.sarpi.roomcare

import ai.nuqta.ocr.Engine
import ai.nuqta.ocr.ModelStore
import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.util.Base64
import android.webkit.JavascriptInterface
import android.webkit.WebView
import org.json.JSONObject
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock

class NuqtaCardOcrBridge(context: Context, private val webView: WebView) {
    private val appContext = context.applicationContext
    private val store = ModelStore(appContext)
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private val inferenceMutex = Mutex()

    @JavascriptInterface
    fun isModelReady(): Boolean = store.ready()

    @JavascriptInterface
    fun downloadModel(callbackId: String) {
        if (store.ready()) {
            deliverDownload(callbackId, "")
            return
        }
        scope.launch {
            try {
                withContext(Dispatchers.IO) {
                    store.download { done ->
                        val progress = "window.sarpiNuqtaDownloadProgress && window.sarpiNuqtaDownloadProgress(" +
                            JSONObject.quote(callbackId) + "," + done + "," + store.totalBytes + ")"
                        webView.post { webView.evaluateJavascript(progress, null) }
                    }
                }
                deliverDownload(callbackId, "")
            } catch (error: Throwable) {
                deliverDownload(callbackId, error.message ?: "Nuqta model download failed")
            }
        }
    }

    @JavascriptInterface
    fun recognizeCard(dataUrl: String, callbackId: String) {
        if (!store.ready()) {
            deliverRecognition(callbackId, "", "Nuqta model is not downloaded")
            return
        }
        scope.launch {
            try {
                val text = inferenceMutex.withLock {
                    withContext(Dispatchers.IO) {
                        if (!Engine.isLoaded) {
                            val loadError = Engine.load(
                                store.model.absolutePath,
                                store.mmproj.absolutePath,
                                appContext.applicationInfo.nativeLibraryDir
                            )
                            if (loadError != null) throw IllegalStateException(loadError)
                        }

                        val payload = dataUrl.substringAfter(",", dataUrl)
                        val bytes = Base64.decode(payload, Base64.DEFAULT)
                        if (bytes.isEmpty()) throw IllegalArgumentException("Invalid card image")
                        val source = BitmapFactory.decodeByteArray(bytes, 0, bytes.size)
                            ?: throw IllegalArgumentException("Cannot decode card image")
                        var prepared: Bitmap? = null
                        try {
                            prepared = Engine.prepare(source, 2.4)
                            val output = StringBuilder()
                            val listener = object : Engine.Listener {
                                override fun onStage(stage: Int) {
                                    val message = if (stage == 0) "reading" else "writing"
                                    val script = "window.sarpiNuqtaStage && window.sarpiNuqtaStage(" +
                                        JSONObject.quote(callbackId) + "," + JSONObject.quote(message) + ")"
                                    webView.post { webView.evaluateJavascript(script, null) }
                                }
                                override fun onText(piece: String): Boolean {
                                    output.append(piece)
                                    return true
                                }
                                override fun onDone(imageTokens: Int, outTokens: Int, encodeS: Double, genS: Double) {}
                            }
                            val prompt = "Transcribe all visible text on this identity card exactly as written, including Arabic and French or Latin text, labels, and numbers. Preserve the original reading order and line breaks. Do not translate, infer, correct, or invent any text. Output only the transcription."
                            val readError = Engine.read(prepared, prompt, listener)
                            if (readError != null) throw IllegalStateException(readError)
                            output.toString().trim()
                        } finally {
                            if (prepared != null && prepared !== source) prepared.recycle()
                            source.recycle()
                        }
                    }
                }
                deliverRecognition(callbackId, text, "")
            } catch (error: Throwable) {
                deliverRecognition(callbackId, "", error.message ?: "Nuqta recognition failed")
            } finally {
                withContext(Dispatchers.IO) {
                    runCatching { Engine.unload() }
                }
            }
        }
    }

    private fun deliverDownload(callbackId: String, error: String) {
        val script = "window.sarpiNuqtaDownloadDone && window.sarpiNuqtaDownloadDone(" +
            JSONObject.quote(callbackId) + "," + JSONObject.quote(error) + ")"
        webView.post { webView.evaluateJavascript(script, null) }
    }

    private fun deliverRecognition(callbackId: String, text: String, error: String) {
        val script = "window.sarpiNuqtaOcrDone && window.sarpiNuqtaOcrDone(" +
            JSONObject.quote(callbackId) + "," + JSONObject.quote(text) + "," +
            JSONObject.quote(error) + ")"
        webView.post { webView.evaluateJavascript(script, null) }
    }
}
'''
BRIDGE_FILE.write_text(bridge, encoding="utf-8")

js_anchor = " const sarpiPaddleOcrWaiters=new Map();"
js_bridge = r'''
 const sarpiNuqtaWaiters=new Map();
 const sarpiNuqtaDownloadWaiters=new Map();
 window.sarpiNuqtaOcrDone=function(id,text,error){
  const pending=sarpiNuqtaWaiters.get(String(id));if(!pending)return;
  sarpiNuqtaWaiters.delete(String(id));clearTimeout(pending.timer);
  if(error&&$('nw-ocr-status'))$('nw-ocr-status').textContent='تعذر تشغيل Nuqta: '+String(error)+' · سيتم استخدام المحركات البديلة.';
  pending.resolve(error?'':String(text||'').trim());
 };
 window.sarpiNuqtaStage=function(id,stage){
  const label=stage==='reading'?'Nuqta يقرأ صورة البطاقة محلياً…':'Nuqta 0.89B يستخرج النص والحقول…';
  if($('nw-ocr-status'))$('nw-ocr-status').textContent=label;
  if($('nw-card-photo-status'))$('nw-card-photo-status').textContent=label;
 };
 window.sarpiNuqtaDownloadProgress=function(id,done,total){
  const p=sarpiNuqtaDownloadWaiters.get(String(id));if(!p)return;
  const pct=Math.max(0,Math.min(100,Math.round(Number(done||0)/Math.max(1,Number(total||1))*100)));
  if(p.bar)p.bar.style.width=pct+'%';
  if(p.label)p.label.textContent=(Number(done||0)/1048576).toFixed(0)+' / '+(Number(total||0)/1048576).toFixed(0)+' ميغابايت · '+pct+'٪';
 };
 window.sarpiNuqtaDownloadDone=function(id,error){
  const p=sarpiNuqtaDownloadWaiters.get(String(id));if(!p)return;
  sarpiNuqtaDownloadWaiters.delete(String(id));p.cleanup();
  p.resolve(!error);
 };
 async function sarpiEnsureNuqtaModel(){
  if(!window.NuqtaOCR||typeof window.NuqtaOCR.isModelReady!=='function')return false;
  try{if(window.NuqtaOCR.isModelReady())return true;}catch(_){return false;}
  return new Promise(resolve=>{
   const id='nuqta-download-'+Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,8);
   const overlay=document.createElement('div');
   overlay.id='sarpi-nuqta-download-dialog';
   overlay.style.cssText='position:fixed;inset:0;z-index:2147483000;background:rgba(3,5,9,.86);display:flex;align-items:center;justify-content:center;padding:18px;backdrop-filter:blur(9px)';
   overlay.innerHTML='<div style="width:min(440px,100%);background:linear-gradient(145deg,#171a20,#0b0e13);border:1px solid rgba(210,171,83,.48);border-radius:22px;padding:23px;box-shadow:0 24px 80px rgba(0,0,0,.65);color:#f5f0e5;text-align:right;direction:rtl"><div style="display:flex;align-items:center;gap:12px"><div style="width:46px;height:46px;border-radius:15px;background:linear-gradient(145deg,#d9b66a,#8d662b);display:grid;place-items:center;color:#16120a;font-weight:900;font-size:20px">N</div><div><div style="font-weight:900;font-size:18px">محرك Nuqta OCR العربي 0.89B</div><div style="color:#c9a85e;font-size:12px;margin-top:4px">قراءة محلية على الهاتف · دون رفع البطاقة</div></div></div><p style="color:#d1d0ca;line-height:1.8;font-size:14px;margin:18px 0 10px">لتفعيل محرك Nuqta العربي الأحدث لقراءة البطاقة، يلزم تنزيل ملفات النموذج مرة واحدة بحجم يقارب <b style="color:#e3c478">765 ميغابايت</b>. تُحفظ الملفات على هاتفك وتُقرأ البطاقة محلياً؛ لا تُرسل صورة العامل إلى أي خادم.</p><div style="color:#b9b7b0;font-size:12px;margin-bottom:15px">يفضّل استخدام Wi‑Fi وتوفير نحو 2 غيغابايت من الذاكرة العشوائية أثناء القراءة.</div><div style="height:7px;border-radius:9px;background:#292d34;overflow:hidden;margin:12px 0"><div id="sarpi-nuqta-download-bar" style="height:100%;width:0;background:linear-gradient(90deg,#96702f,#ebcf83);transition:width .2s"></div></div><div id="sarpi-nuqta-download-label" style="color:#c8b98f;font-size:12px;margin-bottom:17px">لم يبدأ التنزيل بعد.</div><div style="display:flex;gap:9px"><button id="sarpi-nuqta-fallback" style="flex:1;padding:12px 9px;border-radius:12px;border:1px solid #555b64;background:#1c222b;color:#eee;font-weight:700">المتابعة بالمحرك الحالي</button><button id="sarpi-nuqta-download" style="flex:1.2;padding:12px 9px;border:0;border-radius:12px;background:linear-gradient(135deg,#e3c477,#a77b34);color:#18130a;font-weight:900">تنزيل النموذج</button></div><div style="color:#8c9098;font-size:11px;margin-top:12px">يمكن إلغاء التنزيل؛ وسيواصل التطبيق استخدام PaddleOCR وML Kit وTesseract.</div></div>';
   document.body.appendChild(overlay);
   const bar=overlay.querySelector('#sarpi-nuqta-download-bar'),label=overlay.querySelector('#sarpi-nuqta-download-label'),download=overlay.querySelector('#sarpi-nuqta-download'),fallback=overlay.querySelector('#sarpi-nuqta-fallback');
   let settled=false,busy=false;
   const finish=value=>{if(settled)return;settled=true;overlay.remove();resolve(value);};
   fallback.onclick=()=>finish(false);
   const cleanup=()=>{overlay.remove();};
   download.onclick=()=>{
    if(busy)return;busy=true;download.disabled=true;fallback.disabled=true;
    download.textContent='جارٍ التنزيل…';label.textContent='بدء تنزيل ملفات النموذج…';
    sarpiNuqtaDownloadWaiters.set(id,{bar,label,resolve:value=>finish(value),cleanup});
    try{window.NuqtaOCR.downloadModel(id)}catch(error){sarpiNuqtaDownloadWaiters.delete(id);finish(false)}
   };
  });
 }
 async function sarpiRunNuqtaCardOcr(cardCanvas){
  if(!cardCanvas||!cardCanvas.width||!cardCanvas.height)return '';
  if(!await sarpiEnsureNuqtaModel())return '';
  const maxSide=2400,scale=Math.min(1,maxSide/Math.max(cardCanvas.width,cardCanvas.height));
  const image=document.createElement('canvas');
  image.width=Math.max(1,Math.round(cardCanvas.width*scale));
  image.height=Math.max(1,Math.round(cardCanvas.height*scale));
  const ctx=image.getContext('2d');if(!ctx)return '';
  ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
  ctx.drawImage(cardCanvas,0,0,image.width,image.height);
  const dataUrl=image.toDataURL('image/jpeg',.94);
  return new Promise(resolve=>{
   const id='nuqta-'+Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,8);
   const timer=setTimeout(()=>{sarpiNuqtaWaiters.delete(id);resolve('')},600000);
   sarpiNuqtaWaiters.set(id,{resolve,timer});
   try{window.NuqtaOCR.recognizeCard(dataUrl,id)}
   catch(error){clearTimeout(timer);sarpiNuqtaWaiters.delete(id);resolve('')}
  });
 }
'''
if js_anchor not in html:
    raise SystemExit("V18 Paddle OCR JavaScript insertion point missing.")
html = html.replace(js_anchor, js_bridge + "\n" + js_anchor, 1)

# Replace the current OCR engine stage by its stable boundaries. V18 has
# changed formatting between builds, so do not depend on an exact multi-line
# text match. Keep the current result-selection/fallback code after the gate.
analyzer_at = html.find("window.sarpiAnalyzeWorkerCard=async function")
results_at = html.find("const results=[];", analyzer_at)
fallback_at = html.find("const needFallback=", results_at)
if analyzer_at < 0 or results_at < analyzer_at or fallback_at < results_at:
    raise SystemExit("Could not locate current OCR pipeline boundaries.")
stage_start = html.rfind("\n", 0, results_at) + 1
fallback_end = html.find(";", fallback_at) + 1
if fallback_end <= fallback_at:
    raise SystemExit("Current OCR fallback gate is incomplete.")
new_stage = """  const results=[];
   const nuqtaText=await sarpiRunNuqtaCardOcr(full);
   if(nuqtaText)results.push({raw:nuqtaText,confidence:99,engine:'Nuqta Arabic OCR 0.89B local'});
   let merged=consensus(results);
   if(!merged.givenNames||!merged.surname){
    const focusedNuqtaText=await sarpiRunNuqtaCardOcr(textRegion);
    if(focusedNuqtaText)results.push({raw:focusedNuqtaText,confidence:99,engine:'Nuqta Arabic OCR focused name crop'});
    merged=consensus(results);
   }
   const paddleText=await sarpiRunPaddleCardOcr(full);
   if(paddleText)results.push({raw:paddleText,confidence:98,engine:'PaddleOCR PP-OCRv5 Arabic Mobile'});
   merged=consensus(results);
   if(!merged.givenNames||!merged.surname){
    const focusedPaddleText=await sarpiRunPaddleCardOcr(textRegion);
    if(focusedPaddleText)results.push({raw:focusedPaddleText,confidence:98,engine:'PaddleOCR PP-OCRv5 Arabic Mobile focused crop'});
    merged=consensus(results);
   }
   if(!merged.givenNames||!merged.surname||!merged.nationalId||!merged.cardNumber){
    const nativeText=await sarpiRunNativeCardOcr(card);
    if(nativeText)results.push({raw:nativeText,confidence:96,engine:'ML Kit 19.0.2 fallback'});
    merged=consensus(results);
   }
   const needFallback=!merged.givenNames||!merged.surname||!merged.nationalId||!merged.cardNumber;"""
html = html[:stage_start] + new_stage + html[fallback_end:]

html = html.replace(
    "/* SARPI-WORKER-PPOCRV5-ARABIC-MOBILE-V23 */",
    "/* SARPI-WORKER-PPOCRV5-ARABIC-MOBILE-V23 */\n/* " + MARKER + " */",
    1
)
required_js = [
    "sarpiEnsureNuqtaModel",
    "sarpiRunNuqtaCardOcr",
    "NuqtaOCR.recognizeCard",
    "Nuqta Arabic OCR 0.89B local",
    "sarpiNuqtaDownloadProgress",
    "SARPI-NUQTA-ARABIC-OCR-0.89B-LOCAL-V24",
    "PaddleOCR PP-OCRv5 Arabic Mobile",
    "engine:'ML Kit 19.0.2 fallback'",
]
missing = [item for item in required_js if item not in html]
if missing:
    raise SystemExit("Nuqta scanner integration validation failed: " + repr(missing))
HTML.write_text(html, encoding="utf-8")

manifest = ROOT / "app/src/main/AndroidManifest.xml"
manifest_text = manifest.read_text(encoding="utf-8")
if "android.permission.INTERNET" not in manifest_text:
    manifest_text = manifest_text.replace(
        "<application",
        '<uses-permission android:name="android.permission.INTERNET" />\n    <application',
        1
    )
manifest.write_text(manifest_text, encoding="utf-8")

# Bump the release and preserve the existing SARPI signing identity.
g = GRADLE.read_text(encoding="utf-8")
code_match = re.search(r"\bversionCode\s+(\d+)", g)
if not code_match:
    raise SystemExit("Could not read current Android versionCode.")
next_code = max(int(code_match.group(1)) + 1, 4016)
g = g[:code_match.start(1)] + str(next_code) + g[code_match.end(1):]
name_match = re.search(r"\bversionName\s+['\"]([^'\"]+)['\"]", g)
if not name_match:
    raise SystemExit("Could not read current Android versionName.")
g = g[:name_match.start(1)] + "4.8.8" + g[name_match.end(1):]
GRADLE.write_text(g, encoding="utf-8")

activity = ACTIVITY.read_text(encoding="utf-8")
checks = [
    ("Nuqta bridge attached once", activity.count(attach) == 1),
    ("Native unload exported", "Java_ai_nuqta_ocr_Engine_nativeUnload" in jni_path.read_text(encoding="utf-8")),
    ("Nuqta native core copied", (NUQTA_CORE / "nuqta_core.cpp").is_file()),
    ("ModelStore copied", (MAIN_JAVA / "ModelStore.kt").is_file()),
    ("ModelStore downloads from SARPI release", "releases/download/sarpi-roomcare-latest/" in (MAIN_JAVA / "ModelStore.kt").read_text(encoding="utf-8")),
    ("CMake source present", (MAIN_CPP / "CMakeLists.txt").is_file()),
    ("arm64 only configured", "abiFilters 'arm64-v8a'" in GRADLE.read_text(encoding="utf-8")),
]
for label, okay in checks:
    print(("PASS" if okay else "FAIL") + ": " + label)
    if not okay:
        raise SystemExit("Nuqta Android integration check failed: " + label)

nuqta_commit = subprocess.check_output(
    ["git", "-C", str(nuqta_repo), "rev-parse", "HEAD"], text=True
).strip()
print("PASS: latest Nuqta Arabic OCR 0.89B Android model integrated; first-use download is resumable.")
print("NUQTA_SOURCE_COMMIT=" + nuqta_commit)
print("LLAMA_CPP_COMMIT=" + LLAMA_COMMIT)
print("RELEASE_VERSION=4.8.8")
print("MODEL_DOWNLOAD_BYTES=764582208")
