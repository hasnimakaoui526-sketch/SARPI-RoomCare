from pathlib import Path
import re
p=Path("app/src/main/assets/index.html")
s=p.read_text(encoding="utf-8")
if "SARPI-BED-FINDER-ELITE-V1" in s: raise SystemExit("Already installed")
card=r'''<button class="module-card" id="sarpi-bedfinder-launch" type="button"><span class="module-emblem">▤</span><span class="module-copy"><small>06 · SMART ACCOMMODATION</small><strong>دليل الأسرة</strong><span>تحديد الأسرة الشاغرة داخل الإقامتين.</span></span><span class="module-arrow">‹</span></button>'''
pat=re.compile(r'(<button class="module-card" id="sarpi-layout-launch".*?</button>)(\s*</div>)',re.S)
s,n=pat.subn(lambda m:m.group(1)+"\n"+card+m.group(2),s,count=1)
if n!=1: raise SystemExit("Home planner icon anchor missing")
feature=r"""
<style id="sarpi-bedfinder-style">
#sarpi-bedfinder{position:fixed;inset:0;z-index:100010;display:none;overflow:auto;background:radial-gradient(ellipse at 50% -10%,#3a2c18,#101014 46%,#090a0d);color:#f5eddd;padding:14px}
#sarpi-bedfinder.open{display:block}#sarpi-bedfinder button{font:inherit;cursor:pointer}
#sarpi-bedfinder .bf-head{display:flex;align-items:center;justify-content:space-between;margin-bottom:14px}
#sarpi-bedfinder .bf-brand{color:#e7c77f;font-size:17px;font-weight:900}
#sarpi-bedfinder .bf-close{width:39px;height:39px;border:1px solid #826b3c;border-radius:13px;background:#1b1a18;color:#edcf8d;font-size:20px}
#sarpi-bedfinder .bf-residences{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:12px 0}
#sarpi-bedfinder .bf-res{border:1px solid #67532f;border-radius:13px;background:#171717;color:#c9b88f;padding:12px 7px;font-weight:800}
#sarpi-bedfinder .bf-res.active{background:linear-gradient(145deg,#4b3920,#191713);border-color:#e3c27a;color:#ffe6ae}
#sarpi-bedfinder .bf-stats{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:10px 0 14px}
#sarpi-bedfinder .bf-stat{border:1px solid #4c402b;border-radius:15px;background:linear-gradient(145deg,#211e18,#151519);padding:11px 5px;text-align:center}
#sarpi-bedfinder .bf-stat b{font-size:23px;color:#f3d99c;display:block}#sarpi-bedfinder .bf-stat small{font-size:10px;color:#b7aa8e}
#sarpi-bedfinder .bf-search{width:100%;box-sizing:border-box;background:#171719;border:1px solid #57482d;border-radius:12px;padding:11px 13px;color:#fff;margin:0 0 12px}
#sarpi-bedfinder .bf-room{border:1px solid #4e422d;border-radius:16px;background:linear-gradient(145deg,#1d1c1a,#121318);padding:12px;margin:9px 0}
#sarpi-bedfinder .bf-roomtop{display:flex;align-items:center;justify-content:space-between;margin-bottom:10px}
#sarpi-bedfinder .bf-roomno{font-size:15px;font-weight:900;color:#f0d69b}
#sarpi-bedfinder .bf-map{border:1px solid #77613a;border-radius:9px;background:#211d16;color:#e9c77c;padding:6px 9px;font-size:12px}
#sarpi-bedfinder .bf-beds{display:grid;grid-template-columns:1fr 1fr;gap:9px}
#sarpi-bedfinder .bf-bed{min-height:76px;border:1px solid #365a40;border-radius:12px;background:linear-gradient(145deg,#14271b,#101a14);color:#a9e5b6;padding:9px 5px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:5px}
#sarpi-bedfinder .bf-bed.occupied{border-color:#70413d;background:linear-gradient(145deg,#321d1d,#1b1415);color:#e5a19a}
#sarpi-bedfinder .bf-bed b{font-size:11px}#sarpi-bedfinder .bf-bed small{font-size:10px;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#sarpi-bedfinder .bf-empty{padding:28px 12px;text-align:center;color:#c8b78f;border:1px dashed #67532f;border-radius:15px}
#sarpi-bedfinder .bf-foot{display:flex;justify-content:center;gap:15px;color:#b7aa8e;font-size:10px;margin:14px 0}
#sarpi-bedfinder .bf-dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-left:4px;background:#5ed17d}#sarpi-bedfinder .bf-dot.red{background:#df746d}
#sarpi-bedfinder .bf-highlight{animation:bfPulse 1s ease-in-out 3}#sarpi-bedfinder .bf-highlight rect{stroke:#ffe28e!important;stroke-width:3!important;filter:drop-shadow(0 0 9px #edc76d)}
@keyframes bfPulse{0%,100%{opacity:1}50%{opacity:.38}}
</style>
<section id="sarpi-bedfinder" aria-label="دليل الأسرة الذكي">
 <div class="bf-head"><div class="bf-brand">ROOMCARE · ELITE</div><button class="bf-close" id="bf-close">×</button></div>
 <div class="bf-residences"><button class="bf-res active" data-bf-res="res1">Ⅰ · الإقامة الأولى</button><button class="bf-res" data-bf-res="res2">Ⅱ · الإقامة الثانية</button></div>
 <div class="bf-stats"><div class="bf-stat">▦<b id="bf-total">0</b><small>غرف مفتوحة</small></div><div class="bf-stat">▤<b id="bf-vacant">0</b><small>أسرة فارغة</small></div><div class="bf-stat">♙<b id="bf-full">0</b><small>أسرة مشغولة</small></div></div>
 <input class="bf-search" id="bf-search" type="search" inputmode="numeric" placeholder="⌕  رقم الغرفة">
 <div id="bf-room-list"></div><div class="bf-foot"><span><i class="bf-dot"></i>فارغ</span><span><i class="bf-dot red"></i>مشغول</span></div>
</section>
<script>
/* SARPI-BED-FINDER-ELITE-V1 */
(()=>{const panel=document.getElementById('sarpi-bedfinder');if(!panel||panel.dataset.ready)return;panel.dataset.ready='1';let residence='res1';
const $=id=>document.getElementById(id);
const esc=v=>String(v==null?'':v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function getRooms(){return (Array.isArray(db.rooms)?db.rooms:[]).filter(r=>r.residenceId===residence).sort((a,b)=>Number(a.number)-Number(b.number))}
function render(){const all=getRooms(),active=all.filter(r=>r.status==='open');let vacant=0,occupied=0;
active.forEach(r=>{const n=(Array.isArray(r.people)?r.people:[]).filter(x=>String(x||'').trim()).length;occupied+=Math.min(2,n);vacant+=2-Math.min(2,n)});
$('bf-total').textContent=active.length;$('bf-vacant').textContent=vacant;$('bf-full').textContent=occupied;
const q=$('bf-search').value.trim(),shown=active.filter(r=>!q||String(r.number).includes(q));
$('bf-room-list').innerHTML=shown.length?shown.map(r=>{const people=Array.isArray(r.people)?r.people:[];let beds='';
for(let i=0;i<2;i++){const name=String(people[i]||'').trim();beds+='<button class="bf-bed '+(name?'occupied':'')+'" data-bf-bed="'+i+'" data-bf-roomno="'+esc(r.number)+'"><span style="font-size:24px">▤</span><b>السرير '+(i+1)+'</b><small>'+(name?esc(name):'فارغ')+'</small></button>'}
return '<article class="bf-room"><div class="bf-roomtop"><span class="bf-roomno">▣ '+esc(r.number)+'</span><button class="bf-map" data-bf-map="'+esc(r.number)+'">⌖</button></div><div class="bf-beds">'+beds+'</div></article>'}).join(''):'<div class="bf-empty">⌕</div>'}
function show(){panel.classList.add('open');$('bf-search').value='';render()}
function locate(number){panel.classList.remove('open');const launch=document.getElementById('sarpi-layout-launch');if(!launch)return;launch.click();const tab=document.querySelector('[data-layout-residence="'+residence+'"]');if(tab)tab.click();setTimeout(()=>{const g=[...document.querySelectorAll('#sl-rooms .sl-room')].find(x=>x.querySelector('text')&&x.querySelector('text').textContent===String(number));if(g){g.classList.add('bf-highlight');g.scrollIntoView({block:'center',behavior:'smooth'});setTimeout(()=>g.classList.remove('bf-highlight'),3300)}else if(typeof hint==='function')hint('الغرفة غير مضافة إلى المخطط بعد.')},180)}
document.addEventListener('click',e=>{if(e.target.closest('#sarpi-bedfinder-launch'))show()});
$('bf-close').onclick=()=>panel.classList.remove('open');panel.querySelectorAll('[data-bf-res]').forEach(b=>b.onclick=()=>{residence=b.dataset.bfRes;panel.querySelectorAll('[data-bf-res]').forEach(x=>x.classList.toggle('active',x===b));render()});
$('bf-search').addEventListener('input',render);panel.addEventListener('click',e=>{const m=e.target.closest('[data-bf-map]'),b=e.target.closest('[data-bf-bed]');if(m)locate(m.dataset.bfMap);else if(b)locate(b.dataset.bfRoomno)});
})();
</script>
"""
if "</body></html>" not in s: raise SystemExit("HTML close tags missing")
idx=s.rfind("</body></html>")\nif idx < 0: raise SystemExit("Final HTML closing tags missing")\ns=s[:idx]+feature+"\\n"+s[idx:]
p.write_text(s,encoding="utf-8")
g=Path("app/build.gradle");v=g.read_text(encoding="utf-8");m=re.search(r"versionCode\s+(\d+)",v)
if not m: raise SystemExit("versionCode missing")
v=v[:m.start(1)]+str(int(m.group(1))+1)+v[m.end(1):]
m=re.search(r"versionName\s+['\"]([^'\"]+)['\"]",v)
if not m: raise SystemExit("versionName missing")
parts=m.group(1).split(".")
try: parts[-1]=str(int(parts[-1])+1)
except ValueError: parts.append("1")
v=v[:m.start(1)]+".".join(parts)+v[m.end(1):]
g.write_text(v,encoding="utf-8")
print("PASS: icon-led smart bed finder, two beds per room, both residences, map highlight.")
