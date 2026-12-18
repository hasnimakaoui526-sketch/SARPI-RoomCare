from pathlib import Path
import re

p = Path("app/src/main/assets/index.html")
s = p.read_text(encoding="utf-8")

MARKER = "SARPI-WORKER-PHONE-PHOTO-V11"
if MARKER in s:
    raise SystemExit("V11 worker phone-photo picker already applied")
if "SARPI-CAMERA-ALIGNMENT-V10" not in s or "SARPI-WORKER-CARD-PHOTO-V9" not in s:
    raise SystemExit("Expected V9 card photo and V10 camera alignment before V11")

# Add a gallery picker beside the existing card-photo extraction status.
status_anchor = '<div id="nw-card-photo-status" class="nw-message">عند مسح البطاقة كاملة، يستخرج التطبيق بياناتها ويقتطع الصورة الشخصية المطبوعة عليها تلقائياً.</div>'
status_replacement = '''<div id="nw-card-photo-status" class="nw-message">يمكن استخراج الصورة الشخصية من البطاقة المهنية أو اختيار صورة محفوظة في الهاتف.</div>
   <input id="nw-worker-photo-file" type="file" accept="image/*" style="display:none">
   <button id="nw-worker-photo-pick" type="button" style="width:100%;margin-top:10px;padding:12px;border:1px solid #b99452;border-radius:12px;background:linear-gradient(135deg,#302616,#17191e);color:#f1d69e;font-size:13px;font-weight:900">اختيار صورة من الهاتف</button>'''
if status_anchor not in s:
    raise SystemExit("Worker photo status anchor missing")
s = s.replace(status_anchor, status_replacement, 1)

# Keep card capture and gallery uploads on one persistence path, including
# direct replacement of an existing worker profile photo.
captured_pattern = r" window\.sarpiCardPortraitCaptured=async data=>\{.*?\n \};\n function renderWorkerProfiles\(\)\{"
captured_replacement = r''' window.sarpiSetWorkerPhoto=async(data,sourceLabel)=>{
  if(!data)return false;
  const img=$('nw-worker-photo-preview'),placeholder=$('nw-worker-photo-placeholder'),status=$('nw-card-photo-status');
  if(img){img.src=data;img.style.display='block'}
  if(placeholder)placeholder.style.display='none';
  const editId=window.sarpiCardPhotoEditWorkerId;
  if(editId){
   const worker=(Array.isArray(db.workers)?db.workers:[]).find(x=>String(x.id)===String(editId));
   if(!worker)throw new Error('لم يتم العثور على ملف العامل المطلوب.');
   worker.photoDataUrl=data;worker.photoUpdatedAt=new Date().toISOString();
   await save();
   window.sarpiCardPhotoEditWorkerId='';
   if(status)status.textContent='تم تحديث الصورة الشخصية '+sourceLabel+' وحفظها في ملف العامل.';
   renderWorkerProfiles();
   const count=$('sp-count');if(count)count.textContent='تم تحديث صورة '+(worker.name||'العامل')+' بنجاح.';
  }else{
   window.sarpiPendingWorkerPhotoData=data;
   if(status)status.textContent='تم تجهيز الصورة الشخصية '+sourceLabel+'. ستُحفظ عند تأكيد تسجيل العامل.';
  }
  return true;
 };
 window.sarpiCardPortraitCaptured=async data=>window.sarpiSetWorkerPhoto(data,'من البطاقة');
 function renderWorkerProfiles(){'''
s2, count = re.subn(captured_pattern, captured_replacement, s, count=1, flags=re.S)
if count != 1:
    raise SystemExit("Could not unify card-photo and phone-photo persistence handlers")
s = s2

# Add a compact second action to each existing worker profile card.
old_action = '<button type="button" class="sp-action" data-sp-photo="'+ "'+esc(w.id)+'" +'">تحديث من البطاقة</button>'
new_action = '<div class="sp-actions"><button type="button" class="sp-action" data-sp-photo="'+ "'+esc(w.id)+'" +'">من البطاقة</button><button type="button" class="sp-action" data-sp-photo-phone="'+ "'+esc(w.id)+'" +'">من الهاتف</button></div>'
if old_action not in s:
    raise SystemExit("Worker profile card-photo action anchor missing")
s = s.replace(old_action, new_action, 1)

# Explain that either source can be used to refresh a worker's profile image.
old_sub = 'تُعرض الصورة المقتطعة من البطاقة المهنية مع بيانات العامل. عند تحديث الصورة، يلتقط التطبيق البطاقة الخلفية/الأمامية عبر الماسح نفسه دون كاميرا سيلفي.'
new_sub = 'تُعرض الصورة الشخصية مع بيانات العامل. يمكنك استخراجها من البطاقة المهنية أو رفع صورة محفوظة في الهاتف، ويمكنك تحديثها بالطريقة نفسها.'
if old_sub not in s:
    raise SystemExit("Worker profile subtitle anchor missing")
s = s.replace(old_sub, new_sub, 1)

