from pathlib import Path
import re

p = Path("app/src/main/assets/index.html")
s = p.read_text(encoding="utf-8")
D = "$"
if "SARPI-WORKER-PROFILE-FULLSCREEN-V19" in s:
    raise SystemExit("Worker full-screen profile V19 already applied.")

s, n = re.subn(r'\s*<button class="module-card" id="sarpi-worker-profiles-launch".*?</button>', "", s, count=1, flags=re.S)
if n != 1:
    raise SystemExit("The worker-files dashboard icon was not found exactly once.")

old_person = '<div class="person"><small>' + D + "{r.kind==='responsible'?'المسؤول':'العامل '+(i+1)}</small>" + D + "{esc(name)}</div>"
new_person = (
    '<button type="button" class="person sp-worker-name" data-sp-worker-name="' + D + '{esc(name)}" '
    'data-sp-room-id="' + D + '{esc(r.id)}" data-sp-bed-index="' + D + "{((r.people||[]).findIndex(v=>String(v||'').trim()===name))+1}" + '">'
    '<small>' + D + "{r.kind==='responsible'?'المسؤول':'العامل '+(i+1)}</small>"
    '<strong>' + D + '{esc(name)}</strong><span class="sp-open-hint">فتح الملف الشخصي　›</span></button>'
)
if s.count(old_person) != 1:
    raise SystemExit("Room-page resident name anchor missing.")
s = s.replace(old_person, new_person, 1)

old_preview = "<p>" + D + "{esc(names.join('، ')||'لا يوجد مقيم مسجل')}</p>"
new_preview = (
    '<p class="room-worker-preview">' + D + "{names.length?names.map(name=>{const bed=((r.people||[]).findIndex(v=>String(v||'').trim()===name))+1;"
    "return '<span class=\"sp-worker-name room-worker-name\" data-sp-worker-name=\"'+esc(name)+'\" data-sp-room-id=\"'+esc(r.id)+'\" data-sp-bed-index=\"'+bed+'\">'+esc(name)+'</span>'"
    "}).join('، '):'لا يوجد مقيم مسجل'}</p>"
)
if s.count(old_preview) != 1:
    raise SystemExit("Room-card worker-name anchor missing.")
s = s.replace(old_preview, new_preview, 1)

old_name = '<div class="sp-name">\\'+esc(w.name||\\'عامل دون اسم\\')+\\'</div>'
new_name = '<button type="button" class="sp-name sp-profile-name" data-sp-profile-id="\\'+esc(w.id)+\\'">\\'+esc(w.name||\\'عامل دون اسم\\')+\\'</button>'
if s.count(old_name) != 1:
    raise SystemExit("Worker-directory name anchor missing.")
s = s.replace(old_name, new_name, 1)

