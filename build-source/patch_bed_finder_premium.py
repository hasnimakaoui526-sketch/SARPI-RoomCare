from pathlib import Path
import re

p=Path("app/src/main/assets/index.html")
s=p.read_text(encoding="utf-8")
if "SARPI-BED-FINDER-PREMIUM-V2" in s:
    raise SystemExit("Premium bed finder already applied.")

css=r"""
<style id="sarpi-bedfinder-style">
#sarpi-bedfinder{position:fixed;inset:0;z-index:100010;display:none;overflow:hidden;box-sizing:border-box;height:100vh;height:100dvh;padding:12px;background:radial-gradient(ellipse at 50% -12%,#594322 0%,#191712 34%,#090b10 78%);color:#f4ead4;direction:rtl;font-family:inherit}
#sarpi-bedfinder *{box-sizing:border-box}
#sarpi-bedfinder.open{display:flex;flex-direction:column;gap:9px}
#sarpi-bedfinder button{font:inherit;cursor:pointer;-webkit-tap-highlight-color:transparent}
#sarpi-bedfinder .bf-head{height:38px;flex:none;display:flex;align-items:center;justify-content:space-between}
#sarpi-bedfinder .bf-brand{display:flex;align-items:center;gap:9px;color:#f1d28c;font-size:15px;font-weight:900;letter-spacing:.4px}
#sarpi-bedfinder .bf-brandmark{width:34px;height:34px;display:grid;place-items:center;border:1px solid #98743a;border-radius:11px;background:linear-gradient(145deg,#4b381d,#18140e);font-size:18px;box-shadow:0 4px 14px #0008}
#sarpi-bedfinder .bf-close{width:36px;height:36px;border:1px solid #65502e;border-radius:12px;background:#171719;color:#e8c77f;font-size:20px}
#sarpi-bedfinder .bf-residences{height:43px;flex:none;display:grid;grid-template-columns:1fr 1fr;gap:8px}
#sarpi-bedfinder .bf-res{border:1px solid #55472f;border-radius:13px;background:linear-gradient(145deg,#1a1a1c,#111216);color:#bdb08f;font-weight:800;font-size:12px;box-shadow:inset 0 1px #ffffff08}
#sarpi-bedfinder .bf-res.active{border-color:#d4ae65;background:linear-gradient(120deg,#594322,#241d12);color:#ffe6b0;box-shadow:0 4px 15px #0006,inset 0 1px #fff2}
#sarpi-bedfinder .bf-stats{height:67px;flex:none;display:grid;grid-template-columns:repeat(3,1fr);gap:7px}
#sarpi-bedfinder .bf-stat{position:relative;overflow:hidden;border:1px solid #403722;border-radius:14px;background:linear-gradient(145deg,#201e19,#111318);padding:7px 5px;text-align:center}
#sarpi-bedfinder .bf-stat:after{content:"";position:absolute;inset:auto 15% 0;height:1px;background:linear-gradient(90deg,transparent,#b58c4a,transparent)}
#sarpi-bedfinder .bf-stat .bf-stat-icon{font-size:13px;color:#b89552;display:block;line-height:16px}
#sarpi-bedfinder .bf-stat b{font-size:21px;line-height:23px;color:#f2d79d;display:block;font-weight:900}
#sarpi-bedfinder .bf-stat small{font-size:9px;color:#b7aa8e;white-space:nowrap}
#sarpi-bedfinder .bf-searchrow{height:39px;flex:none;display:flex;gap:7px}
#sarpi-bedfinder .bf-search{width:100%;min-width:0;background:#141519;border:1px solid #51432d;border-radius:12px;padding:0 12px;color:#fff;font-size:12px;outline:none}
#sarpi-bedfinder .bf-search:focus{border-color:#d1ad69;box-shadow:0 0 0 2px #c89e4c20}
#sarpi-bedfinder .bf-search::placeholder{color:#9d927a}
#sarpi-bedfinder .bf-grid{flex:1;min-height:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:repeat(3,minmax(0,1fr));gap:8px}
#sarpi-bedfinder .bf-room{min-width:0;min-height:0;overflow:hidden;border:1px solid #51432c;border-radius:15px;background:linear-gradient(145deg,#24211b,#13151a 78%);padding:8px;display:flex;flex-direction:column;justify-content:space-between;box-shadow:0 5px 14px #0005,inset 0 1px #ffffff0a}
#sarpi-bedfinder .bf-roomtop{display:flex;align-items:center;justify-content:space-between;gap:4px;min-height:21px}
#sarpi-bedfinder .bf-roomno{font-size:12px;font-weight:900;color:#f0d69b;white-space:nowrap}
#sarpi-bedfinder .bf-map{width:25px;height:25px;flex:none;border:1px solid #766039;border-radius:8px;background:#211d16;color:#edcf8d;font-size:15px;line-height:1}
#sarpi-bedfinder .bf-beds{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-top:6px;min-height:0;flex:1}
#sarpi-bedfinder .bf-bed{min-width:0;min-height:0;border:1px solid #396046;border-radius:10px;background:linear-gradient(150deg,#173021,#101b16);color:#a9e5b6;padding:4px 2px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px}
#sarpi-bedfinder .bf-bed.occupied{border-color:#70413d;background:linear-gradient(150deg,#3a2221,#1c1416);color:#e6aaa0}
#sarpi-bedfinder .bf-bed .bf-bedicon{font-size:18px;line-height:19px}
#sarpi-bedfinder .bf-bed b{font-size:9px;line-height:12px}
#sarpi-bedfinder .bf-bed small{display:block;width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;text-align:center;font-size:8px;line-height:11px;opacity:.88}
#sarpi-bedfinder .bf-empty{grid-column:1/-1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:9px;border:1px dashed #6a5736;border-radius:16px;color:#d7c49a;background:#15151566;font-size:12px}
#sarpi-bedfinder .bf-empty span{font-size:28px;color:#c9a35e}
#sarpi-bedfinder .bf-bottom{height:48px;flex:none;display:grid;grid-template-columns:1fr auto 1fr;align-items:center;gap:6px;border-top:1px solid #ffffff12;padding-top:5px}
#sarpi-bedfinder .bf-legend{display:flex;align-items:center;gap:8px;font-size:9px;color:#bdb29a;white-space:nowrap}
#sarpi-bedfinder .bf-key{display:inline-block;width:7px;height:7px;border-radius:50%;background:#64cf85;margin-left:3px}
#sarpi-bedfinder .bf-key.red{background:#df786e}
#sarpi-bedfinder .bf-pages{display:flex;align-items:center;gap:7px;justify-content:center}
#sarpi-bedfinder .bf-pagebtn{width:31px;height:31px;border:1px solid #665333;border-radius:10px;background:linear-gradient(145deg,#302719,#171614);color:#f1d28c;font-size:17px}
#sarpi-bedfinder .bf-pagebtn:disabled{opacity:.25}
#sarpi-bedfinder .bf-pagecount{min-width:38px;text-align:center;font-size:10px;color:#d8c08d;font-weight:800;direction:ltr}
#sarpi-bedfinder .bf-totalhint{text-align:left;font-size:9px;color:#9e947f;white-space:nowrap}
#sarpi-bedfinder .bf-highlight{animation:bfPulse 1s ease-in-out 3}
#sarpi-bedfinder .bf-highlight rect{stroke:#ffe28e!important;stroke-width:3!important;filter:drop-shadow(0 0 9px #edc76d)}
@keyframes bfPulse{0%,100%{opacity:1}50%{opacity:.38}}
@media(max-height:680px){#sarpi-bedfinder{padding:8px;gap:6px}#sarpi-bedfinder .bf-stat{padding:4px}#sarpi-bedfinder .bf-stats{height:56px}#sarpi-bedfinder .bf-room{padding:5px}#sarpi-bedfinder .bf-bottom{height:40px}}
</style>
"""
section=r"""
<section id="sarpi-bedfinder" aria-label="دليل الأسرة الذكي">
 <div class="bf-head"><div class="bf-brand"><span class="bf-brandmark">▤</span><span>دليل الأسرة <small style="display:block;font-size:8px;color:#a9956c;letter-spacing:1.5px">SARPI · ROOMCARE ELITE</small></span></div><button class="bf-close" id="bf-close">×</button></div>
 <div class="bf-residences"><button class="bf-res active" data-bf-res="res1">Ⅰ　الإقامة الأولى</button><button class="bf-res" data-bf-res="res2">Ⅱ　الإقامة الثانية</button></div>
 <div class="bf-stats"><div class="bf-stat"><span class="bf-stat-icon">▦</span><b id="bf-total">0</b><small>غرف مفتوحة</small></div><div class="bf-stat"><span class="bf-stat-icon">▤</span><b id="bf-vacant">0</b><small>أسرة فارغة</small></div><div class="bf-stat"><span class="bf-stat-icon">♙</span><b id="bf-full">0</b><small>أسرة مشغولة</small></div></div>
 <div class="bf-searchrow"><input class="bf-search" id="bf-search" type="search" inputmode="numeric" placeholder="⌕　ابحث برقم الغرفة"></div>
 <div id="bf-room-list" class="bf-grid"></div>
 <div class="bf-bottom"><div class="bf-legend"><span><i class="bf-key"></i>فارغ</span><span><i class="bf-key red"></i>مشغول</span></div><div class="bf-pages"><button class="bf-pagebtn" id="bf-prev" aria-label="السابق">›</button><span class="bf-pagecount" id="bf-page">1 / 1</span><button class="bf-pagebtn" id="bf-next" aria-label="التالي">‹</button></div><div class="bf-totalhint" id="bf-totalhint"></div></div>
</section>
"""
js=r"""
<script>
/* SARPI-BED-FINDER-PREMIUM-V2 */
(()=>{const panel=document.getElementById('sarpi-bedfinder');if(!panel||panel.dataset.premiumReady)return;panel.dataset.premiumReady='1';let residence='res1',page=0;const PAGE_SIZE=6;
const $=id=>document.getElementById(id);
const esc=v=>String(v==null?'':v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function getRooms(){return (Array.isArray(db.rooms)?db.rooms:[]).filter(r=>r.residenceId===residence).sort((a,b)=>Number(a.number)-Number(b.number))}
function render(){const all=getRooms(),active=all.filter(r=>r.status==='open');let vacant=0,occupied=0;
active.forEach(r=>{const n=(Array.isArray(r.people)?r.people:[]).filter(x=>String(x||'').trim()).length;occupied+=Math.min(2,n);vacant+=2-Math.min(2,n)});
$('bf-total').textContent=active.length;$('bf-vacant').textContent=vacant;$('bf-full').textContent=occupied;
const q=$('bf-search').value.trim(),shown=active.filter(r=>!q||String(r.number).includes(q)),pages=Math.max(1,Math.ceil(shown.length/PAGE_SIZE));page=Math.min(page,pages-1);const slice=shown.slice(page*PAGE_SIZE,(page+1)*PAGE_SIZE);
$('bf-page').textContent=(page+1)+' / '+pages;$('bf-prev').disabled=page===0;$('bf-next').disabled=page>=pages-1;$('bf-totalhint').textContent=shown.length+' غرفة';
$('bf-room-list').innerHTML=slice.length?slice.map(r=>{const people=Array.isArray(r.people)?r.people:[];let beds='';
for(let i=0;i<2;i++){const name=String(people[i]||'').trim();beds+='<button class="bf-bed '+(name?'occupied':'')+'" data-bf-bed="'+i+'" data-bf-roomno="'+esc(r.number)+'"><span class="bf-bedicon">▤</span><b>سرير '+(i+1)+'</b><small>'+(name?esc(name):'متاح')+'</small></button>'}
return '<article class="bf-room"><div class="bf-roomtop"><span class="bf-roomno">غرفة '+esc(r.number)+'</span><button class="bf-map" data-bf-map="'+esc(r.number)+'" aria-label="تحديد الغرفة">⌖</button></div><div class="bf-beds">'+beds+'</div></article>'}).join(''):'<div class="bf-empty"><span>⌕</span>'+(q?'لا توجد غرفة بهذا الرقم':'لا توجد غرف مفتوحة')+'</div>'}
function show(){panel.classList.add('open');$('bf-search').value='';page=0;render()}
function locate(number){panel.classList.remove('open');const launch=document.getElementById('sarpi-layout-launch');if(!launch)return;launch.click();const tab=document.querySelector('[data-layout-residence="'+residence+'"]');if(tab)tab.click();setTimeout(()=>{const g=[...document.querySelectorAll('#sl-rooms .sl-room')].find(x=>x.querySelector('text')&&x.querySelector('text').textContent===String(number));if(g){g.classList.add('bf-highlight');g.scrollIntoView({block:'center',behavior:'smooth'});setTimeout(()=>g.classList.remove('bf-highlight'),3300)}else if(typeof hint==='function')hint('الغرفة غير مضافة إلى المخطط بعد.')},180)}
document.addEventListener('click',e=>{if(e.target.closest('#sarpi-bedfinder-launch'))show()});
$('bf-close').onclick=()=>panel.classList.remove('open');
panel.querySelectorAll('[data-bf-res]').forEach(b=>b.onclick=()=>{residence=b.dataset.bfRes;page=0;panel.querySelectorAll('[data-bf-res]').forEach(x=>x.classList.toggle('active',x===b));render()});
$('bf-search').addEventListener('input',()=>{page=0;render()});
$('bf-prev').onclick=()=>{page=Math.max(0,page-1);render()};$('bf-next').onclick=()=>{page++;render()};
panel.addEventListener('click',e=>{const m=e.target.closest('[data-bf-map]'),b=e.target.closest('[data-bf-bed]');if(m)locate(m.dataset.bfMap);else if(b)locate(b.dataset.bfRoomno)});
})();
</script>
"""
# Replace only the bed finder style, section, and script; keep the rest of the app untouched.
s,n=re.subn(r'<style id="sarpi-bedfinder-style">.*?</style>',lambda _:css.strip(),s,count=1,flags=re.S)
if n!=1: raise SystemExit("Bed finder style anchor missing.")
s,n=re.subn(r'<section id="sarpi-bedfinder".*?</section>',lambda _:section.strip(),s,count=1,flags=re.S)
if n!=1: raise SystemExit("Bed finder section anchor missing.")
s,n=re.subn(r'<script>\s*/\*\s*SARPI-BED-FINDER-ELITE-V1\s*\*/.*?</script>',lambda _:js.strip(),s,count=1,flags=re.S)
if n!=1: raise SystemExit("Bed finder script anchor missing.")
p.write_text(s,encoding="utf-8")

# Advance Android package metadata so this is installable as a proper update.
g=Path("app/build.gradle")
build=g.read_text(encoding="utf-8")
m=re.search(r"versionCode\\s+(\\d+)",build)
if not m: raise SystemExit("APK versionCode not found.")
build=build[:m.start(1)]+str(int(m.group(1))+1)+build[m.end(1):]
vm=re.search(r"versionName\\s+['\\"]([^'\\"]+)['\\"]",build)
if not vm: raise SystemExit("APK versionName not found.")
build=build[:vm.start(1)]+"2.13"+build[vm.end(1):]
g.write_text(build,encoding="utf-8")
print("PASS: premium fixed-screen bed finder installed; six rooms per page, no vertical room-list scrolling.")
print("PASS: release metadata advanced to 2.13.")
