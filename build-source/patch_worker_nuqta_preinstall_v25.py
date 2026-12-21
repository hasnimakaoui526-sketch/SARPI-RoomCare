from pathlib import Path
import hashlib
import re
import subprocess

ROOT = Path(".")
HTML = ROOT / "app/src/main/assets/index.html"
GRADLE = ROOT / "app/build.gradle"
STORE = ROOT / "app/src/main/java/ai/nuqta/ocr/ModelStore.kt"
BRIDGE = ROOT / "app/src/main/java/com/sarpi/roomcare/NuqtaCardOcrBridge.kt"
ASSET_DIR = ROOT / "app/src/main/assets/nuqta-models"
MARKER = "SARPI-NUQTA-PREINSTALLED-OFFLINE-V25"

html = HTML.read_text(encoding="utf-8")
if MARKER in html:
    raise SystemExit("Nuqta V25 is already applied.")
if "SARPI-NUQTA-ARABIC-OCR-0.89B-LOCAL-V24" not in html:
    raise SystemExit("V24 Nuqta base marker missing.")
if not STORE.is_file() or not BRIDGE.is_file():
    raise SystemExit("V24 Nuqta Android ModelStore/bridge source missing.")

ASSET_DIR.mkdir(parents=True, exist_ok=True)
models = [
    ("nuqta-ocr-0.8b-Q4_K_M.gguf", 559_595_520,
     "e68f6da1531330fa499e30f4b8d240936299ee6e1e2865dd01aa8ec482960f07"),
    ("nuqta-ocr-0.8b-mmproj-f16.gguf", 204_986_688,
     "ca24aaf3a572147676411ba661f754eeadb66aa1daf8d133dc001e556370ed41"),
]
base = "https://github.com/hasnimakaoui526-sketch/SARPI-RoomCare/releases/download/sarpi-roomcare-latest/"
for name, expected_size, expected_sha in models:
    target = ASSET_DIR / name
    subprocess.run([
        "curl", "-fL", "--retry", "8", "--retry-all-errors", "--retry-delay", "3",
        "--connect-timeout", "30", "--max-time", "14400", base + name, "-o", str(target)
    ], check=True)
    if target.stat().st_size != expected_size:
        raise SystemExit(f"Incomplete bundled Nuqta model {name}: {target.stat().st_size} bytes")
    digest = hashlib.sha256()
    with target.open("rb") as stream:
        for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    actual_sha = digest.hexdigest()
    if actual_sha != expected_sha:
        raise SystemExit(f"Nuqta model SHA256 mismatch for {name}: {actual_sha}")
    print(f"VERIFIED EMBEDDED {name}: {expected_size} bytes SHA256={actual_sha}")

store_code = r'''package ai.nuqta.ocr

import android.content.Context
import android.content.res.AssetManager
import java.io.File
import java.io.FileOutputStream
import java.io.InputStream
import kotlin.math.abs

/**
 * Installs the complete Nuqta model pair embedded in the APK.
 * No network permission or separate model download is required.
 */
class ModelStore(ctx: Context) {
    private val context = ctx.applicationContext
    private val dir = File(context.getExternalFilesDir(null) ?: context.filesDir, "models").apply { mkdirs() }
    private val bundledDir = "nuqta-models"

    data class Part(val name: String, val bytes: Long)
    val parts = listOf(
        Part("nuqta-ocr-0.8b-Q4_K_M.gguf", 559_595_520L),
        Part("nuqta-ocr-0.8b-mmproj-f16.gguf", 204_986_688L)
    )
    val totalBytes = parts.sumOf { it.bytes }

    val model get() = File(dir, parts[0].name)
    val mmproj get() = File(dir, parts[1].name)

    private fun ok(n: Long, p: Part) = abs(n - p.bytes) < 65_536
    fun ready() = parts.all { ok(File(dir, it.name).length(), it) }

    private fun skipFully(input: InputStream, amount: Long): Boolean {
        var skipped = 0L
        while (skipped < amount) {
            val n = input.skip(amount - skipped)
            if (n > 0) {
                skipped += n
            } else {
                if (input.read() < 0) return false
                skipped++
            }
        }
        return true
    }

    /** Copies both GGUFs from APK assets into app-private files. */
    fun installBundled(onProgress: (Long) -> Unit) {
        var done = 0L
        for (part in parts) {
            val out = File(dir, part.name)
            if (ok(out.length(), part)) {
                done += part.bytes
                onProgress(done)
                continue
            }

            val tmp = File(dir, part.name + ".part")
            var have = tmp.length().coerceAtMost(part.bytes)
            if (tmp.length() != have) {
                tmp.delete()
                have = 0L
            }

            context.assets.open(bundledDir + "/" + part.name, AssetManager.ACCESS_STREAMING).use { input ->
                if (!skipFully(input, have)) {
                    tmp.delete()
                    throw IllegalStateException("Bundled Nuqta asset is truncated: " + part.name)
                }
                FileOutputStream(tmp, have > 0L).use { output ->
                    val buffer = ByteArray(256 * 1024)
                    var lastReport = have
                    while (true) {
                        val n = input.read(buffer)
                        if (n < 0) break
                        output.write(buffer, 0, n)
                        have += n
                        if (have - lastReport >= (1L shl 20)) {
                            lastReport = have
                            onProgress(done + have)
                        }
                    }
                    output.fd.sync()
                }
            }

            if (!ok(tmp.length(), part)) {
                throw IllegalStateException("Bundled Nuqta model is incomplete: " + part.name + " (" + tmp.length() + " bytes)")
            }
            if (out.exists() && !out.delete()) {
                throw IllegalStateException("Cannot replace Nuqta model file: " + out.name)
            }
            if (!tmp.renameTo(out)) {
                FileOutputStream(out).use { output -> tmp.inputStream().use { it.copyTo(output) } }
                tmp.delete()
            }
            done += part.bytes
            onProgress(done)
        }
        if (!ready()) throw IllegalStateException("Nuqta model pair did not finish installing.")
    }

    /** Backward-compatible bridge API: all complete model bytes are in this APK. */
    fun download(onProgress: (Long) -> Unit) = installBundled(onProgress)
}
'''
STORE.write_text(store_code, encoding="utf-8")

