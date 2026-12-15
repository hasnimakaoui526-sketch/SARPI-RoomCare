from pathlib import Path
import re

html = Path("app/src/main/assets/index.html")
s = html.read_text(encoding="utf-8")

if "SARPI_CLOUD_SYNC_V1" in s:
    raise SystemExit("Cloud sync patch already applied")

# Keep the existing local persistence intact; only notify the cloud layer after a local save.
needle = "if(!saved)console.error('SARPI: no persistence target accepted the latest state');"
if needle not in s:
    raise SystemExit("Could not locate end of existing durable save()")
s = s.replace(needle, needle + "\n try{if(typeof scheduleCloudSync==='function')scheduleCloudSync();}catch(e){console.warn('Cloud sync scheduling failed',e)}", 1)

# Insert cloud sync functions before the login functions added by the biometric patch.
anchor = "function finishLogin(){"
if anchor not in s:
    raise SystemExit("Biometric login finishLogin() not found")

cloud = r'''
// SARPI_CLOUD_SYNC_V1 — shared cloud state with offline retry and revision checks.
const SARPI_SYNC_URL='https://sarpi-roomcare-sync.hasnimakaoui526.workers.dev';
let sarpiCloudToken=localStorage.getItem('sarpi-cloud-token')||'';
let sarpiCloudRevision=Number(localStorage.getItem('sarpi-cloud-revision')||0);
let sarpiCloudBusy=false;
let sarpiCloudPaused=false;
let sarpiCloudTimer=null;
let sarpiCloudLastError='';
function cloudStatus(message,kind='info'){
 const el=document.getElementById('cloudSyncStatus');
 if(el){el.textContent=message;el.dataset.state=kind;}
}
function cloudHeaders(){return {'Content-Type':'application/json','Authorization':'Bearer '+sarpiCloudToken};}
function mergeCloudState(localState,remoteState){
 if(!localState||!Array.isArray(localState.rooms))return remoteState;
 if(!remoteState||!Array.isArray(remoteState.rooms))return localState;
 const result={...remoteState,...localState};
 const keys=new Set([...Object.keys(remoteState),...Object.keys(localState)]);
 for(const key of keys){
  const a=remoteState[key],b=localState[key];
  if(Array.isArray(a)&&Array.isArray(b)){
   if(a.every(x=>x&&typeof x==='object'&&'id'in x)&&b.every(x=>x&&typeof x==='object'&&'id'in x)){
    const map=new Map(a.map(x=>[String(x.id),x]));
    b.forEach(x=>map.set(String(x.id),{...(map.get(String(x.id))||{}),...x}));
    result[key]=Array.from(map.values());
   }else result[key]=b;
  }
 }
 result.__sarpiSavedAt=Math.max(Number(localState.__sarpiSavedAt||0),Number(remoteState.__sarpiSavedAt||0),Date.now());
 return result;
}
async function cloudRequest(path,options={}){
 const response=await fetch(SARPI_SYNC_URL+path,{...options,headers:{...(options.headers||{}),...(sarpiCloudToken?{'Authorization':'Bearer '+sarpiCloudToken}:{})}});
 let data={};try{data=await response.json()}catch(e){}
 if(!response.ok){const err=new Error(data.error||('HTTP '+response.status));err.status=response.status;err.data=data;throw err;}
 return data;
}
async function cloudLogin(password){
 const role=(loginRole==='manager'?'manager':'worker');
 const response=await fetch(SARPI_SYNC_URL+'/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({password,role})});
 let data={};try{data=await response.json()}catch(e){}
 if(!response.ok||!data.token)throw new Error(data.error||'تعذر تسجيل الدخول إلى المزامنة السحابية');
 sarpiCloudToken=data.token;localStorage.setItem('sarpi-cloud-token',sarpiCloudToken);
 localStorage.setItem('sarpi-cloud-role',role);
}
async function cloudSyncNow(){
 if(sarpiCloudBusy||sarpiCloudPaused||!navigator.onLine||!sarpiCloudToken)return;
 sarpiCloudBusy=true;cloudStatus('جارٍ مزامنة البيانات…','busy');
 try{
  let remote=await cloudRequest('/api/state');
  sarpiCloudRevision=Number(remote.revision||0);
  if(remote.state){
   db=mergeCloudState(db,remote.state);
   sarpiCloudPaused=true;
   try{await save();}finally{sarpiCloudPaused=false;}
  }
  const stateToSend=db;
  try{
   const put=await cloudRequest('/api/state',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({state:stateToSend,baseRevision:sarpiCloudRevision})});
   sarpiCloudRevision=Number(put.revision||sarpiCloudRevision+1);
   localStorage.setItem('sarpi-cloud-revision',String(sarpiCloudRevision));
   cloudStatus('متصل · تمت مزامنة البيانات','ok');
  }catch(error){
   if(error.status!==409)throw error;
   remote=error.data||await cloudRequest('/api/state');
   sarpiCloudRevision=Number(remote.revision||0);
   if(remote.state)db=mergeCloudState(db,remote.state);
   sarpiCloudPaused=true;
   try{await save();}finally{sarpiCloudPaused=false;}
   const retry=await cloudRequest('/api/state',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({state:db,baseRevision:sarpiCloudRevision})});
   sarpiCloudRevision=Number(retry.revision||sarpiCloudRevision+1);
   localStorage.setItem('sarpi-cloud-revision',String(sarpiCloudRevision));
   cloudStatus('متصل · تمت مزامنة التغييرات','ok');
  }
  try{render()}catch(e){}
 }catch(error){
  sarpiCloudLastError=String(error.message||error);
  if(error.status===401){localStorage.removeItem('sarpi-cloud-token');sarpiCloudToken='';cloudStatus('انتهت جلسة المزامنة؛ سجّل الدخول مجدداً','error');}
  else cloudStatus(navigator.onLine?'تعذرت المزامنة؛ ستتم إعادة المحاولة':'غير متصل · البيانات محفوظة على هذا الهاتف','offline');
  console.warn('SARPI cloud sync:',error);
 }finally{sarpiCloudBusy=false;}
}
function scheduleCloudSync(){
 if(sarpiCloudPaused||!sarpiCloudToken)return;
 clearTimeout(sarpiCloudTimer);
 sarpiCloudTimer=setTimeout(()=>cloudSyncNow(),900);
}
async function startSarpiCloudSync(password){
 if(password){
  try{await cloudLogin(password);}catch(error){cloudStatus('تعذر تسجيل الدخول السحابي: '+(error.message||'تحقق من الاتصال وكلمة المرور'),'error');return;}
 }
 if(!sarpiCloudToken){cloudStatus('بانتظار تسجيل الدخول للمزامنة','offline');return;}
 await cloudSyncNow();
}
window.addEventListener('online',()=>{if(sarpiCloudToken)cloudSyncNow();});
window.addEventListener('offline',()=>cloudStatus('غير متصل · البيانات محفوظة محلياً','offline'));
'''
s = s.replace(anchor, cloud + "\n" + anchor, 1)

