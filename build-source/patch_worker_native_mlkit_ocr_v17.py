from pathlib import Path
import re

html = Path("app/src/main/assets/index.html")
s = html.read_text(encoding="utf-8")
MARKER = "SARPI-WORKER-NATIVE-MLKIT-OCR-19-0-2-V17"
if MARKER in s:
    raise SystemExit("V17 already applied")
for req in ("SARPI-WORKER-NEW-FORM-UNIFIED-SCAN-GALLERY-V15",
            "SARPI-WORKER-NAME-OCR-RECOVERY-V16"):
    if req not in s:
        raise SystemExit("Missing prior worker OCR patch: " + req)

# Fix the actual name-token issue: names on these MultiCatering cards are
# Latin-script values. Ignore Arabic noise tokens that OCR sometimes appends
# to a Latin name before the next field label.
old_word = "const word=/[A-Za-zÀ-ÖØ-öø-ÿ\\u0600-\\u06FF]{2,}(?:['’-][A-Za-zÀ-ÖØ-öø-ÿ\\u0600-\\u06FF]{2,})*/g;"
new_word = "const word=/[A-Za-zÀ-ÖØ-öø-ÿ]{2,}(?:['’-][A-Za-zÀ-ÖØ-öø-ÿ]{2,})*/g;"
if old_word not in s:
    raise SystemExit("Name token expression anchor missing")
s = s.replace(old_word, new_word, 1)

old_surname = r"const surname=extractLabelValue(/(?:\bN\s*O\s*M\b|\bNOM\b|\bSURNAME\b|\bLAST\s*NAME\b|\bFAMILY\s*NAME\b|اللقب)/i,3);"
new_surname = r"const surname=extractLabelValue(/(?:\bN\s*[O0]\s*M\b|\bNOM\b|\bNORN\b|\bSURNAME\b|\bLAST\s*NAME\b|\bFAMILY\s*NAME\b|اللقب)/i,3);"
if old_surname not in s:
    raise SystemExit("Surname label expression anchor missing")
s = s.replace(old_surname, new_surname, 1)

old_given = r"const givenNames=extractLabelValue(/(?:\bP\s*R\s*[ÉE]?\s*N\s*O\s*M\s*S?\b|\bPR[ÉE]NOMS?\b|\bGIVEN\s*NAMES?\b|\bFIRST\s*NAMES?\b|\bFORENAMES?\b|الاسم)/i,4);"
new_given = r"const givenNames=extractLabelValue(/(?:\bP\s*R\s*[ÉE]?\s*N\s*[O0]?\s*M(?:S|5)?\b|\bPR[ÉE]N[O0]M(?:S|5)?\b|\bGIVEN\s*NAMES?\b|\bFIRST\s*NAMES?\b|\bFORENAMES?\b|الاسم)/i,4);"
if old_given not in s:
    raise SystemExit("Given-name label expression anchor missing")
s = s.replace(old_given, new_given, 1)

# Native ML Kit callback interface. Android supplies recognized Latin-script
# text from its on-device recognizer, while the JS worker keeps Tesseract as
# a fallback for missing fields and compatibility with non-Android previews.
bridge_js = r'''
 const sarpiNativeOcrWaiters=new Map();
 window.sarpiNativeOcrDone=function(id,text,error){
  const pending=sarpiNativeOcrWaiters.get(String(id));
  if(!pending)return;
  sarpiNativeOcrWaiters.delete(String(id));
  clearTimeout(pending.timer);
  pending.resolve(error?'':String(text||'').trim());
 };
 async function sarpiRunNativeCardOcr(cardCanvas){
  if(!window.NativeCardOCR||typeof window.NativeCardOCR.recognizeCard!=='function')return '';
  const maxSide=1900,scale=Math.min(1,maxSide/Math.max(cardCanvas.width,cardCanvas.height));
  const image=document.createElement('canvas');
  image.width=Math.max(1,Math.round(cardCanvas.width*scale));
  image.height=Math.max(1,Math.round(cardCanvas.height*scale));
  const ctx=image.getContext('2d');
  if(!ctx)return '';
  ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
  ctx.drawImage(cardCanvas,0,0,image.width,image.height);
  const dataUrl=image.toDataURL('image/jpeg',.90);
  return new Promise(resolve=>{
   const id='card-'+Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,8);
   const timer=setTimeout(()=>{sarpiNativeOcrWaiters.delete(id);resolve('')},35000);
   sarpiNativeOcrWaiters.set(id,{resolve,timer});
   try{window.NativeCardOCR.recognizeCard(dataUrl,id)}
   catch(error){clearTimeout(timer);sarpiNativeOcrWaiters.delete(id);resolve('')}
  });
 }
'''
analyzer_anchor = " window.sarpiAnalyzeWorkerCard=async function(cardCanvas,sourceLabel){"
if analyzer_anchor not in s:
    raise SystemExit("Unified analyzer anchor missing")
