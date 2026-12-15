from pathlib import Path
import re

html = Path("app/src/main/assets/index.html")
s = html.read_text(encoding="utf-8")

if "SARPI-ROOM-PLAN-MENU-V2" in s:
    raise SystemExit("Dedicated room-plan menu already installed.")

home_card = r'''<button class="module-card" id="sarpi-layout-launch" type="button"><span class="module-emblem">${svg('rooms')}</span><span class="module-copy"><small>05 · RESIDENCE PLANS</small><strong>مخطط الغرف</strong><span>مخطط الإقامتين وإدارة توزيع الغرف.</span></span><span class="module-arrow">${svg('back')}</span></button>'''
pattern = re.compile(r'(<button class="module-card" data-open="advanced">.*?</button>)(\s*</div>)', re.S)
s, count = pattern.subn(lambda m: m.group(1) + "\n" + home_card + m.group(2), s, count=1)
if count != 1:
    raise SystemExit("Could not locate the home-page module grid; no menu icon was inserted.")

old_launcher = '<button id="sarpi-layout-launch" type="button">▦ مخطط الإقامة</button>'
if old_launcher not in s:
    raise SystemExit("The previous room-plan launcher was not found.")
s = s.replace(old_launcher, "", 1)

s, style_count = re.subn(r'#sarpi-layout-launch\{[^}]*\}', '', s, count=1)
if style_count != 1:
    raise SystemExit("Could not remove the old floating-button style.")

old_tools = ' <div class="sl-tools">'
new_tools = ''' <div class="sl-residences" role="tablist" aria-label="اختيار الإقامة">
  <button class="sl-res-tab active" type="button" data-layout-residence="res1">الإقامة الأولى</button>
  <button class="sl-res-tab" type="button" data-layout-residence="res2">الإقامة الثانية</button>
 </div>
 <div id="sl-res2-placeholder" class="sl-res2-placeholder" style="display:none">
  <div class="sl-res2-icon">Ⅱ</div><strong>مخطط الإقامة الثانية</strong>
  <p>هذا القسم مستقل. سنضيف مخططه حسب التصميم الذي تحدده لاحقاً.</p>
 </div>
 <div id="sl-plan-section">
 <div class="sl-tools">'''
if old_tools not in s:
    raise SystemExit("Planner tools insertion point missing.")
s = s.replace(old_tools, new_tools, 1)

old_stats = ' <div class="sl-stats"><span>الغرف: <b id="sl-count">0</b></span><span>الخانات الفارغة: <b id="sl-empty">240</b></span></div>'
if old_stats not in s:
    raise SystemExit("Planner statistics block missing.")
s = s.replace(old_stats, old_stats + '\n </div>', 1)

s = s.replace('<div class="sl-title">مخطط الإقامة الذكي</div>', '<div class="sl-title">مخطط الغرف</div>', 1)
s = s.replace('aria-label="مخطط الإقامة الذكي"', 'aria-label="مخطط الغرف"', 1)

css = r'''
#sarpi-layout-overlay .sl-residences{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:12px 0}
#sarpi-layout-overlay .sl-res-tab{border:1px solid #66552f;border-radius:12px;background:#151515;color:#cfc2a5;padding:12px 8px;font-size:13px;font-weight:800}
#sarpi-layout-overlay .sl-res-tab.active{background:linear-gradient(145deg,#332817,#191713);border-color:#d0aa56;color:#f1d58f;box-shadow:inset 0 0 0 1px #b18a3b33}
#sarpi-layout-overlay .sl-res2-placeholder{min-height:240px;border:1px dashed #80652c;border-radius:16px;background:linear-gradient(145deg,#171717,#101010);display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:26px 18px;color:#f1d58f}
#sarpi-layout-overlay .sl-res2-placeholder p{font-size:12px;line-height:1.8;color:#b9b1a0;max-width:270px;margin:8px 0 0}
#sarpi-layout-overlay .sl-res2-icon{width:52px;height:52px;border:1px solid #80652c;border-radius:16px;display:grid;place-items:center;font-size:25px;margin-bottom:12px;background:#221d14}
'''
s = s.replace("</style>", css + "\n/* SARPI-ROOM-PLAN-MENU-V2 */\n</style>", 1)