feature = r"""
<style id="sarpi-worker-profile-fullscreen-style">
#sarpi-worker-profile-detail{position:fixed;inset:0;z-index:100300;display:none;overflow-y:auto;overscroll-behavior:contain;background:radial-gradient(ellipse at 50% -12%,#49371d 0%,#181713 33%,#080b10 78%);color:#f5eddd;direction:rtl;padding:calc(12px + env(safe-area-inset-top,0px)) 12px calc(18px + env(safe-area-inset-bottom,0px));font-family:inherit}
#sarpi-worker-profile-detail.open{display:block}
#sarpi-worker-profile-detail *{box-sizing:border-box}
#sarpi-worker-profile-detail .wpf-shell{width:100%;max-width:560px;margin:0 auto;min-height:100%}
#sarpi-worker-profile-detail .wpf-head{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:3px 0 13px;border-bottom:1px solid #ffffff16}
#sarpi-worker-profile-detail .wpf-title{font-size:17px;font-weight:900;color:#f1d28c}
#sarpi-worker-profile-detail .wpf-subtitle{font-size:10px;color:#aa9d83;margin-top:3px}
#sarpi-worker-profile-detail .wpf-close{width:40px;height:40px;flex:none;border:1px solid #80663a;border-radius:13px;background:#171719;color:#f3d89e;font-size:23px}
#sarpi-worker-profile-detail .wpf-hero{display:flex;align-items:center;gap:15px;padding:18px 2px 16px}
#sarpi-worker-profile-detail .wpf-photo{width:106px;height:128px;flex:none;object-fit:cover;border:1px solid #d0ad67;border-radius:15px;background:#201c15;box-shadow:0 8px 24px #0008}
#sarpi-worker-profile-detail .wpf-photo-empty{display:grid;place-items:center;color:#d8b875;font-size:31px;background:linear-gradient(145deg,#332919,#151515)}
#sarpi-worker-profile-detail .wpf-name{font-size:19px;font-weight:900;line-height:1.5;color:#f5e5c0;overflow-wrap:anywhere}
#sarpi-worker-profile-detail .wpf-placement{margin-top:7px;color:#d7bd83;font-size:11px;line-height:1.9}
#sarpi-worker-profile-detail .wpf-badge{display:inline-flex;margin-top:7px;border:1px solid #665333;border-radius:20px;padding:5px 9px;color:#e7ce97;background:#211c14;font-size:10px}
#sarpi-worker-profile-detail .wpf-section{margin:9px 0 12px;padding:14px;border:1px solid #57472e;border-radius:17px;background:linear-gradient(145deg,#201e19,#11141a 76%);box-shadow:0 7px 20px #0005}
#sarpi-worker-profile-detail .wpf-section-title{font-size:12px;font-weight:900;color:#e9ca88;margin-bottom:11px}
#sarpi-worker-profile-detail .wpf-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px}
#sarpi-worker-profile-detail .wpf-field{min-width:0;padding:10px;border:1px solid #ffffff12;border-radius:12px;background:#0d1117}
#sarpi-worker-profile-detail .wpf-field small{display:block;font-size:9px;color:#ac9d7b;margin-bottom:5px}
#sarpi-worker-profile-detail .wpf-field b{display:block;color:#f2ead9;font-size:12px;font-weight:800;line-height:1.65;overflow-wrap:anywhere;word-break:break-word}
#sarpi-worker-profile-detail .wpf-wide{grid-column:1/-1}
#sarpi-worker-profile-detail .wpf-foot{padding:10px 3px 4px;text-align:center;color:#8f897d;font-size:9px}
.sp-worker-name{width:100%;min-width:0;border:1px solid #665333!important;text-align:right;cursor:pointer;color:#f2e6ce!important;position:relative}
.sp-worker-name strong{display:block;font:inherit;font-weight:900}
.sp-worker-name .sp-open-hint{display:block;margin-top:6px;color:#d6b66e;font-size:9px;font-weight:700}
.room-worker-preview{display:flex;flex-wrap:wrap;gap:4px;align-items:center}
.room-worker-name{display:inline-block;width:auto;min-width:0;margin:2px 0 2px 4px;padding:1px 2px;border:0!important;border-radius:0;background:transparent!important;color:#e4c780!important;font:inherit;font-weight:800;text-decoration:underline;text-decoration-color:#80663a;text-underline-offset:3px;cursor:pointer}
#sarpi-worker-profile-detail .wpf-close-wide{display:block;width:100%;height:45px;margin:12px 0 3px;border:1px solid #d9b96e;border-radius:13px;background:linear-gradient(100deg,#9e773b,#e6c77f);color:#17120a;font-weight:900;font-size:12px}
@media(max-width:360px){#sarpi-worker-profile-detail .wpf-hero{gap:10px}#sarpi-worker-profile-detail .wpf-photo{width:88px;height:110px}#sarpi-worker-profile-detail .wpf-name{font-size:16px}}
</style>
<section id="sarpi-worker-profile-detail" aria-label="الملف الشخصي الكامل للعامل" aria-modal="true" role="dialog">
 <div class="wpf-shell">
  <div class="wpf-head"><div><div class="wpf-title">الملف الشخصي للعامل</div><div class="wpf-subtitle">SARPI · ROOMCARE</div></div><button type="button" class="wpf-close" id="wpf-close" aria-label="إغلاق">×</button></div>
  <div id="wpf-content"></div>
  <button type="button" class="wpf-close-wide" id="wpf-close-wide">إغلاق الملف</button>
  <div class="wpf-foot">بيانات الملف كما هي محفوظة في سجلات التطبيق.</div>
 </div>
</section>
<script>
/* SARPI-WORKER-PROFILE-FULLSCREEN-V19 */
(()=>{
 const panel=document.getElementById('sarpi-worker-profile-detail');
 if(!panel||panel.dataset.ready)return;panel.dataset.ready='1';
 const $=id=>document.getElementById(id);
 const safe=v=>String(v==null?'':v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const val=v=>String(v==null?'':v).trim()||'غير مسجل';
 const norm=v=>String(v==null?'':v).trim().replace(/\s+/g,' ').toLocaleLowerCase('ar');
 function getWorkerById(id){return (Array.isArray(db.workers)?db.workers:[]).find(w=>String(w.id)===String(id))||null}
 function getWorkerByRoom(name,roomId,bedIndex){
  const workers=Array.isArray(db.workers)?db.workers:[],n=norm(name);
  return workers.find(w=>String(w.roomId||'')===String(roomId)&&norm(w.name)===n&&(!bedIndex||!w.bedIndex||Number(w.bedIndex)===Number(bedIndex)))
   ||workers.find(w=>String(w.roomId||'')===String(roomId)&&norm(w.name)===n)
   ||workers.find(w=>norm(w.name)===n)||null;
 }
 function field(label,value,wide=false){return '<div class="wpf-field'+(wide?' wpf-wide':'')+'"><small>'+safe(label)+'</small><b>'+safe(val(value))+'</b></div>'}
 function openProfile(worker,roomFallback,nameFallback,bedFallback){
  const room=roomFallback||((worker&&worker.roomId&&Array.isArray(db.rooms))?db.rooms.find(r=>String(r.id)===String(worker.roomId)):null);
  const name=worker?.name||nameFallback||'عامل دون اسم';
  const residence=worker?.residenceName||room?.residenceName||(worker?.residenceId==='res2'||room?.residenceId==='res2'?'الإقامة الثانية':'الإقامة الأولى');
  const roomNumber=worker?.roomNumber||room?.number||'غير مسجل';
  const bed=worker?.bedIndex||bedFallback||'غير مسجل';
  const photo=worker?.photoDataUrl?'<img class="wpf-photo" src="'+safe(worker.photoDataUrl)+'" alt="الصورة الشخصية للعامل">':'<div class="wpf-photo wpf-photo-empty">♙</div>';
  const id=worker?.nationalId||worker?.nin||worker?.national_id;
  const card=worker?.cardNumber||worker?.professionalCardNumber||worker?.professional_card_number;
  const birth=worker?.birthDate||worker?.dateOfBirth||worker?.birth_date;
  const created=worker?.createdAt||worker?.created_at;
  const photoUpdated=worker?.photoUpdatedAt||worker?.photo_updated_at;
  const role=worker?.jobTitle||worker?.function||worker?.profession||worker?.role;
  const html='<div class="wpf-hero">'+photo+'<div><div class="wpf-name">'+safe(name)+'</div><div class="wpf-placement">'+safe(residence)+'<br>الغرفة '+safe(roomNumber)+' · السرير '+safe(bed)+'</div><span class="wpf-badge">'+(worker?'ملف عامل مسجل':'بيانات إقامة من ملف الغرفة')+'</span></div></div>'+
   '<section class="wpf-section"><div class="wpf-section-title">البيانات الشخصية</div><div class="wpf-grid">'+
   field('الاسم',worker?.firstName||worker?.givenNames)+field('اللقب',worker?.surname)+
   field('تاريخ الميلاد',birth)+field('المهنة / الوظيفة',role)+
   field('رقم التعريف الوطني',id,true)+field('رقم البطاقة المهنية',card,true)+
   '</div></section>'+
   '<section class="wpf-section"><div class="wpf-section-title">معلومات التسكين</div><div class="wpf-grid">'+
   field('الإقامة',residence)+field('رقم الغرفة',roomNumber)+field('رقم السرير',bed)+field('نوع الغرفة',room?.kind==='responsible'?'غرفة مسؤول':'غرفة عاملين')+
   '</div></section>'+
   '<section class="wpf-section"><div class="wpf-section-title">سجل الملف</div><div class="wpf-grid">'+
   field('تاريخ تسجيل العامل',created)+field('آخر تحديث للصورة',photoUpdated)+field('حالة الصورة',worker?.photoDataUrl?'صورة شخصية محفوظة':'لا توجد صورة شخصية')+
   '</div></section>';
  $('wpf-content').innerHTML=html;panel.classList.add('open');panel.scrollTop=0;document.body.style.overflow='hidden';
 }
 function close(){panel.classList.remove('open');document.body.style.overflow=''}
 document.addEventListener('click',event=>{
  const nameButton=event.target.closest('[data-sp-worker-name]');
  const profileButton=event.target.closest('[data-sp-profile-id]');
  if(profileButton){event.preventDefault();event.stopPropagation();const worker=getWorkerById(profileButton.getAttribute('data-sp-profile-id'));if(worker)openProfile(worker,null,worker.name,worker.bedIndex);return}
  if(nameButton){event.preventDefault();event.stopPropagation();const name=nameButton.getAttribute('data-sp-worker-name'),roomId=nameButton.getAttribute('data-sp-room-id'),bed=Number(nameButton.getAttribute('data-sp-bed-index'))||null;const room=Array.isArray(db.rooms)?db.rooms.find(r=>String(r.id)===String(roomId)):null;const worker=getWorkerByRoom(name,roomId,bed);openProfile(worker,room,name,bed)}
 });
 $('wpf-close').addEventListener('click',close);$('wpf-close-wide').addEventListener('click',close);
 panel.addEventListener('click',e=>{if(e.target===panel)close()});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&panel.classList.contains('open'))close()});
 window.sarpiOpenWorkerProfileById=id=>{const worker=getWorkerById(id);if(worker)openProfile(worker,null,worker.name,worker.bedIndex)};
})();
</script>
"""
body=s.lower().rfind("</body>")
if body<0:
    raise SystemExit("HTML body closing tag missing")
s=s[:body]+feature+"\n"+s[body:]

checks={
    "no worker-files dashboard icon": 'id="sarpi-worker-profiles-launch"' not in s,
    "worker names open full-screen profile": 'data-sp-worker-name="' + D + '{esc(name)}' in s and 'id="sarpi-worker-profile-detail"' in s,
    "room summary names are clickable": "room-worker-name" in s,
    "national ID and professional card are available": "nationalId" in feature and "cardNumber" in feature,
    "profile view does not modify saved data": "await save()" not in feature,
}
for name,ok in checks.items():
    print(("PASS" if ok else "FAIL")+": "+name)
if not all(checks.values()):
    raise SystemExit("Worker profile V19 validation failed.")
p.write_text(s,encoding="utf-8")
print("PASS: tapping a worker name opens the full-screen worker file.")