if "async function sarpiRunNativeCardOcr" not in s:
    s = s.replace(analyzer_anchor, bridge_js + "\n" + analyzer_anchor, 1)

# Replace the previous three-pass Tesseract-first stage with ML Kit first,
# then run Tesseract only when at least one required field is still absent.
# Replace only the analyzer's OCR stage, preserving the V16 focused-name pass.
analyzer_at = s.find("window.sarpiAnalyzeWorkerCard=async function")
if analyzer_at < 0:
    raise SystemExit("Unified card analyzer not found.")
worker_decl = s.find("  const worker=await ensureCardOcrWorker();", analyzer_at)
if worker_decl < 0:
    raise SystemExit("Tesseract worker declaration inside analyzer not found.")
s = s[:worker_decl] + """  let fallbackWorker=null;
  const getFallbackWorker=async()=>{
   if(!fallbackWorker)fallbackWorker=await ensureCardOcrWorker();
   return fallbackWorker;
  };""" + s[worker_decl+len("  const worker=await ensureCardOcrWorker();"):]
stage_start = s.find("  const results=[];", analyzer_at)
stage_end = s.find("  if(!merged.givenNames||!merged.surname){", stage_start)
if stage_start < 0 or stage_end < 0:
    raise SystemExit("V16 analyzer results stage boundaries not found.")
new_stage = r'''  const results=[];
  const nativeText=await sarpiRunNativeCardOcr(card);
  if(nativeText)results.push({raw:nativeText,confidence:98,engine:'ML Kit 19.0.2'});
  let merged=consensus(results);
  const needFallback=!merged.givenNames||!merged.surname||!merged.nationalId;
  if(needFallback){
   const worker=await getFallbackWorker();
   for(const job of jobs){
    await worker.setParameters({tessedit_pageseg_mode:job.psm,preserve_interword_spaces:'1',user_defined_dpi:'300'});
    const result=await worker.recognize(job.image);
    const raw=String(result?.data?.text||'').trim();
    if(raw)results.push({raw,confidence:Number(result?.data?.confidence)||0,engine:'Tesseract fallback'});
   }
   merged=consensus(results);
  }
'''
s = s[:stage_start] + new_stage + s[stage_end:]
# V16's focused name pass uses Tesseract only if either name remains absent.
focused = "  if(!merged.givenNames||!merged.surname){\n   const nameZone=document.createElement('canvas');"
focused_new = "  if(!merged.givenNames||!merged.surname){\n   const worker=await getFallbackWorker();\n   const nameZone=document.createElement('canvas');"
if focused not in s:
    raise SystemExit("Focused-name fallback block anchor missing.")
s = s.replace(focused, focused_new, 1)

# Add an on-screen error when both engines fail to return name and surname.
old_status = "  if(!data.givenNames||!data.surname){\n   $('nw-message').textContent='راجع الاسم واللقب وصحّحهما قبل اختيار السرير.';"
new_status = "  if(!data.givenNames||!data.surname){\n   $('nw-card-photo-status').textContent='لم تتم قراءة الاسم واللقب. أعد توجيه البطاقة أو أدخلهما يدوياً.';\n   $('nw-message').textContent='لم تُقرأ بيانات الاسم واللقب. لم يتم التسجيل.';"
if old_status not in s:
    raise SystemExit("Missing name-missing UI status anchor")