bridge = BRIDGE.read_text(encoding="utf-8")
old_scope = '    private val inferenceMutex = Mutex()\n'
new_scope = '''    private val inferenceMutex = Mutex()
    private val modelInstallMutex = Mutex()

    init {
        scope.launch {
            runCatching {
                modelInstallMutex.withLock {
                    withContext(Dispatchers.IO) {
                        if (!store.ready()) {
                            store.installBundled { done ->
                                val script = "window.sarpiNuqtaPreinstallProgress && window.sarpiNuqtaPreinstallProgress(" +
                                    done + "," + store.totalBytes + ")"
                                webView.post { webView.evaluateJavascript(script, null) }
                            }
                        }
                    }
                }
                webView.post {
                    webView.evaluateJavascript("window.sarpiNuqtaPreinstallDone && window.sarpiNuqtaPreinstallDone('')", null)
                }
            }.onFailure { error ->
                val message = JSONObject.quote(error.message ?: "Nuqta pre-install failed")
                webView.post {
                    webView.evaluateJavascript("window.sarpiNuqtaPreinstallDone && window.sarpiNuqtaPreinstallDone(" + message + ")", null)
                }
            }
        }
    }
'''
if bridge.count(old_scope) != 1:
    raise SystemExit("Nuqta bridge mutex insertion point changed.")
bridge = bridge.replace(old_scope, new_scope, 1)

old_download = '''        scope.launch {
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
'''
new_download = '''        scope.launch {
            try {
                modelInstallMutex.withLock {
                    withContext(Dispatchers.IO) {
                        store.installBundled { done ->
                            val progress = "window.sarpiNuqtaDownloadProgress && window.sarpiNuqtaDownloadProgress(" +
                                JSONObject.quote(callbackId) + "," + done + "," + store.totalBytes + ")"
                            webView.post { webView.evaluateJavascript(progress, null) }
                        }
                    }
                }
                deliverDownload(callbackId, "")
            } catch (error: Throwable) {
                deliverDownload(callbackId, error.message ?: "Nuqta model installation failed")
            }
        }
'''
if bridge.count(old_download) != 1:
    raise SystemExit("Nuqta download method changed; refusing unsafe bridge rewrite.")
bridge = bridge.replace(old_download, new_download, 1)
BRIDGE.write_text(bridge, encoding="utf-8")

old_marker = '/* SARPI-NUQTA-ARABIC-OCR-0.89B-LOCAL-V24 */'
if old_marker not in html:
    raise SystemExit("Nuqta V24 HTML marker missing.")
html = html.replace(old_marker, old_marker + "\n/* " + MARKER + " */", 1)