old_init = """ const launch=document.getElementById('sarpi-layout-launch'),panel=document.getElementById('sarpi-layout-overlay');
 if(!launch||!panel||launch.dataset.ready)return;launch.dataset.ready='1';"""
new_init = """ const panel=document.getElementById('sarpi-layout-overlay');
 if(!panel||panel.dataset.ready)return;panel.dataset.ready='1';"""
if old_init not in s:
    raise SystemExit("Planner launcher initialization code not found.")
s = s.replace(old_init, new_init, 1)

old_var = " let rooms=[],nextId=1,history=[],drag=null,addMode=false,deleteMode=false;"
new_var = " let rooms=[],nextId=1,history=[],drag=null,addMode=false,deleteMode=false,layoutResidence='res1',isSaved=false;"
if old_var not in s:
    raise SystemExit("Planner state declaration not found.")
s = s.replace(old_var, new_var, 1)

old_click = " launch.addEventListener('click',()=>{load();render();panel.classList.add('open')});"
new_click = """ document.addEventListener('click',e=>{const launch=e.target.closest('#sarpi-layout-launch');if(!launch)return;layoutResidence='res1';document.querySelectorAll('[data-layout-residence]').forEach(b=>b.classList.toggle('active',b.dataset.layoutResidence==='res1'));document.getElementById('sl-plan-section').style.display='block';document.getElementById('sl-res2-placeholder').style.display='none';load();render();panel.classList.add('open')});
 document.querySelectorAll('[data-layout-residence]').forEach(b=>b.addEventListener('click',()=>{layoutResidence=b.dataset.layoutResidence;document.querySelectorAll('[data-layout-residence]').forEach(x=>x.classList.toggle('active',x===b));const first=layoutResidence==='res1';document.getElementById('sl-plan-section').style.display=first?'block':'none';document.getElementById('sl-res2-placeholder').style.display=first?'none':'flex';addMode=false;deleteMode=false;document.getElementById('sl-add').textContent='＋ إضافة غرفة';hint(first?'المخطط الخاص بالإقامة الأولى.':'سنجهز مخطط الإقامة الثانية حسب تعليماتك لاحقاً.') }));"""
if old_click not in s:
    raise SystemExit("Planner launcher click handler not found.")
s = s.replace(old_click, new_click, 1)

s = s.replace("هل تريد حذف جميع الغرف من المخطط؟", "هل تريد حذف جميع الغرف من مخطط الإقامة الأولى؟", 1)
s = s.replace("SARPI-residence-plan.png", "SARPI-residence-one-plan.png", 1)

required_geometry = [
    'viewBox="0 0 600 360"',
    'X=20,Y=20,CW=28,CH=28,COLS=20,ROWS=12',
    'x="578" y="267" width="14" height="48"',
    'L560 267 A20 20 0 0 0 580 287',
]
if not all(x in s for x in required_geometry):
    raise SystemExit("The original 20x12 plan geometry or entrance changed unexpectedly.")
if 'id="sarpi-layout-launch"' not in s or 'data-layout-residence="res1"' not in s or 'data-layout-residence="res2"' not in s:
    raise SystemExit("The dedicated room-plan menu or residence selectors are incomplete.")

html.write_text(s, encoding="utf-8")
print("PASS: one home-page icon named مخطط الغرف installed.")
print("PASS: residence one uses the original 20x12 plan with unchanged dimensions and entrance.")
print("PASS: residence two is shown separately without inventing its plan.")

gradle = Path("app/build.gradle")
g = gradle.read_text(encoding="utf-8")
m = re.search(r"versionCode\s+(\d+)", g)
if not m:
    raise SystemExit("APK versionCode not found.")
g = g[:m.start(1)] + str(int(m.group(1)) + 1) + g[m.end(1):]
vm = re.search(r"versionName\s+['\"]([^'\"]+)['\"]", g)
if not vm:
    raise SystemExit("versionName not found.")
parts = vm.group(1).split(".")
try:
    parts[-1] = str(int(parts[-1]) + 1)
except ValueError:
    parts.append("1")
g = g[:vm.start(1)] + ".".join(parts) + g[vm.end(1):]
gradle.write_text(g, encoding="utf-8")