s = s.replace(old_status, new_status, 1)

# Marker and structural checks.
s = s.replace("/* SARPI-WORKER-NAME-OCR-RECOVERY-V16 */",
              "/* SARPI-WORKER-NAME-OCR-RECOVERY-V16 */\n/* " + MARKER + " */", 1)
checks = [
    "window.sarpiNativeOcrDone=function",
    "async function sarpiRunNativeCardOcr",
    "const nativeText=await sarpiRunNativeCardOcr(card)",
    "engine:'ML Kit 19.0.2'",
    "engine:'Tesseract fallback'",
    "const givenNames=extractLabelValue",
    "const surname=extractLabelValue",
]
missing = [x for x in checks if x not in s]
if missing:
    raise SystemExit("V17 HTML integration incomplete: " + repr(missing))

# Native Android bridge integration with the latest Google Play Services OCR.
gradle = Path("app/build.gradle")
g = gradle.read_text(encoding="utf-8")
dep = "implementation 'com.google.android.gms:play-services-mlkit-text-recognition:19.0.2'"
if dep not in g:
    if "dependencies {" not in g or "}" not in g[g.index("dependencies {"):]:
        raise SystemExit("App Gradle dependencies block missing")
    pos = g.index("}", g.index("dependencies {"))
    g = g[:pos] + "    " + dep + "\n" + g[pos:]
gradle.write_text(g, encoding="utf-8")

manifest = Path("app/src/main/AndroidManifest.xml")
m = manifest.read_text(encoding="utf-8")
meta = '<meta-data android:name="com.google.mlkit.vision.DEPENDENCIES" android:value="ocr" />'
if meta not in m:
    app_open = re.search(r"<application\b[^>]*>", m, re.S)
    if not app_open:
        raise SystemExit("AndroidManifest application tag missing")
    m = m[:app_open.end()] + "\n        " + meta + m[app_open.end():]
manifest.write_text(m, encoding="utf-8")

