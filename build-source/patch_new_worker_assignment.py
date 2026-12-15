from pathlib import Path
import re

p=Path("app/src/main/assets/index.html")
s=p.read_text(encoding="utf-8")
if "SARPI-NEW-WORKER-ASSIGNMENT-V1" in s:
    raise SystemExit("New worker assignment already applied.")

# Add a dedicated home-screen action without altering existing modules.
anchor='<button class="module-card" id="sarpi-bedfinder-launch"'
i=s.find(anchor)
if i<0: raise SystemExit("Bed finder home icon anchor missing")
end=s.find('</button>',i)
if end<0: raise SystemExit("Bed finder home icon closing tag missing")
end+=len('</button>')
card='''\n<button class="module-card" id="sarpi-new-worker-launch" type="button"><span class="module-emblem">♙</span><span class="module-copy"><small>07 · SMART BED ASSIGNMENT</small><strong>عامل جديد</strong><span>تسجيل عامل وتخصيص سرير فارغ.</span></span><span class="module-arrow">‹</span></button>'''
s=s[:end]+card+s[end:]

feature=r"""
<style id="sarpi-new-worker-style">
#sarpi-new-worker{position:fixed;inset:0;z-index:100020;display:none;align-items:center;justify-content:center;padding:18px;background:rgba(3,5,9,.88);backdrop-filter:blur(12px);direction:rtl;color:#f4ead4}
#sarpi-new-worker.open{display:flex}
#sarpi-new-worker *{box-sizing:border-box}
#sarpi-new-worker .nw-card{position:relative;width:min(100%,410px);padding:23px 19px 19px;border:1px solid #9a7842;border-radius:24px;background:radial-gradient(ellipse at 50% -15%,#594322,#1b1915 48%,#0d1016 100%);box-shadow:0 24px 80px #000b,inset 0 1px #fff2}
#sarpi-new-worker .nw-head{display:flex;align-items:center;justify-content:space-between;margin-bottom:19px}
#sarpi-new-worker .nw-title{font-size:19px;font-weight:900;color:#f3d79b}
#sarpi-new-worker .nw-sub{font-size:10px;color:#aa9b7d;margin-top:4px}
#sarpi-new-worker .nw-close{width:36px;height:36px;border:1px solid #665333;border-radius:11px;background:#171719;color:#edcf8d;font-size:20px}
#sarpi-new-worker .nw-label{display:block;margin:15px 2px 8px;color:#d7c49a;font-size:12px;font-weight:800}
#sarpi-new-worker .nw-residences{display:grid;grid-template-columns:1fr 1fr;gap:9px}
#sarpi-new-worker .nw-res{min-height:58px;border:1px solid #5c4b30;border-radius:13px;background:linear-gradient(145deg,#1c1b19,#111319);color:#c8b78f;font:inherit;font-size:12px;font-weight:800}
#sarpi-new-worker .nw-res.active{border-color:#e0bd75;background:linear-gradient(145deg,#574221,#211a10);color:#ffe7b2;box-shadow:0 5px 18px #0006}
#sarpi-new-worker .nw-name{width:100%;height:49px;border:1px solid #6a5737;border-radius:13px;background:#101216;color:#fff;padding:0 13px;font:inherit;font-size:14px;outline:none}
#sarpi-new-worker .nw-name:focus{border-color:#e0bd75;box-shadow:0 0 0 2px #d8b66c22}
#sarpi-new-worker .nw-name::placeholder{color:#8f8777}
#sarpi-new-worker .nw-submit{width:100%;height:50px;margin-top:20px;border:1px solid #e3c47e;border-radius:14px;background:linear-gradient(100deg,#a77e3d,#f0d394);color:#17120a;font:inherit;font-size:14px;font-weight:900;box-shadow:0 7px 22px #0007}
#sarpi-new-worker .nw-submit:disabled{opacity:.45}
#sarpi-new-worker .nw-message{min-height:18px;margin-top:10px;text-align:center;color:#e8c77f;font-size:11px;line-height:1.7}
#sarpi-new-worker .nw-result{margin-top:12px;padding:13px;border:1px solid #557e5c;border-radius:13px;background:#14271b;text-align:center;color:#b9e8c1;font-size:13px;line-height:1.9}
#sarpi-new-worker .nw-confirm-row{display:grid;grid-template-columns:1fr 1fr;gap:9px;margin-top:13px}
#sarpi-new-worker .nw-confirm,#sarpi-new-worker .nw-cancel{height:46px;border-radius:12px;font:inherit;font-size:12px;font-weight:900}
#sarpi-new-worker .nw-confirm{border:1px solid #e3c47e;background:linear-gradient(100deg,#a77e3d,#f0d394);color:#17120a}
#sarpi-new-worker .nw-cancel{border:1px solid #665333;background:#171719;color:#edcf8d}
</style>
<section id="sarpi-new-worker" aria-label="تخصيص سرير لعامل جديد">
 <div class="nw-card">
  <div class="nw-head"><div><div class="nw-title">♙ عامل جديد</div><div class="nw-sub">تسجيل العامل وتخصيص سريره مباشرة</div></div><button type="button" class="nw-close" id="nw-close">×</button></div>
  <label class="nw-label">اختر الإقامة أولاً</label>
  <div class="nw-residences"><button type="button" class="nw-res active" data-nw-res="res1">Ⅰ<br>الإقامة الأولى</button><button type="button" class="nw-res" data-nw-res="res2">Ⅱ<br>الإقامة الثانية</button></div>
  <label class="nw-label" for="nw-name">اسم العامل</label>
  <input id="nw-name" class="nw-name" type="text" maxlength="90" autocomplete="name" placeholder="اكتب الاسم الكامل للعامل">
  <div id="nw-bed-preview" style="display:none;margin-top:17px;padding:16px;border:1px solid #b99758;border-radius:16px;background:linear-gradient(145deg,#292116,#11151a);text-align:center"></div>
  <button type="button" class="nw-submit" id="nw-assign">عرض السرير المتاح</button>
  <div class="nw-message" id="nw-message">سيبحث داخل الإقامة التي اخترتها فقط، ولن يسكن العامل دون تأكيدك.</div>
 </div>
</section>
<script>
/* SARPI-NEW-WORKER-ASSIGNMENT-V1 */
(()=>{
 const panel=document.getElementById('sarpi-new-worker');if(!panel||panel.dataset.ready)return;panel.dataset.ready='1';
 let residence='res1',busy=false,candidate=null;
 const $=id=>document.getElementById(id);
 const esc=v=>String(v==null?'':v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 function close(){panel.classList.remove('open')}
 function open(){panel.classList.add('open');candidate=null;$('nw-name').value='';$('nw-bed-preview').style.display='none';$('nw-assign').textContent='عرض السرير المتاح';$('nw-message').textContent='سيبحث داخل الإقامة التي اخترتها فقط، ولن يسكن العامل دون تأكيدك.';$('nw-name').focus()}
 document.addEventListener('click',e=>{if(e.target.closest('#sarpi-new-worker-launch'))open()});
 $('nw-close').addEventListener('click',close);
 panel.querySelectorAll('[data-nw-res]').forEach(b=>b.addEventListener('click',()=>{residence=b.dataset.nwRes;candidate=null;$('nw-bed-preview').style.display='none';$('nw-assign').style.display='';$('nw-assign').textContent='عرض السرير المتاح';panel.querySelectorAll('[data-nw-res]').forEach(x=>x.classList.toggle('active',x===b));$('nw-message').textContent='تم اختيار '+(residence==='res1'?'الإقامة الأولى':'الإقامة الثانية')+'.'}));
 $('nw-name').addEventListener('input',()=>{if(candidate){candidate=null;$('nw-bed-preview').style.display='none';$('nw-assign').style.display='';$('nw-assign').textContent='عرض السرير المتاح';$('nw-message').textContent='تغير الاسم. اعرض السرير من جديد.'}});
 $('nw-assign').addEventListener('click',async()=>{
  if(busy)return;
  const name=$('nw-name').value.trim();
  if(!name){$('nw-message').textContent='اكتب اسم العامل أولاً.';$('nw-name').focus();return}
  if(!candidate){
   if(!Array.isArray(db.rooms)){$('nw-message').textContent='تعذر قراءة بيانات الغرف.';return}
   const rooms=db.rooms.filter(r=>r.residenceId===residence&&r.status==='open').sort((a,b)=>Number(a.number)-Number(b.number));
   let target=null,bedIndex=-1;
   for(const room of rooms){const people=Array.isArray(room.people)?room.people:[];for(let i=0;i<2;i++){if(!String(people[i]||'').trim()){target=room;bedIndex=i;break}}if(target)break}
   if(!target){$('nw-message').textContent='لا يوجد سرير فارغ في الإقامة المختارة.';$('nw-bed-preview').style.display='none';return}
   candidate={room:target,bedIndex,name,residence};
   $('nw-bed-preview').style.display='block';
   $('nw-bed-preview').innerHTML='<div style="font-size:38px;line-height:1.2">🛏️</div><div style="margin-top:8px;color:#f1d69a;font-weight:900;font-size:15px">تم العثور على سرير فارغ</div><div style="margin-top:8px;color:#f5ead5;font-size:14px">غرفة <strong>'+esc(target.number)+'</strong> · السرير <strong>'+(bedIndex+1)+'</strong></div><div style="margin-top:5px;color:#c4b18a;font-size:12px">'+(residence==='res1'?'الإقامة الأولى':'الإقامة الثانية')+'</div><div style="margin-top:8px;color:#c4b18a;font-size:12px">العامل: '+esc(name)+'</div>';
   $('nw-bed-preview').insertAdjacentHTML('beforeend','<div class="nw-confirm-row"><button type="button" class="nw-confirm" id="nw-confirm">نعم، أسكنه في هذا السرير</button><button type="button" class="nw-cancel" id="nw-cancel">إلغاء</button></div>');
   $('nw-assign').style.display='none';
   $('nw-confirm').addEventListener('click',commitCandidate);
   $('nw-cancel').addEventListener('click',()=>{candidate=null;$('nw-bed-preview').style.display='none';$('nw-assign').style.display='';$('nw-assign').textContent='عرض السرير المتاح';$('nw-message').textContent='تم الإلغاء. لم يتم تسجيل العامل أو تغيير أي سرير.'});
   $('nw-message').textContent='راجع موقع السرير. لن يتم تسجيل العامل إلا عند ضغط زر التأكيد الصريح.';
   return;
  }
  return;
 });
 async function commitCandidate(){
  if(busy||!candidate)return;
  const name=$('nw-name').value.trim();
  const selected=candidate;
  const target=selected.room,bedIndex=selected.bedIndex;
  if(!name||selected.name!==name||selected.residence!==residence){
   candidate=null;$('nw-bed-preview').style.display='none';$('nw-assign').style.display='';
   $('nw-assign').textContent='عرض السرير المتاح';$('nw-message').textContent='تغير الاسم أو الإقامة. اعرض السرير من جديد.';return;
  }
  if(!Array.isArray(db.rooms)||!db.rooms.includes(target)||target.residenceId!==selected.residence||target.status!=='open'){
   candidate=null;$('nw-bed-preview').style.display='none';$('nw-assign').style.display='';
   $('nw-assign').textContent='عرض السرير المتاح';$('nw-message').textContent='تغيرت بيانات الغرفة. اعرض سريراً آخر.';return;
  }
  const people=Array.isArray(target.people)?target.people:[];
  if(String(people[bedIndex]||'').trim()){
   candidate=null;$('nw-bed-preview').style.display='none';$('nw-assign').style.display='';
   $('nw-assign').textContent='عرض السرير المتاح';$('nw-message').textContent='هذا السرير لم يعد فارغاً. ابحث عن سرير آخر.';return;
  }
  busy=true;
  const original=Array.isArray(target.people)?target.people.slice():null;
  $('nw-confirm').disabled=true;$('nw-cancel').disabled=true;
  $('nw-confirm').textContent='جارٍ تأكيد التسكين…';
  try{
   const next=Array.isArray(target.people)?target.people.slice():[];
   next[bedIndex]=name;
   target.people=next;
   await save();
   candidate=null;
   $('nw-bed-preview').style.display='none';
   $('nw-message').innerHTML='<div class="nw-result">تم تأكيد التسكين بنجاح<br><strong>غرفة '+esc(target.number)+' · السرير '+(bedIndex+1)+'</strong><br>'+esc(name)+'<br><small>'+(selected.residence==='res1'?'الإقامة الأولى':'الإقامة الثانية')+'</small></div>';
   $('nw-assign').style.display='';$('nw-assign').textContent='تم التسكين ✓';
   setTimeout(()=>{close();const launch=document.getElementById('sarpi-bedfinder-launch');if(launch)launch.click()},1250);
  }catch(err){
   if(original)target.people=original;else delete target.people;
   $('nw-message').textContent='تعذر حفظ التسكين. لم يكتمل الحفظ.';
   console.error('SARPI new worker assignment failed',err);
   candidate=null;$('nw-bed-preview').style.display='none';$('nw-assign').style.display='';
   $('nw-assign').textContent='عرض السرير المتاح';
  }finally{busy=false}
 };
})();
</script>
"""
# Insert before the document closing body so db/save are already initialized by the app's scripts.
pos=s.lower().rfind("</body>")
if pos<0: raise SystemExit("HTML body closing tag missing")
s=s[:pos]+feature+s[pos:]
p.write_text(s,encoding="utf-8")
print("PASS: dedicated new-worker screen added; residence-first assignment and first available bed search.")