# Style the two photo-source buttons without changing the profile card layout.
css_anchor = '#sarpi-worker-profiles .sp-action{border:1px solid #967545;border-radius:10px;padding:9px 8px;background:#292116;color:#f0d295;font-size:10px;font-weight:800}'
css_new = css_anchor + '\n#sarpi-worker-profiles .sp-actions{display:grid;gap:6px;min-width:76px}\n#sarpi-worker-profiles .sp-actions .sp-action{width:100%;white-space:nowrap}'
if css_anchor not in s:
    raise SystemExit("Worker profile action CSS anchor missing")
s = s.replace(css_anchor, css_new, 1)

# Add safe client-side image resizing and bind the hidden file input to the
# same save path used by the automatic crop from the professional card.
jquery_anchor = " const $=id=>document.getElementById(id);\n let detector=null,detectorPromise=null;"
jquery_new = r''' const $=id=>document.getElementById(id);
 const photoInput=$('nw-worker-photo-file');
 $('nw-worker-photo-pick').addEventListener('click',()=>photoInput.click());
 function fileAsPortrait(file){
  return new Promise((resolve,reject)=>{
   if(!file||!String(file.type||'').startsWith('image/')){reject(new Error('اختر ملف صورة صالحاً.'));return}
   const reader=new FileReader();
   reader.onerror=()=>reject(new Error('تعذرت قراءة الصورة من الهاتف.'));
   reader.onload=()=>{
    const image=new Image();
    image.onerror=()=>reject(new Error('صيغة الصورة غير مدعومة أو أن الملف تالف.'));
    image.onload=()=>{
     try{
      const width=320,height=400,sourceAspect=image.width/image.height,targetAspect=width/height;
      let sx=0,sy=0,sw=image.width,sh=image.height;
      if(sourceAspect>targetAspect){sw=image.height*targetAspect;sx=(image.width-sw)/2}
      else{sh=image.width/targetAspect;sy=(image.height-sh)/2}
      const canvas=document.createElement('canvas');canvas.width=width;canvas.height=height;
      const ctx=canvas.getContext('2d');
      if(!ctx)throw new Error('تعذر تجهيز الصورة.');
      ctx.drawImage(image,sx,sy,sw,sh,0,0,width,height);
      let data='';
      for(const quality of [.82,.72,.62,.52,.42]){
       data=canvas.toDataURL('image/jpeg',quality);
       if(data.length<=220000)break;
      }
      if(data.length>220000)throw new Error('تعذر ضغط الصورة إلى الحجم المناسب. اختر صورة أخرى.');
      resolve(data);
     }catch(error){reject(error)}
    };
    image.src=String(reader.result||'');
   };
   reader.readAsDataURL(file);
  });
 }
 photoInput.addEventListener('change',async()=>{
  const file=photoInput.files&&photoInput.files[0];
  if(!file)return;
  const status=$('nw-card-photo-status'),button=$('nw-worker-photo-pick');
  button.disabled=true;
  if(status)status.textContent='جارٍ تجهيز الصورة وتصغير حجمها…';
  try{
   const data=await fileAsPortrait(file);
   await window.sarpiSetWorkerPhoto(data,'من الهاتف');
  }catch(error){
   if(status)status.textContent='تعذر رفع الصورة: '+(error?.message||'خطأ غير معروف');
  }finally{
   button.disabled=false;photoInput.value='';
  }
 });
 let detector=null,detectorPromise=null;'''
if jquery_anchor not in s:
    raise SystemExit("Worker profile script initialization anchor missing")
s = s.replace(jquery_anchor, jquery_new, 1)

# Existing profiles can also be updated from the phone without opening the
# registration flow or starting the card scanner.
phone_handler = r'''  const phonePhotoButton=event.target.closest('[data-sp-photo-phone]');
  if(phonePhotoButton){
   window.sarpiCardPhotoEditWorkerId=phonePhotoButton.getAttribute('data-sp-photo-phone');
   const input=$('nw-worker-photo-file');
   if(input)input.click();
   else window.sarpiCardPhotoEditWorkerId='';
   return;
  }
'''
card_handler_anchor = "  const photoButton=event.target.closest('[data-sp-photo]');\n"
if card_handler_anchor not in s:
    raise SystemExit("Worker profile click delegation anchor missing")
s = s.replace(card_handler_anchor, phone_handler + card_handler_anchor, 1)

# Mark the patch in the existing profile module script for repeat-safe builds.
marker_anchor = "/* SARPI-WORKER-CARD-PHOTO-V9 */"
if marker_anchor not in s:
    raise SystemExit("Worker profile module marker missing")
s = s.replace(marker_anchor, marker_anchor + "\n/* " + MARKER + " */", 1)

p.write_text(s, encoding="utf-8")
print("PASS: worker creation can select a portrait from Android gallery; existing profiles can replace photos from gallery; selected images are cropped to 320x400, JPEG-compressed and stored using the same worker record/photo sync path as card extraction.")

# Rebuild trigger: include the V11 phone gallery picker in the updated release workflow.
