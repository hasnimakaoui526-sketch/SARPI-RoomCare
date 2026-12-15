from pathlib import Path
import re

html = Path("app/src/main/assets/index.html")
s = html.read_text(encoding="utf-8")
old = "document.getElementById('backupData')?.addEventListener('click',()=>{const blob=new Blob([JSON.stringify(db,null,2)],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='SARPI-RoomCare-Backup-'+today()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500);});"
new = "document.getElementById('backupData')?.addEventListener('click',()=>{const payload=JSON.stringify(db,null,2),name='SARPI-RoomCare-Backup-'+today()+'.json';if(window.AndroidBridge&&typeof AndroidBridge.exportBackup==='function'){const ok=AndroidBridge.exportBackup(payload,name);if(!ok)alert('تعذر بدء حفظ النسخة الاحتياطية.');}else{const blob=new Blob([payload],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500);}});"
if old not in s:
    raise SystemExit("Backup button binding not found")
s = s.replace(old, new, 1)
html.write_text(s, encoding="utf-8")

kt = Path("app/src/main/java/com/sarpi/roomcare/MainActivity.kt")
k = kt.read_text(encoding="utf-8")
anchor = "    private val fileRequestCode = 7412\n"
if "private val backupRequestCode" not in k:
    if anchor not in k: raise SystemExit("file request code anchor missing")
    k = k.replace(anchor, anchor + '    private val backupRequestCode = 7413\n    private var pendingBackupContent: String? = null\n    private var pendingBackupName: String = "SARPI-RoomCare-Backup.json"\n', 1)

old_block = """                return try {
                    val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
                        addCategory(Intent.CATEGORY_OPENABLE)
                        type = "image/*"
                        putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true)
                    }
                    startActivityForResult(Intent.createChooser(intent, "اختر صور الملاحظة"), fileRequestCode)
                    true
                } catch (_: Exception) {
                    try {
                        val fallback = Intent(Intent.ACTION_GET_CONTENT).apply {
                            addCategory(Intent.CATEGORY_OPENABLE)
                            type = "image/*"
                            putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true)
                        }
                        startActivityForResult(Intent.createChooser(fallback, "اختر صور الملاحظة"), fileRequestCode)
"""
new_block = """                val accept = fileChooserParams?.acceptTypes?.joinToString(" ").orEmpty().lowercase()
                val isBackupFile = accept.contains("json")
                val chooserTitle = if (isBackupFile) "اختر ملف النسخة الاحتياطية" else "اختر صور الملاحظة"
                val chooserType = if (isBackupFile) "*/*" else "image/*"
                return try {
                    val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
                        addCategory(Intent.CATEGORY_OPENABLE)
                        type = chooserType
                        putExtra(Intent.EXTRA_ALLOW_MULTIPLE, !isBackupFile)
                        if (isBackupFile) putExtra(Intent.EXTRA_MIME_TYPES, arrayOf("application/json", "text/json"))
                    }
                    startActivityForResult(Intent.createChooser(intent, chooserTitle), fileRequestCode)
                    true
                } catch (_: Exception) {
                    try {
                        val fallback = Intent(Intent.ACTION_GET_CONTENT).apply {
                            addCategory(Intent.CATEGORY_OPENABLE)
                            type = chooserType
                            putExtra(Intent.EXTRA_ALLOW_MULTIPLE, !isBackupFile)
                            if (isBackupFile) putExtra(Intent.EXTRA_MIME_TYPES, arrayOf("application/json", "text/json"))
                        }
                        startActivityForResult(Intent.createChooser(fallback, chooserTitle), fileRequestCode)
"""
if old_block in k:
    k = k.replace(old_block, new_block, 1)
elif 'val isBackupFile = accept.contains("json")' not in k:
    raise SystemExit("File chooser block not found")

marker = "        if (requestCode == fileRequestCode) {\n"
if "if (requestCode == backupRequestCode)" not in k:
    if marker not in k: raise SystemExit("onActivityResult file branch missing")
    branch = """        if (requestCode == backupRequestCode) {
            val json = pendingBackupContent
            val uri = data?.data
            try {
                if (resultCode == RESULT_OK && uri != null && json != null) {
                    val output = contentResolver.openOutputStream(uri)
                        ?: throw IllegalStateException("Cannot open backup destination")
                    output.use { it.write(json.toByteArray(Charsets.UTF_8)) }
                    Toast.makeText(this, "تم حفظ النسخة الاحتياطية بنجاح", Toast.LENGTH_LONG).show()
                } else if (resultCode != RESULT_CANCELED) {
                    Toast.makeText(this, "تعذر حفظ النسخة الاحتياطية", Toast.LENGTH_LONG).show()
                }
            } catch (_: Exception) {
                Toast.makeText(this, "حدث خطأ أثناء حفظ النسخة الاحتياطية", Toast.LENGTH_LONG).show()
            } finally {
                pendingBackupContent = null
            }
            return
        }
"""
    k = k.replace(marker, branch + marker, 1)

if "private fun requestBackupExport" not in k:
    insert_at = "    private class PrintBridge(private val activity: Activity) {\n"
    if insert_at not in k: raise SystemExit("PrintBridge insertion point missing")
    method = """    private fun requestBackupExport(json: String, fileName: String) {
        runOnUiThread {
            pendingBackupContent = json
            pendingBackupName = fileName.ifBlank { "SARPI-RoomCare-Backup.json" }
            try {
                val intent = Intent(Intent.ACTION_CREATE_DOCUMENT).apply {
                    addCategory(Intent.CATEGORY_OPENABLE)
                    type = "application/json"
                    putExtra(Intent.EXTRA_TITLE, pendingBackupName)
                }
                startActivityForResult(intent, backupRequestCode)
            } catch (_: Exception) {
                pendingBackupContent = null
                Toast.makeText(this, "تعذر فتح نافذة حفظ النسخة الاحتياطية", Toast.LENGTH_LONG).show()
            }
        }
    }

"""
    k = k.replace(insert_at, method + insert_at, 1)

if "fun exportBackup(" not in k:
    anchor = "    private class PrintBridge(private val activity: Activity) {\n"
    if anchor not in k: raise SystemExit("PrintBridge class missing")
    method = """    private class PrintBridge(private val activity: Activity) {
        @JavascriptInterface
        fun exportBackup(json: String, fileName: String): Boolean {
            if (json.length > 100_000_000) return false
            activity.requestBackupExport(json, fileName)
            return true
        }
"""
    k = k.replace(anchor, method, 1)

k = k.replace("private class PrintBridge(private val activity: Activity)", "private class PrintBridge(private val activity: MainActivity)", 1)
kt.write_text(k, encoding="utf-8")

gradle = Path("app/build.gradle")
g = gradle.read_text(encoding="utf-8")
m = re.search(r"versionCode\s+(\d+)", g)
if not m: raise SystemExit("versionCode missing")
g = g[:m.start(1)] + str(int(m.group(1)) + 1) + g[m.end(1):]
g, n = re.subn(r"versionName\s+['\"][^'\"]+['\"]", "versionName '2.2'", g, count=1)
if n != 1: raise SystemExit("versionName missing")
gradle.write_text(g, encoding="utf-8")