activity = Path("app/src/main/java/com/sarpi/roomcare/MainActivity.kt")
k = activity.read_text(encoding="utf-8")
if "NativeCardOcrBridge" not in k:
    package = re.search(r"(?m)^package\s+[\w.]+\s*$", k)
    if not package:
        raise SystemExit("MainActivity Kotlin package declaration missing")
    imports = [
        "import android.graphics.Bitmap",
        "import android.graphics.BitmapFactory",
        "import android.util.Base64",
        "import org.json.JSONObject",
        "import com.google.android.gms.common.moduleinstall.ModuleInstall",
        "import com.google.android.gms.common.moduleinstall.ModuleInstallRequest",
        "import com.google.mlkit.vision.common.InputImage",
        "import com.google.mlkit.vision.text.TextRecognition",
        "import com.google.mlkit.vision.text.TextRecognizer",
        "import com.google.mlkit.vision.text.latin.TextRecognizerOptions",
    ]
    for imp in imports:
        if imp not in k:
            k = k[:package.end()] + "\n" + imp + k[package.end():]
            package = re.search(r"(?m)^package\s+[\w.]+\s*$", k)
    add_bridge = 'webView.addJavascriptInterface(NativeCardOcrBridge(this, webView), "NativeCardOCR")'
    anchor = 'webView.addJavascriptInterface(PrintBridge(this), "AndroidBridge")'
    if anchor not in k:
        raise SystemExit("AndroidBridge injection anchor missing in MainActivity")
    k = k.replace(anchor, anchor + "\n        " + add_bridge, 1)
    bridge = r'''

/* On-device Latin-script card OCR powered by Google ML Kit Text Recognition 19.0.2. */
class NativeCardOcrBridge(private val context: android.content.Context, private val webView: android.webkit.WebView) {
    private val recognizer: TextRecognizer =
        TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)
    private val moduleInstaller = ModuleInstall.getClient(context)
    @Volatile private var modelReady = false

    @JavascriptInterface
    fun recognizeCard(dataUrl: String, callbackId: String) {
        if (modelReady) {
            processImage(dataUrl, callbackId)
            return
        }
        try {
            val request = ModuleInstallRequest.newBuilder().addApi(recognizer).build()
            moduleInstaller.installModules(request)
                .addOnSuccessListener {
                    modelReady = true
                    processImage(dataUrl, callbackId)
                }
                .addOnFailureListener { error ->
                    deliver(callbackId, "", error.message ?: "ML Kit model unavailable")
                }
        } catch (error: Exception) {
            deliver(callbackId, "", error.message ?: "ML Kit initialization failed")
        }
    }

    private fun processImage(dataUrl: String, callbackId: String) {
        try {
            val encoded = dataUrl.substringAfter(",", dataUrl)
            val bytes = Base64.decode(encoded, Base64.DEFAULT)
            var bitmap = BitmapFactory.decodeByteArray(bytes, 0, bytes.size)
                ?: throw IllegalArgumentException("Invalid card image")
            val maxSide = 2400
            val scale = minOf(1f, maxSide.toFloat() / maxOf(bitmap.width, bitmap.height))
            if (scale < 1f) {
                val scaled = Bitmap.createScaledBitmap(
                    bitmap,
                    (bitmap.width * scale).toInt().coerceAtLeast(1),
                    (bitmap.height * scale).toInt().coerceAtLeast(1),
                    true
                )
                if (scaled !== bitmap) bitmap.recycle()
                bitmap = scaled
            }
            val input = InputImage.fromBitmap(bitmap, 0)
            recognizer.process(input)
                .addOnSuccessListener { result ->
                    val lines = result.textBlocks.flatMap { block -> block.lines }.map { it.text }
                    val text = if (lines.isNotEmpty()) lines.joinToString("\n") else result.text
                    deliver(callbackId, text, "")
                    bitmap.recycle()
                }
                .addOnFailureListener { error ->
                    deliver(callbackId, "", error.message ?: "ML Kit recognition failed")
                    bitmap.recycle()
                }
        } catch (error: Exception) {
            deliver(callbackId, "", error.message ?: "Card OCR failed")
        }
    }

    private fun deliver(callbackId: String, text: String, error: String) {
        val script =
            "window.sarpiNativeOcrDone && window.sarpiNativeOcrDone(" +
                JSONObject.quote(callbackId) + "," +
                JSONObject.quote(text) + "," +
                JSONObject.quote(error) + ")"
        webView.post { webView.evaluateJavascript(script, null) }
    }
}
'''
    k = k.rstrip() + "\n" + bridge + "\n"
activity.write_text(k, encoding="utf-8")

# Native OCR is now the primary path. Keep the Tesseract fallback available
# for environments where Google Play Services is missing or the model fails.
if "com.google.android.gms:play-services-mlkit-text-recognition:19.0.2" not in gradle.read_text(encoding="utf-8"):
    raise SystemExit("ML Kit dependency verification failed")
if k.count('webView.addJavascriptInterface(NativeCardOcrBridge(this, webView), "NativeCardOCR")') != 1:
    raise SystemExit("Native OCR bridge injection count is invalid")
if "class NativeCardOcrBridge" not in k or "ModuleInstallRequest.newBuilder().addApi(recognizer)" not in k:
    raise SystemExit("Native OCR class/module installation missing")

html.write_text(s, encoding="utf-8")
print("PASS: V17 adds Google ML Kit Text Recognition 19.0.2 as native on-device primary OCR, installs its model before first use, returns text to the shared camera/gallery analyzer, keeps Tesseract fallback, and tightens Latin-name token extraction.")

# V17.1 fix: resolve the native OCR Promise directly from its stored resolver and clear the timeout correctly.

# V17.1 build trigger: fix callback resolution and ship native ML Kit OCR 19.0.2.

# V17.2: lazily initialize Tesseract only as fallback and patch analyzer by actual V16 boundaries.

# V17.2 rebuild trigger after lazy fallback and analyzer-boundary correction.

# V17.3: persist the generated HTML through the declared html Path instead of an undefined variable.

# V17.3 rebuild trigger after HTML output-path correction.
