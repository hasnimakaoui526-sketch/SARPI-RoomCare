from pathlib import Path
import re

p=Path("app/src/main/assets/index.html")
s=p.read_text(encoding="utf-8")
marker="SARPI-REMOVE-DASHBOARD-TOOLS-V20"
if marker in s:
    raise SystemExit("Dashboard/tools removal V20 already applied.")

home_pattern=r'\n<button class="module-card" data-open="advanced">.*?</button>'
s,n=re.subn(home_pattern,"",s,count=1,flags=re.S)
if n!=1:
    raise SystemExit("Dashboard tile was not found exactly once.")

advanced_pattern=r'function advancedPage\(\)\{.*?\n\}\nfunction historyCard'
s,n=re.subn(advanced_pattern,"function historyCard",s,count=1,flags=re.S)
if n!=1:
    raise SystemExit("Advanced dashboard/tools page block was not found exactly once.")

old="tab==='advanced'?advancedPage():monitorPage()"
if s.count(old)!=1:
    raise SystemExit("Advanced route selector was not found exactly once.")
s=s.replace(old,"monitorPage()",1)

s=s.replace("function render(){", "/* "+marker+" */\nfunction render(){",1)

checks={
 "dashboard home tile removed": 'data-open="advanced"' not in s and "لوحة المؤشرات والأدوات" not in s,
 "dashboard/tools page removed": "function advancedPage()" not in s and "مركز الأدوات" not in s,
 "no advanced tab route remains": "tab==='advanced'" not in s,
 "main rooms/materials/monitor pages retained": all(x in s for x in ["data-open=\"rooms\"","data-open=\"materials\"","data-open=\"monitor\""]),
 "worker full-screen profile patch retained": "SARPI-WORKER-PROFILE-FULLSCREEN-V19" in s,
}
for label,ok in checks.items():
 print(("PASS" if ok else "FAIL")+": "+label)
if not all(checks.values()):
 raise SystemExit("Dashboard/tools removal validation failed.")
p.write_text(s,encoding="utf-8")
print("PASS: Dashboard and tools removed; core work sections retained.")
