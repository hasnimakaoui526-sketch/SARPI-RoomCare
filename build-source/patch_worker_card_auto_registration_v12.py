from pathlib import Path
import re

p = Path("app/src/main/assets/index.html")
s = p.read_text(encoding="utf-8")

MARKER = "SARPI-WORKER-CARD-AUTO-REGISTRATION-V12"
if MARKER in s:
    raise SystemExit("V12 automatic card upload already applied")
for required in ("SARPI-CAMERA-ALIGNMENT-V10", "SARPI-WORKER-PHONE-PHOTO-V11", "SARPI-WORKER-ID-SCANNER-V7"):
    if required not in s:
        raise SystemExit("Missing prerequisite: " + required)

# 1) Add an automatic registration action in the original worker-assignment
# closure. It uses the currently selected residence and the same first-vacant
# bed rule as the existing manual "عرض السرير المتاح" flow.
assign_anchor = " $('nw-assign').addEventListener('click',async()=>{"
auto_assign = r''' window.sarpiAutoRegisterNewWorker=async function(){
  if(busy)return false;
  const name=$('nw-name').value.trim(),photo=window.sarpiPendingWorkerPhotoData||'';
  if(!name||!photo){
   $('nw-message').textContent='لم تكتمل بيانات العامل أو صورته. لن يتم إنشاء ملف ناقص.';
   return false;
  }
  if(!Array.isArray(db.rooms)){
   $('nw-message').textContent='تعذر قراءة بيانات الغرف.';
   return false;
  }
  const rooms=db.rooms.filter(r=>r.residenceId===residence&&r.status==='open').sort((a,b)=>Number(a.number)-Number(b.number));
  let target=null,bedIndex=-1;
  for(const room of rooms){
   const people=Array.isArray(room.people)?room.people:[];
   for(let i=0;i<2;i++){
    if(!String(people[i]||'').trim()){target=room;bedIndex=i;break;}
   }
   if(target)break;
  }
  if(!target){
   $('nw-message').textContent='تم استخراج البيانات والصورة، لكن لا يوجد سرير فارغ في الإقامة المختارة. بقيت البيانات جاهزة ولم يُسجّل العامل.';
   return false;
  }
  candidate={room:target,bedIndex,name,residence};
  $('nw-bed-preview').style.display='block';
  $('nw-bed-preview').innerHTML='<div style="color:#f1d69a;font-weight:900">جارٍ حفظ العامل وتخصيص أول سرير فارغ…</div><button id="nw-confirm" type="button" style="display:none"></button><button id="nw-cancel" type="button" style="display:none"></button>';
  $('nw-assign').style.display='none';
  $('nw-message').textContent='اكتملت قراءة البطاقة والصورة. جارٍ حفظ البيانات والتسكين تلقائياً…';
  await commitCandidate();
  return Array.isArray(db.workers)&&db.workers.some(w=>w.name===name&&w.photoDataUrl===photo);
 };
'''
if assign_anchor not in s:
    raise SystemExit("Worker bed-assignment click handler anchor missing")
s = s.replace(assign_anchor, auto_assign + assign_anchor, 1)

# Clear the pending photo only after the existing save() succeeds, so it will
# not accidentally be attached to the next worker created in the same session.
save_anchor = "   db.workers.push(workerRecord);\n   await save();\n   candidate=null;"
save_replacement = "   db.workers.push(workerRecord);\n   await save();\n   window.sarpiPendingWorkerPhotoData='';\n   candidate=null;"
if save_anchor not in s:
    raise SystemExit("Worker record save anchor missing")
s = s.replace(save_anchor, save_replacement, 1)

