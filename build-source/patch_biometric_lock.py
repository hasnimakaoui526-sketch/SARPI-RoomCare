from pathlib import Path
import re
root=Path("app/src/main")
kt=root/"java/com/sarpi/roomcare/MainActivity.kt"
k=kt.read_text(encoding="utf-8")
for imp in ["import android.content.pm.PackageManager","import androidx.biometric.BiometricManager","import androidx.biometric.BiometricPrompt","import androidx.core.content.ContextCompat","import androidx.fragment.app.FragmentActivity"]:
    if imp not in k:k=k.replace("import android.app.Activity\n","import android.app.Activity\n"+imp+"\n",1)
if "private var firstPageLoaded" not in k:k=k.replace("    private val fileRequestCode = 7412\n","    private val fileRequestCode = 7412\n    private var firstPageLoaded = false\n",1)
old="""        webView.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(view: WebView?, request: WebResourceRequest?): Boolean = false
        }"""
new="""        webView.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(view: WebView?, request: WebResourceRequest?): Boolean = false
            override fun onPageFinished(view: WebView?, url: String?) {
                super.onPageFinished(view, url)
                if (!firstPageLoaded) {
                    firstPageLoaded = true
                    val prefs = getSharedPreferences("sarpi_security", MODE_PRIVATE)
                    val role = prefs.getString("role", "worker") ?: "worker"
                    webView.evaluateJavascript("if(window.setLoginRole){setLoginRole('" + role + "');}", null)
                    if (prefs.getBoolean("biometric_enabled", false)) webView.postDelayed({ startBiometricPrompt("unlock") }, 350)
                }
            }
        }"""
if old in k:k=k.replace(old,new,1)
elif "startBiometricPrompt(\"unlock\")" not in k:raise SystemExit("WebViewClient insertion point not found")
if "private fun startBiometricPrompt(action: String)" not in k:
    marker='    @Deprecated("Deprecated in Android API")\n'
    methods=r'''    private fun biometricAvailable(): Boolean {
        val fingerprintFeature = packageManager.hasSystemFeature(PackageManager.FEATURE_FINGERPRINT)
        return fingerprintFeature && BiometricManager.from(this).canAuthenticate(BiometricManager.Authenticators.BIOMETRIC_STRONG) == BiometricManager.BIOMETRIC_SUCCESS
    }

    private fun startBiometricPrompt(action: String): Boolean {
        if (!biometricAvailable()) {
            webView.evaluateJavascript("if(window.onBiometricUnavailable){window.onBiometricUnavailable();}", null)
            return false
        }
        val prompt = BiometricPrompt(this, ContextCompat.getMainExecutor(this), object : BiometricPrompt.AuthenticationCallback() {
            override fun onAuthenticationSucceeded(result: BiometricPrompt.AuthenticationResult) {
                super.onAuthenticationSucceeded(result)
                if (action == "enable") {
                    getSharedPreferences("sarpi_security", MODE_PRIVATE).edit().putBoolean("biometric_enabled", true).apply()
                    webView.evaluateJavascript("if(window.onBiometricSetupResult){window.onBiometricSetupResult(true);}", null)
                } else webView.evaluateJavascript("if(window.onBiometricAuthenticated){window.onBiometricAuthenticated();}", null)
            }
            override fun onAuthenticationError(errorCode: Int, errString: CharSequence) {
                super.onAuthenticationError(errorCode, errString)
                if (action == "enable") webView.evaluateJavascript("if(window.onBiometricSetupResult){window.onBiometricSetupResult(false);}", null)
            }
            override fun onAuthenticationFailed() { super.onAuthenticationFailed() }
        })
        val info = BiometricPrompt.PromptInfo.Builder()
            .setTitle("SARPI RoomCare")
            .setSubtitle(if (action == "enable") "أكد هويتك لتفعيل فتح التطبيق بالبصمة" else "استخدم بصمتك لفتح التطبيق")
            .setDescription("يمكنك دائماً استخدام كلمة المرور بدلاً من البصمة.")
            .setAllowedAuthenticators(BiometricManager.Authenticators.BIOMETRIC_STRONG)
            .setNegativeButtonText("استخدام كلمة المرور")
            .build()
        prompt.authenticate(info)
        return true
    }



'''
    if marker not in k:raise SystemExit("Activity method insertion marker missing")
    k=k.replace(marker,methods+marker,1)
