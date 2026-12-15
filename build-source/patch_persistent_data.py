from pathlib import Path
import re

html = Path("app/src/main/assets/index.html")
s = html.read_text(encoding="utf-8")
start = s.find("function openDB(){")
if start < 0:
    raise SystemExit("IndexedDB openDB function not found")
end = s.find("\nfunction room(", start)
if end < 0:
    raise SystemExit("Could not find end of existing load/save functions")

new = r'''function openDB(){return new Promise((resolve,reject)=>{if(!window.indexedDB){reject(new Error('IndexedDB unavailable'));return;}const req=indexedDB.open('sarpi-roomcare',1);req.onupgradeneeded=()=>{if(!req.result.objectStoreNames.contains('data'))req.result.createObjectStore('data')};req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error||new Error('IndexedDB open failed'));});}
async function load(){
 const candidates=[];
 try{const d=await openDB();const value=await new Promise((res,rej)=>{const r=d.transaction('data').objectStore('data').get('state');r.onsuccess=()=>res(r.result||null);r.onerror=()=>rej(r.error)});d.close();if(value&&Array.isArray(value.rooms))candidates.push({value,source:'indexedDB'});}catch(e){console.warn('IndexedDB read failed',e)}
 try{const raw=localStorage.getItem('sarpi-state');if(raw){const value=JSON.parse(raw);if(value&&Array.isArray(value.rooms))candidates.push({value,source:'localStorage'});}}catch(e){console.warn('Local recovery copy unavailable',e)}
 try{if(window.AndroidBridge&&typeof AndroidBridge.loadState==='function'){const raw=AndroidBridge.loadState();if(raw){const value=JSON.parse(raw);if(value&&Array.isArray(value.rooms))candidates.push({value,source:'android-file'});}}}catch(e){console.warn('Android recovery file unavailable',e)}
 if(candidates.length){candidates.sort((a,b)=>Number(b.value.__sarpiSavedAt||0)-Number(a.value.__sarpiSavedAt||0));db=candidates[0].value;}
 if(!Array.isArray(db.rooms))db.rooms=[];if(!Array.isArray(db.materials)||!db.materials.length)db.materials=defaultMaterials.map(name=>({id:uid(),name}));if(!Array.isArray(db.distributions))db.distributions=[];if(!Array.isArray(db.notes))db.notes=[];
 render();
 if(candidates.length)await save();
}
async function save(){
 db.__sarpiSavedAt=Date.now();
 const payload=JSON.stringify(db);let saved=false;
 try{const d=await openDB();await new Promise((res,rej)=>{const tx=d.transaction('data','readwrite');tx.objectStore('data').put(db,'state');tx.oncomplete=res;tx.onerror=()=>rej(tx.error||new Error('IndexedDB write failed'));tx.onabort=()=>rej(tx.error||new Error('IndexedDB write aborted'));});d.close();saved=true;}catch(e){console.warn('IndexedDB save failed',e)}
 try{if(window.AndroidBridge&&typeof AndroidBridge.saveState==='function'&&AndroidBridge.saveState(payload)===true)saved=true;}catch(e){console.warn('Android durable save failed',e)}
 try{if(payload.length<=4200000){localStorage.setItem('sarpi-state',payload);saved=true;}}catch(e){console.warn('Local recovery copy skipped (quota)',e)}
 if(!saved)console.error('SARPI: no persistence target accepted the latest state');
}'''
s = s[:start] + new + s[end:]
html.write_text(s, encoding="utf-8")

kotlin = Path("app/src/main/java/com/sarpi/roomcare/MainActivity.kt")
k = kotlin.read_text(encoding="utf-8")
if "fun loadState()" not in k:
    anchor = "    private class PrintBridge(private val activity: Activity) {\n"
    if anchor not in k:
        raise SystemExit("PrintBridge class anchor missing")
    methods = """    private class PrintBridge(private val activity: Activity) {
        @JavascriptInterface
        fun loadState(): String {
            return try {
                val stateFile = java.io.File(activity.filesDir, "sarpi-roomcare-state.json")
                if (stateFile.isFile) stateFile.readText(Charsets.UTF_8) else ""
            } catch (_: Exception) {
                ""
            }
        }

        @JavascriptInterface
        @Synchronized
        fun saveState(state: String): Boolean {
            return try {
                if (state.length > 100_000_000) return false
                val stateFile = java.io.File(activity.filesDir, "sarpi-roomcare-state.json")
                val tempFile = java.io.File(activity.filesDir, "sarpi-roomcare-state.json.tmp")
                tempFile.writeText(state, Charsets.UTF_8)
                if (stateFile.exists() && !stateFile.delete()) return false
                if (!tempFile.renameTo(stateFile)) {
                    tempFile.copyTo(stateFile, overwrite = true)
                    tempFile.delete()
                }
                stateFile.isFile && stateFile.length() > 0
            } catch (_: Exception) {
                false
            }
        }
"""
    k = k.replace(anchor, methods, 1)
kotlin.write_text(k, encoding="utf-8")

gradle = Path("app/build.gradle")
g = gradle.read_text(encoding="utf-8")
m = re.search(r"versionCode\s+(\d+)", g)
if not m:
    raise SystemExit("versionCode not found")
g = g[:m.start(1)] + str(int(m.group(1)) + 1) + g[m.end(1):]
g, count = re.subn(r"versionName\s+['\"][^'\"]+['\"]", "versionName '2.1'", g, count=1)
if count != 1:
    raise SystemExit("versionName not found")
if "signingConfigs {" not in g:
    anchor = "android {"
    signing = """android {
    signingConfigs {
        sarpiStable {
            storeFile file(System.getProperty("user.home") + "/.android/sarpi-roomcare.keystore")
            storePassword "sarpi-roomcare-2026"
            keyAlias "sarpi-roomcare"
            keyPassword "sarpi-roomcare-2026"
        }
    }
    buildTypes {
        debug {
            signingConfig signingConfigs.sarpiStable
        }
    }
"""
    if anchor not in g:
        raise SystemExit("android block missing for stable signing")
    g = g.replace(anchor, signing, 1)
gradle.write_text(g, encoding="utf-8")