# Pass the verified local password to the cloud login without changing the local password gate.
old = "function finishLogin(){sessionStorage.setItem('sarpi-role',loginRole);"
new = "function finishLogin(){const _cloudPassword=window._sarpiCloudLoginPassword||'';window._sarpiCloudLoginPassword='';sessionStorage.setItem('sarpi-role',loginRole);"
if old not in s:
    raise SystemExit("Could not find finishLogin body")
s = s.replace(old, new, 1)
old = "document.getElementById('authScreen').classList.add('hidden');render();}"
new = "document.getElementById('authScreen').classList.add('hidden');render();startSarpiCloudSync(_cloudPassword);}"
if old not in s:
    raise SystemExit("Could not find end of finishLogin")
s = s.replace(old, new, 1)
old = "if(value!==normalizePassword(APP_PASSWORD)){document.getElementById('authError').textContent='كلمة المرور غير صحيحة.';"
legacy_old = "if(value!==APP_PASSWORD){document.getElementById('authError').textContent='كلمة المرور غير صحيحة.';"
if old not in s and legacy_old not in s:
    raise SystemExit("Could not find password check")
# Set cloud password only after the existing local password check succeeds.
old2 = "return;}finishLogin();}"
new2 = "return;}window._sarpiCloudLoginPassword=value;finishLogin();}"
if old2 not in s:
    raise SystemExit("Could not find successful login branch")
s = s.replace(old2, new2, 1)

# Add a small non-blocking sync indicator to the existing top header.
if "id=\"cloudSyncStatus\"" not in s:
    marker = '<button class="logout-btn" id="lockSettingsBtn"'
    if marker in s:
        s = s.replace(marker, '<span id="cloudSyncStatus" role="status" aria-live="polite" style="font-size:9px;color:#bda66f;max-width:112px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">المزامنة تنتظر الدخول</span>' + marker, 1)
    else:
        # Indicator remains available in the document without changing layout if header markup differs.
        s = s.replace("</body>", '<div id="cloudSyncStatus" role="status" aria-live="polite" style="display:none"></div></body>', 1)

html.write_text(s, encoding="utf-8")

# Allow the WebView to reach the HTTPS sync API and detect connectivity changes.
manifest = Path("app/src/main/AndroidManifest.xml")
m = manifest.read_text(encoding="utf-8")
root = '<manifest xmlns:android="http://schemas.android.com/apk/res/android">'
if root not in m:
    raise SystemExit("Android manifest root not found")
permissions = []
for permission in ("android.permission.INTERNET", "android.permission.ACCESS_NETWORK_STATE"):
    if permission not in m:
        permissions.append('    <uses-permission android:name="' + permission + '" />')
if permissions:
    m = m.replace(root, root + "\n" + "\n".join(permissions), 1)
manifest.write_text(m, encoding="utf-8")

# Bump the installable APK version while retaining the existing signing identity.
gradle = Path("app/build.gradle")
g = gradle.read_text(encoding="utf-8")
m = re.search(r"versionCode\s+(\d+)", g)
if not m:
    raise SystemExit("versionCode not found for cloud sync release")
g = g[:m.start(1)] + str(int(m.group(1)) + 2) + g[m.end(1):]
g, count = re.subn(r"versionName\s+['\"][^'\"]+['\"]", "versionName '2.5'", g, count=1)
if count != 1:
    raise SystemExit("versionName not found for cloud sync release")
gradle.write_text(g, encoding="utf-8")