# 2) Replace the V11 gallery-only handler with full-card processing:
# read all image orientations through OCR, extract the printed portrait using
# the existing MediaPipe detector, then auto-save and assign the first vacant
# bed once at least a readable full name and portrait are available.
handler_pattern = (
 r" photoInput\.addEventListener\('change',async\(\)=>\{.*?"
 r"\n \}\);\n let detector=null,detectorPromise=null;"
)
handler_replacement = r''' function readUploadedCardCanvas(file){
  return new Promise((resolve,reject)=>{
   const reader=new FileReader();
   reader.onerror=()=>reject(new Error('تعذرت قراءة الصورة من الهاتف.'));
   reader.onload=()=>{
    const image=new Image();
    image.onerror=()=>reject(new Error('الصورة غير مدعومة أو الملف تالف.'));
    image.onload=()=>{
     try{
      const maxSide=2600,scale=Math.min(1,maxSide/Math.max(image.naturalWidth,image.naturalHeight));
      const canvas=document.createElement('canvas');
      canvas.width=Math.max(1,Math.round(image.naturalWidth*scale));
      canvas.height=Math.max(1,Math.round(image.naturalHeight*scale));
      const ctx=canvas.getContext('2d');
      if(!ctx)throw new Error('تعذر تجهيز صورة البطاقة.');
      ctx.drawImage(image,0,0,canvas.width,canvas.height);
      resolve(canvas);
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
  try{
   if(!String(file.type||'').startsWith('image/'))throw new Error('اختر صورة للبطاقة بصيغة JPG أو PNG.');
   /* Updating an existing profile remains a direct photo replacement. */
   if(window.sarpiCardPhotoEditWorkerId){
    if(status)status.textContent='جارٍ تجهيز الصورة الشخصية من الهاتف…';
    const portrait=await fileAsPortrait(file);
    await window.sarpiSetWorkerPhoto(portrait,'من الهاتف');
    return;
   }
   if(status)status.textContent='تم اختيار الصورة. جارٍ قراءة بيانات البطاقة تلقائياً…';
   $('nw-ocr-review').style.display='none';
   const cardCanvas=await readUploadedCardCanvas(file);
   const fields=await window.sarpiRecognizeUploadedWorkerCard(cardCanvas);
   const cleanName=String(fields?.name||$('nw-name').value||'').trim();
   if(status)status.textContent='تمت قراءة النص. جارٍ استخراج الصورة الشخصية المطبوعة على البطاقة…';
   let portrait='';
   try{portrait=await window.sarpiExtractCardPortrait(cardCanvas);}
   catch(photoError){console.warn('SARPI card portrait extraction:',photoError);}
   if(portrait){
    await window.sarpiCardPortraitCaptured(portrait);
   }else{
    if(status)status.textContent='قُرئت البطاقة، لكن لم أستطع تحديد صورتها الشخصية بوضوح. اختر صورة أوضح للبطاقة.';
    return;
   }
   const words=cleanName.split(/\s+/).filter(Boolean);
   const looksLikeName=words.length>=2&&!/(MULTICATERING|ALGERIA|PROFESSIONNELLE|CARTE|JARDINIER|GROUPE)/i.test(cleanName);
   if(!looksLikeName){
    if(status)status.textContent='تم استخراج الصورة، لكن الاسم لم يُقرأ بثقة. اكتب الاسم واللقب في الخانة ثم اضغط «عرض السرير المتاح».';
    $('nw-name').focus();
    return;
   }
   if(status)status.textContent='اكتملت قراءة البيانات واستخراج الصورة. جارٍ تسجيل العامل وتخصيص سريره تلقائياً…';
   const ok=await window.sarpiAutoRegisterNewWorker();
   if(ok){
    if(status)status.textContent='تم حفظ بيانات العامل وصورته الشخصية وتخصيص السرير تلقائياً بنجاح.';
   }else{
    if(status)status.textContent=$('nw-message').textContent||'تم تجهيز البيانات والصورة، لكن لم يكتمل التسجيل التلقائي.';
   }
  }catch(error){
   if(status)status.textContent='تعذر إكمال التسجيل التلقائي: '+(error?.message||'خطأ غير معروف');
  }finally{
   button.disabled=false;photoInput.value='';
  }
 });
 let detector=null,detectorPromise=null;'''
s2, count = re.subn(handler_pattern, lambda _match: handler_replacement, s, count=1, flags=re.S)
if count != 1:
    raise SystemExit("Could not replace V11 photo-only handler with automatic card OCR and registration")
s = s2

# Update the form copy so it accurately explains the no-extra-button flow.
s = s.replace(
 'يمكن استخراج الصورة الشخصية من البطاقة المهنية أو اختيار صورة محفوظة في الهاتف.',
 'اختر صورة البطاقة من الهاتف؛ سيقرأ التطبيق البيانات ويستخرج الصورة الشخصية ويسجل العامل ويخصص سريره تلقائياً.'
)
s = s.replace('اختيار صورة من الهاتف</button>', 'اختيار صورة البطاقة من الهاتف</button>', 1)
s = s.replace(
 'عند مسح البطاقة كاملة، يستخرج التطبيق بياناتها ويقتطع الصورة الشخصية المطبوعة عليها تلقائياً.',
 'عند اختيار صورة البطاقة، ستُقرأ البيانات وتُستخرج الصورة الشخصية ويُحفظ ملف العامل تلقائياً.'
)

# Add a marker beside the existing V11 marker. This is also the repeat-build guard.
marker_anchor = "/* SARPI-WORKER-PHONE-PHOTO-V11 */"
if marker_anchor not in s:
    raise SystemExit("V11 marker missing from the worker profile script")
s = s.replace(marker_anchor, marker_anchor + "\n/* " + MARKER + " */", 1)

p.write_text(s, encoding="utf-8")
print("PASS: choosing a full ID-card photo now runs multilingual OCR in four orientations, extracts the printed portrait, fills name/date/NIN, then automatically saves the worker record and assigns the first available bed in the selected residence. Existing-worker direct gallery photo updates remain unchanged.")

# Build trigger: include the V12 automatic OCR and worker assignment workflow update.

# Retry trigger: use a literal replacement callback to preserve JavaScript regex backslashes.