bridge_marker = "    private class PrintBridge(private val activity: MainActivity) {"
bridge_methods = """        @JavascriptInterface fun isBiometricAvailable(): Boolean = activity.biometricAvailable()
        @JavascriptInterface fun isBiometricEnabled(): Boolean = activity.getSharedPreferences("sarpi_security", MODE_PRIVATE).getBoolean("biometric_enabled", false)
        @JavascriptInterface fun getSavedRole(): String = activity.getSharedPreferences("sarpi_security", MODE_PRIVATE).getString("role", "worker") ?: "worker"
        @JavascriptInterface fun saveLoginRole(role: String) {
            activity.getSharedPreferences("sarpi_security", MODE_PRIVATE).edit().putString("role", if (role == "manager") "manager" else "worker").apply()
        }
        @JavascriptInterface fun enableBiometric(): Boolean {
            if (!activity.biometricAvailable()) return false
            activity.runOnUiThread { activity.startBiometricPrompt("enable") }
            return true
        }
        @JavascriptInterface fun authenticateBiometric(): Boolean {
            if (!isBiometricEnabled()) return false
            activity.runOnUiThread { activity.startBiometricPrompt("unlock") }
            return true
        }
        @JavascriptInterface fun disableBiometric(): Boolean {
            activity.getSharedPreferences("sarpi_security", MODE_PRIVATE).edit().putBoolean("biometric_enabled", false).apply()
            return true
        }
    """
if bridge_marker not in k:
    raise SystemExit("Existing PrintBridge class marker missing")
k = k.replace(bridge_marker, bridge_marker + bridge_methods, 1)
k=k.replace("private class PrintBridge(private val activity: Activity)","private class PrintBridge(private val activity: MainActivity)")
k=k.replace("class MainActivity : Activity()","class MainActivity : FragmentActivity()")
kt.write_text(k,encoding="utf-8")

manifest=root/"AndroidManifest.xml";m=manifest.read_text(encoding="utf-8")
if "android.permission.USE_BIOMETRIC" not in m:
    m=m.replace('<manifest xmlns:android="http://schemas.android.com/apk/res/android">','<manifest xmlns:android="http://schemas.android.com/apk/res/android">\n    <uses-permission android:name="android.permission.USE_BIOMETRIC" />\n    <uses-permission android:name="android.permission.USE_FINGERPRINT" android:maxSdkVersion="28" />',1)
manifest.write_text(m,encoding="utf-8")

gradle=root.parent.parent/"build.gradle"
g=gradle.read_text(encoding="utf-8")
if "androidx.biometric:biometric" not in g:g+="\ndependencies {\n    implementation 'androidx.biometric:biometric:1.1.0'\n}\n"
v=re.search(r"versionCode\s+(\d+)",g)
if not v:raise SystemExit("versionCode missing")
g=g[:v.start(1)]+str(int(v.group(1))+1)+g[v.end(1):]
g,n=re.subn(r"versionName\s+['\"][^'\"]+['\"]","versionName '2.3'",g,count=1)
if n!=1:raise SystemExit("versionName missing")
gradle.write_text(g,encoding="utf-8")

html=root/"assets/index.html";s=html.read_text(encoding="utf-8")
old_login="function doLogin(){const value=normalizePassword(document.getElementById('appPassword').value);if(value!==normalizePassword(APP_PASSWORD)){document.getElementById('authError').textContent='تحقق من كلمة المرور ثم حاول مجدداً.';document.getElementById('appPassword').focus();return;}sessionStorage.setItem('sarpi-role',loginRole);document.body.classList.remove('auth-locked');document.getElementById('authScreen').classList.add('hidden');render();}"
new_login="""function finishLogin(){sessionStorage.setItem('sarpi-role',loginRole);try{AndroidBridge.saveLoginRole(loginRole)}catch(e){}document.body.classList.remove('auth-locked');document.getElementById('authScreen').classList.add('hidden');render();}
function doLogin(){const value=normalizePassword(document.getElementById('appPassword').value);if(value!==normalizePassword(APP_PASSWORD)){document.getElementById('authError').textContent='كلمة المرور غير صحيحة.';document.getElementById('appPassword').focus();return;}finishLogin();}
window.onBiometricAuthenticated=()=>finishLogin();
window.onBiometricUnavailable=()=>{document.getElementById('authError').textContent='البصمة غير متاحة على هذا الجهاز. استخدم كلمة المرور.';};
window.onBiometricSetupResult=ok=>{if(ok){closeModal();openLockSettings();}else{const el=document.getElementById('lockStatus');if(el)el.textContent='لم يتم تفعيل البصمة. يمكنك المحاولة مجدداً.';}};
function doLogout(){sessionStorage.removeItem('sarpi-role');document.getElementById('appPassword').value='';document.getElementById('authScreen').classList.remove('hidden');document.body.classList.add('auth-locked');setLoginRole('worker');try{if(AndroidBridge.isBiometricEnabled())setTimeout(()=>AndroidBridge.authenticateBiometric(),350)}catch(e){}}"""
if old_login in s:s=s.replace(old_login,new_login,1)
elif "window.onBiometricAuthenticated" not in s:raise SystemExit("Password login function not found")

header_old='</span><button class="logout-btn" id="logoutBtn"'
header_new='</span><button class="logout-btn" id="lockSettingsBtn" type="button" aria-label="إعدادات القفل" title="إعدادات القفل"><svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="4" y="10" width="16" height="11" rx="2"/><path d="M8 10V7a4 4 0 1 1 8 0v3M12 14v3"/></svg></button><button class="logout-btn" id="logoutBtn"'
if header_old in s:s=s.replace(header_old,header_new,1)
elif 'id="lockSettingsBtn"' not in s:raise SystemExit("Header insertion point not found")