old_phrase = "يلزم تنزيل ملفات النموذج مرة واحدة بحجم يقارب"
new_phrase = "ملفات النموذج الكاملة مضمّنة داخل التطبيق ويجري تثبيتها تلقائياً عند أول تشغيل؛ إجماليها يقارب"
if old_phrase not in html:
    raise SystemExit("Nuqta first-use dialog text anchor missing.")
html = html.replace(old_phrase, new_phrase, 1)
html = html.replace(
    "هاتفك وتُقرأ البطاقة محلياً؛ لا تُرسل صورة العامل إلى أي خادم.",
    "مساحة التطبيق تلقائياً. لا تحتاج إلى تنزيل منفصل أو اتصال بالإنترنت، وتُقرأ البطاقة محلياً دون إرسال صورتها إلى أي خادم.",
    1
)
html = html.replace(
    "تنزيل النموذج</button>",
    "إكمال التثبيت</button>",
    1
)
js_anchor = "window.sarpiNuqtaDownloadProgress=function(id,done,total){"
js_add = '''window.sarpiNuqtaPreinstallProgress=function(done,total){
  const pct=Math.max(0,Math.min(100,Math.round(Number(done||0)/Math.max(1,Number(total||1))*100)));
  const bar=document.getElementById('sarpi-nuqta-download-bar');
  const label=document.getElementById('sarpi-nuqta-download-label');
  if(bar)bar.style.width=pct+'%';
  if(label)label.textContent='تثبيت تلقائي من داخل التطبيق: '+(Number(done||0)/1048576).toFixed(0)+' / '+(Number(total||0)/1048576).toFixed(0)+' ميغابايت · '+pct+'٪';
 };
 window.sarpiNuqtaPreinstallDone=function(error){
  const label=document.getElementById('sarpi-nuqta-download-label');
  if(label)label.textContent=error?'تعذر إكمال التثبيت: '+String(error):'اكتمل تثبيت النموذج داخل التطبيق.';
 };
 '''
if js_anchor not in html:
    raise SystemExit("Nuqta HTML download progress function missing.")
html = html.replace(js_anchor, js_add + js_anchor, 1)

g = GRADLE.read_text(encoding="utf-8")
if "androidResources" not in g:
    marker = "android {"
    if marker not in g:
        raise SystemExit("Gradle android block missing.")
    g = g.replace(marker, marker + '\n    androidResources { noCompress += ["gguf"] }\n', 1)
elif 'noCompress' not in g:
    match = re.search(r'androidResources\s*\{', g)
    if not match:
        raise SystemExit("Unable to configure uncompressed GGUF assets.")
    open_at = g.find("{", match.start())
    g = g[:open_at+1] + '\n        noCompress += ["gguf"]\n' + g[open_at+1:]
if 'noCompress += ["gguf"]' not in g:
    raise SystemExit("GGUF noCompress packaging option missing.")

code_match = re.search(r"\bversionCode\s+(\d+)", g)
name_match = re.search(r"\bversionName\s+['\"]([^'\"]+)['\"]", g)
if not code_match or not name_match:
    raise SystemExit("Cannot read Android versionCode/versionName.")
next_code = max(int(code_match.group(1)) + 1, 4018)
g = g[:code_match.start(1)] + str(next_code) + g[code_match.end(1):]
name_match = re.search(r"\bversionName\s+['\"]([^'\"]+)['\"]", g)
g = g[:name_match.start(1)] + "4.9.0" + g[name_match.end(1):]
GRADLE.write_text(g, encoding="utf-8")

required_html = [MARKER, "window.sarpiNuqtaPreinstallProgress",
                 "window.sarpiNuqtaPreinstallDone", "إكمال التثبيت"]
for item in required_html:
    if item not in html:
        raise SystemExit("Preinstalled Nuqta HTML validation failed: " + item)
HTML.write_text(html, encoding="utf-8")

for item in ["modelInstallMutex", "store.installBundled", "window.sarpiNuqtaPreinstallProgress"]:
    if item not in bridge:
        raise SystemExit("Preinstalled Nuqta bridge validation failed: " + item)

print("PASS: both complete Nuqta GGUF models are embedded in APK assets.")
print("PASS: model files are copied automatically to app-private storage on first launch.")
print("PASS: copying runs in the background and resumes from a partial local copy.")
print("PASS: OCR bridge uses embedded files; no separate model download required.")
print("PASS: GGUF assets are packaged without compression.")
print("RELEASE_VERSION=4.9.0")
print("VERSION_CODE=" + str(next_code))
print("MODEL_BYTES=764582208")