if "function openLockSettings()" not in s:
    pos=s.index("function doLogout(){")
    ui="""function openLockSettings(){
 const available=(()=>{try{return AndroidBridge.isBiometricAvailable()}catch(e){return false}})();
 const enabled=(()=>{try{return AndroidBridge.isBiometricEnabled()}catch(e){return false}})();
 const body='<div class="lock-settings"><div class="lock-settings-icon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M12 3a7 7 0 0 0-7 7v2m14 0v-2a7 7 0 0 0-14 0v2m3-1a4 4 0 0 1 8 0v2m-6-1v4m4-4v4M8 17c1 2 2.3 3 4 4m4-4c-.5 1-1 1.5-2 2"/></svg></div><h3>طريقة فتح SARPI RoomCare</h3><p>اختر وسيلة القفل المناسبة. كلمة المرور تبقى متاحة دائماً كطريقة بديلة.</p><div class="lock-choice '+(enabled?'selected':'')+'"><b>'+(enabled?'البصمة مفعّلة':'استخدام البصمة')+'</b><span>'+(available?'افتح التطبيق ببصمة الإصبع المسجلة في هاتفك.':'هذا الجهاز لا يوفر بصمة إصبع مسجلة ومتوافقة.')+'</span><button class="btn wide" id="enableBiometric" '+(!available||enabled?'disabled':'')+'>'+(enabled?'البصمة مفعّلة بالفعل':'تفعيل البصمة')+'</button></div><div class="lock-choice '+(!enabled?'selected':'')+'"><b>كلمة المرور</b><span>استخدم كلمة المرور الحالية لفتح التطبيق.</span><button class="btn secondary wide" id="disableBiometric" '+(!enabled?'disabled':'')+'>'+(enabled?'اعتماد كلمة المرور فقط':'كلمة المرور هي طريقة القفل الحالية')+'</button></div><div id="lockStatus" class="lock-status">'+(enabled?'سيطلب التطبيق بصمتك عند فتحه، ويمكنك الرجوع لكلمة المرور.':available?'أكد هويتك بالبصمة لتفعيلها.':'يمكنك استخدام كلمة المرور على هذا الجهاز.')+'</div></div>';
 modal('إعدادات قفل التطبيق',body);
 document.getElementById('enableBiometric')?.addEventListener('click',()=>{try{if(!AndroidBridge.enableBiometric())document.getElementById('lockStatus').textContent='تعذر بدء التحقق بالبصمة.';}catch(e){document.getElementById('lockStatus').textContent='تعذر الوصول إلى خدمة البصمة.';}});
 document.getElementById('disableBiometric')?.addEventListener('click',()=>{try{AndroidBridge.disableBiometric();closeModal();openLockSettings();}catch(e){}});
}
"""
    s=s[:pos]+ui+s[pos:]

bind_start="function bind(){document.getElementById('logoutBtn')?.addEventListener('click',doLogout);"
if bind_start in s:s=s.replace(bind_start,bind_start+"document.getElementById('lockSettingsBtn')?.addEventListener('click',openLockSettings);",1)
elif "lockSettingsBtn" not in s[s.index("function bind()"):s.index("function compressImage")]:raise SystemExit("bind insertion point missing")
if "AndroidBridge.getSavedRole" not in s:
    s=s.replace("document.getElementById('workerRole').addEventListener('click',()=>setLoginRole('worker'));","try{if(AndroidBridge.getSavedRole)setLoginRole(AndroidBridge.getSavedRole())}catch(e){}\ndocument.getElementById('workerRole').addEventListener('click',()=>setLoginRole('worker'));",1)

css="""
.lock-settings{text-align:center}.lock-settings-icon{width:66px;height:66px;margin:0 auto 12px;border-radius:21px;border:1px solid #a3874b;background:linear-gradient(145deg,#3a301b,#151a22);display:grid;place-items:center;color:var(--gold2);box-shadow:0 0 25px #d7b46a20}.lock-settings-icon svg{width:34px;height:34px}.lock-settings h3{margin:5px 0 7px;color:#f0d79f;font-size:17px}.lock-settings>p{margin:0 0 17px;color:var(--muted);font-size:11px;line-height:1.8}.lock-choice{text-align:right;border:1px solid #394251;background:#111822;border-radius:16px;padding:14px;margin:10px 0}.lock-choice.selected{border-color:#a98a4f;background:linear-gradient(145deg,#292317,#121923)}.lock-choice b{display:block;color:#e9d5a8;font-size:13px}.lock-choice span{display:block;color:#9ba5b3;font-size:10px;line-height:1.7;margin:5px 0 11px}.lock-choice .btn:disabled{opacity:.55;filter:saturate(.4)}.lock-status{font-size:10px;color:#bda66f;line-height:1.7;margin-top:12px}
"""
if ".lock-settings{" not in s:
    if "</style>" not in s:raise SystemExit("HTML style closing tag missing")
    s=s.replace("</style>",css+"</style>",1)
html.write_text(s,encoding="utf-8")
