from pathlib import Path
import re

p = Path("app/src/main/assets/index.html")
s = p.read_text(encoding="utf-8")

MARKER = "SARPI-WORKER-CARD-PHOTO-V9"
if MARKER in s:
    raise SystemExit("V9 card-photo feature already applied")
if "SARPI-WORKER-ID-SCANNER-V7" not in s:
    raise SystemExit("Expected the V7 full card scanner before installing card-photo extraction")

# Add a portrait preview to the existing card-registration form. The existing
# card scanner is the only camera entry point: rear camera, full card, OCR.
photo_anchor = '<input id="nw-id-number" class="nw-name" type="text" inputmode="numeric" maxlength="24" placeholder="يُستخرج إن أمكن">'
photo_controls = '''<input id="nw-id-number" class="nw-name" type="text" inputmode="numeric" maxlength="24" placeholder="يُستخرج إن أمكن">
  <div id="nw-worker-photo-area" style="margin-top:16px;padding:14px;border:1px solid #6a5737;border-radius:16px;background:#111319;text-align:center">
   <div style="color:#e5ca91;font-size:12px;font-weight:900;margin-bottom:9px">الصورة الشخصية من البطاقة المهنية</div>
   <img id="nw-worker-photo-preview" alt="الصورة الشخصية المقتطعة من البطاقة" style="display:none;width:112px;height:140px;object-fit:cover;border-radius:14px;border:2px solid #d0ad67;margin:0 auto 10px">
   <div id="nw-worker-photo-placeholder" style="width:88px;height:88px;margin:0 auto 10px;border-radius:14px;display:grid;place-items:center;background:#24201a;border:1px solid #9c7a43;color:#e4c47e;font-size:30px">▣</div>
   <div id="nw-card-photo-status" class="nw-message">عند مسح البطاقة كاملة، يستخرج التطبيق بياناتها ويقتطع الصورة الشخصية المطبوعة عليها تلقائياً.</div>
  </div>'''
if photo_anchor not in s:
    raise SystemExit("Worker national-ID input anchor missing")
s = s.replace(photo_anchor, photo_controls, 1)

# Make the existing registration scanner capture the whole landscape card.
crop_pattern = r" function cardGuideCrop\(source=video\)\{.*?\n \}\n function prepareCardFrame"
crop_replacement = r''' function cardGuideCrop(source=video){
  const w=source.videoWidth||source.width,h=source.videoHeight||source.height;
  if(!w||!h)return null;
  const frame=video.parentElement;
  if(frame&&!frame.dataset.sarpiCardFrame){
   frame.dataset.sarpiCardFrame='landscape-card';
   frame.style.aspectRatio='1.586 / 1';
   frame.style.width='100%';
   frame.style.maxWidth='560px';
   frame.style.height='auto';
   frame.style.marginInline='auto';
   video.style.objectFit='contain';
   video.style.transform='none';
  }
  /* Use the complete card image, not the old central strip: portrait and all
     printed fields must be available to the image detector and OCR engine. */
  return {sx:Math.round(w*.012),sy:Math.round(h*.025),
   sw:Math.round(w*.976),sh:Math.round(h*.95)};
 }
 function prepareCardFrame'''
s2, count = re.subn(crop_pattern, crop_replacement, s, count=1, flags=re.S)
if count != 1:
    raise SystemExit("Could not replace the V7 central-strip crop with full-card capture")
s = s2

# Improve the live instruction so the entire front of the professional card
# remains inside the landscape guide.
s = s.replace(
 "وجّه البطاقة داخل الإطار الذهبي فقط. سيُلتقط التصوير تلقائياً عند ثبات الصورة ووضوح الكتابة؛ لا تضغط أي زر ولا تنتظر بعد الالتقاط.",
 "ضع البطاقة المهنية كاملة داخل الإطار الأفقي، مع ظهور الصورة الشخصية وجميع البيانات. سيُلتقط الوجه الأمامي تلقائياً عند وضوحه وثباته."
)

# The camera is stopped immediately after capture. Only then analyze the frozen
# card image and crop the printed portrait; no live/selfie face capture occurs.
stop_anchor = """   video.srcObject=null;
   $('nw-ocr-status').textContent='تم التقاط البطاقة تلقائياً وإغلاق الكاميرا. جارٍ تحليل الصورة…';"""
stop_replacement = """   video.srcObject=null;
   $('nw-ocr-status').textContent='تم تصوير البطاقة وإغلاق الكاميرا. جارٍ استخراج الصورة الشخصية المطبوعة عليها…';
   try{
    const cardPortrait=await window.sarpiExtractCardPortrait(captured);
    if(cardPortrait)await window.sarpiCardPortraitCaptured(cardPortrait);
    else $('nw-card-photo-status').textContent='تعذر تحديد الصورة الشخصية على البطاقة بوضوح. اكتملت صورة البطاقة ويمكن مراجعة البيانات يدوياً.';
   }catch(photoError){
    $('nw-card-photo-status').textContent='لم تُستخرج الصورة الشخصية تلقائياً: '+(photoError?.message||'تعذر تحليل الصورة')+'. ستبقى بيانات OCR متاحة للمراجعة.';
   }
   $('nw-ocr-status').textContent='تم التقاط البطاقة. جارٍ تحليل النص والبيانات…';"""
if stop_anchor not in s:
    raise SystemExit("Frozen-card camera-stop anchor not found")
s = s.replace(stop_anchor, stop_replacement, 1)

# Reset image state whenever a new worker form is opened.
old_open = "function open(){panel.classList.add('open');candidate=null;$('nw-name').value='';$('nw-birth').value='';$('nw-id-number').value='';"
new_open = "function open(){panel.classList.add('open');candidate=null;window.sarpiPendingWorkerPhotoData='';const _img=document.getElementById('nw-worker-photo-preview'),_ph=document.getElementById('nw-worker-photo-placeholder'),_ps=document.getElementById('nw-card-photo-status');if(_img){_img.removeAttribute('src');_img.style.display='none'}if(_ph)_ph.style.display='grid';if(_ps)_ps.textContent='عند مسح البطاقة كاملة، يستخرج التطبيق بياناتها ويقتطع الصورة الشخصية المطبوعة عليها تلقائياً.';$('nw-name').value='';$('nw-birth').value='';$('nw-id-number').value='';"
if old_open not in s:
    raise SystemExit("Worker-registration open handler anchor missing")
s = s.replace(old_open, new_open, 1)

# Persist the extracted card portrait within the existing worker record.
record_old = "bedIndex:bedIndex+1,createdAt:new Date().toISOString()};"
record_new = "bedIndex:bedIndex+1,photoDataUrl:window.sarpiPendingWorkerPhotoData||'',photoUpdatedAt:window.sarpiPendingWorkerPhotoData?new Date().toISOString():'',createdAt:new Date().toISOString()};"
if record_old not in s:
    raise SystemExit("Worker-record creation anchor missing")
s = s.replace(record_old, record_new, 1)

# Add a home entry for profiles, retaining the established worker directory.
if 'id="sarpi-worker-profiles-launch"' not in s:
    home_at = s.find('id="sarpi-new-worker-launch"')
    if home_at < 0:
        raise SystemExit("New worker home card anchor missing")
    home_end = s.find("</button>", home_at)
    if home_end < 0:
        raise SystemExit("New worker home card closing button missing")
    profile_card = '''
<button class="module-card" id="sarpi-worker-profiles-launch" type="button"><span class="module-emblem">▣</span><span class="module-copy"><small>08 · WORKER DIRECTORY</small><strong>ملفات العمال</strong><span>صور البطاقات الشخصية وبيانات العمال والإقامة والغرفة.</span></span><span class="module-arrow">‹</span></button>'''
    s = s[:home_end + len("</button>")] + profile_card + s[home_end + len("</button>"):]

feature = r"""
<style id="sarpi-worker-card-photo-v9">
#sarpi-worker-profiles{position:fixed;inset:0;z-index:100140;display:none;align-items:center;justify-content:center;padding:14px;background:rgba(3,5,9,.94);backdrop-filter:blur(12px);direction:rtl;color:#f4ead4}
#sarpi-worker-profiles.open{display:flex}
#sarpi-worker-profiles *{box-sizing:border-box}
#sarpi-worker-profiles .sp-card{width:min(100%,480px);max-height:92vh;overflow:auto;padding:18px;border:1px solid #a8874d;border-radius:22px;background:linear-gradient(145deg,#292116,#101319 65%);box-shadow:0 24px 80px #000b}
#sarpi-worker-profiles .sp-head{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:12px}
#sarpi-worker-profiles .sp-title{font-size:17px;font-weight:900;color:#f0d295}
#sarpi-worker-profiles .sp-close{width:38px;height:38px;border:1px solid #705a36;border-radius:12px;background:#17191e;color:#f4d798;font-size:22px}
#sarpi-worker-profiles .sp-sub{font-size:11px;color:#b9aa8b;line-height:1.7;margin:-4px 0 14px}
#sarpi-worker-profiles .sp-list{display:grid;gap:10px}
#sarpi-worker-profiles .sp-worker{display:grid;grid-template-columns:62px 1fr auto;align-items:center;gap:11px;padding:11px;border:1px solid #56482f;border-radius:15px;background:#12151b}
#sarpi-worker-profiles .sp-avatar{width:62px;height:72px;object-fit:cover;border-radius:12px;border:1px solid #a8864d;background:#24201a}
#sarpi-worker-profiles .sp-avatar-empty{display:grid;place-items:center;color:#d8b875;font-size:25px}
#sarpi-worker-profiles .sp-name{font-size:13px;font-weight:900;color:#f4e4c0}
#sarpi-worker-profiles .sp-meta{margin-top:4px;font-size:10px;color:#b9ad95;line-height:1.7}
#sarpi-worker-profiles .sp-action{border:1px solid #967545;border-radius:10px;padding:9px 8px;background:#292116;color:#f0d295;font-size:10px;font-weight:800}
#sarpi-worker-profiles .sp-empty{padding:30px 14px;text-align:center;color:#b9ad95;border:1px dashed #715a36;border-radius:16px;font-size:12px;line-height:1.8}
#sarpi-worker-profiles .sp-count{font-size:11px;color:#d5bd8b;margin-bottom:10px}
</style>
<section id="sarpi-worker-profiles" aria-label="ملفات العمال">
 <div class="sp-card">
  <div class="sp-head"><div class="sp-title">ملفات العمال الشخصية</div><button type="button" class="sp-close" id="sp-close">×</button></div>
  <div class="sp-sub">تُعرض الصورة المقتطعة من البطاقة المهنية مع بيانات العامل. عند تحديث الصورة، يلتقط التطبيق البطاقة الخلفية/الأمامية عبر الماسح نفسه دون كاميرا سيلفي.</div>
  <div id="sp-count" class="sp-count"></div>
  <div id="sp-list" class="sp-list"></div>
 </div>
</section>
<script>
/* SARPI-WORKER-CARD-PHOTO-V9 */
(()=>{
 if(window.__sarpiWorkerCardPhotoV9)return;window.__sarpiWorkerCardPhotoV9=true;
 const $=id=>document.getElementById(id);
 let detector=null,detectorPromise=null;
 const wasmUrl='https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@1.4.0/wasm';
 const modelUrl='https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/1/blaze_face_short_range.tflite';
 async function ensurePortraitDetector(){
  if(detector)return detector;
  if(detectorPromise)return detectorPromise;
  detectorPromise=(async()=>{
   const module=await import('https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@1.4.0/+esm');
   const vision=await module.FilesetResolver.forVisionTasks(wasmUrl);
   const options={baseOptions:{modelAssetPath:modelUrl,delegate:'GPU'},runningMode:'IMAGE',minDetectionConfidence:.30,minSuppressionThreshold:.30};
   try{detector=await module.FaceDetector.createFromOptions(vision,options)}
   catch(_){options.baseOptions.delegate='CPU';detector=await module.FaceDetector.createFromOptions(vision,options)}
   return detector;
  })().catch(error=>{detectorPromise=null;throw error});
  return detectorPromise;
 }
 const clamp=(v,min,max)=>Math.max(min,Math.min(max,v));
 window.sarpiExtractCardPortrait=async cardCanvas=>{
  if(!cardCanvas||!cardCanvas.width||!cardCanvas.height)throw new Error('صورة البطاقة غير صالحة.');
  const model=await ensurePortraitDetector();
  const result=model.detect(cardCanvas);
  const detections=Array.isArray(result?.detections)?result.detections:[];
  if(!detections.length)return '';
  const ranked=detections.map(d=>{
   const b=d.boundingBox||{},w=Number(b.width)||0,h=Number(b.height)||0;
   const score=Number(d.categories?.[0]?.score)||0;
   return {b,w,h,score,area:w*h};
  }).filter(x=>x.w>8&&x.h>8).sort((a,b)=>b.area-a.area||b.score-a.score);
  if(!ranked.length)return '';
  const {b,w:fw,h:fh}=ranked[0];
  const imageW=cardCanvas.width,imageH=cardCanvas.height;
  /* Include the printed head-and-shoulders portrait around the detected face. */
  let cropW=fw*2.55,cropH=cropW/.75;
  if(cropH>imageH*.92){cropH=imageH*.92;cropW=cropH*.75}
  if(cropW>imageW*.92){cropW=imageW*.92;cropH=cropW/.75}
  const centerX=(Number(b.originX)||0)+fw/2;
  const centerY=(Number(b.originY)||0)+fh*.72;
  const sx=clamp(centerX-cropW/2,0,imageW-cropW);
  const sy=clamp(centerY-cropH*.48,0,imageH-cropH);
  const out=document.createElement('canvas');out.width=320;out.height=400;
  const ctx=out.getContext('2d');
  if(!ctx)throw new Error('تعذر تجهيز صورة العامل.');
  ctx.drawImage(cardCanvas,sx,sy,cropW,cropH,0,0,320,400);
  let data=out.toDataURL('image/jpeg',.72);
  if(data.length>180000)data=out.toDataURL('image/jpeg',.56);
  if(data.length>200000)data=out.toDataURL('image/jpeg',.45);
  if(data.length>220000)throw new Error('حجم الصورة المقتطعة أكبر من الحد المسموح.');
  return data;
 };
 window.sarpiCardPortraitCaptured=async data=>{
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
   if(status)status.textContent='تم تحديث الصورة الشخصية من البطاقة وحفظها في ملف العامل.';
   renderWorkerProfiles();
   const count=$('sp-count');if(count)count.textContent='تم تحديث صورة '+(worker.name||'العامل')+' بنجاح.';
  }else{
   window.sarpiPendingWorkerPhotoData=data;
   if(status)status.textContent='تم استخراج الصورة الشخصية المطبوعة على البطاقة. ستُحفظ عند تأكيد تسجيل العامل.';
  }
  return true;
 };
 function renderWorkerProfiles(){
  const workers=Array.isArray(db.workers)?db.workers.slice():[];
  workers.sort((a,b)=>String(a.name||'').localeCompare(String(b.name||''),'ar'));
  $('sp-count').textContent='إجمالي ملفات العمال: '+workers.length;
  if(!workers.length){$('sp-list').innerHTML='<div class="sp-empty">لا توجد ملفات عمال مسجلة بعد.<br>استخدم قسم «عامل جديد» لمسح بطاقة أول عامل.</div>';return}
  $('sp-list').innerHTML=workers.map(w=>{
   const photo=w.photoDataUrl?'<img class="sp-avatar" src="'+String(w.photoDataUrl).replace(/"/g,'&quot;')+'" alt="الصورة الشخصية من البطاقة">':'<div class="sp-avatar sp-avatar-empty">▣</div>';
   const meta=[w.residenceName||'',w.roomNumber?'غرفة '+w.roomNumber:'',w.bedIndex?'سرير '+w.bedIndex:'',w.birthDate||''].filter(Boolean).join(' · ');
   const masked=w.nationalId?' · رقم التعريف: ••••'+String(w.nationalId).slice(-4):'';
   return '<article class="sp-worker">'+photo+'<div><div class="sp-name">'+esc(w.name||'عامل دون اسم')+'</div><div class="sp-meta">'+esc(meta)+esc(masked)+'</div><div class="sp-meta">'+(w.photoDataUrl?'الصورة الشخصية مستخرجة من البطاقة':'لا توجد صورة مستخرجة بعد')+'</div></div><button type="button" class="sp-action" data-sp-photo="'+esc(w.id)+'">تحديث من البطاقة</button></article>';
  }).join('');
 }
 function openWorkerProfiles(){renderWorkerProfiles();$('sarpi-worker-profiles').classList.add('open')}
 document.addEventListener('click',event=>{
  if(event.target.closest('#sarpi-worker-profiles-launch'))openWorkerProfiles();
  const photoButton=event.target.closest('[data-sp-photo]');
  if(photoButton){
   window.sarpiCardPhotoEditWorkerId=photoButton.getAttribute('data-sp-photo');
   $('sarpi-worker-profiles').classList.remove('open');
   const launcher=$('sarpi-new-worker-launch');
   if(launcher){
    launcher.click();
    setTimeout(()=>{$('nw-card-photo-status')&&($('nw-card-photo-status').textContent='وجّه الكاميرا الخلفية نحو البطاقة كاملة لتحديث الصورة الشخصية.');$('nw-scan-card')?.click()},750);
   }else{
    window.sarpiCardPhotoEditWorkerId='';
    alert('افتح شاشة تسجيل عامل جديد ثم امسح البطاقة لتحديث الصورة.');
   }
  }
 });
 $('sp-close').addEventListener('click',()=>$('sarpi-worker-profiles').classList.remove('open'));
 window.addEventListener('pagehide',()=>{if(detector){try{detector.close()}catch(_){}}});
})();
</script>
"""

body_pos = s.lower().rfind("</body>")
if body_pos < 0:
    raise SystemExit("HTML body closing tag missing")
s = s[:body_pos] + feature + "\n" + s[body_pos:]

p.write_text(s, encoding="utf-8")
print("PASS: V9 scans the complete professional card with the rear camera, extracts OCR and the printed portrait from the frozen image, and saves it to the worker profile.")

# Rebuild trigger: use workflow release metadata 3.8 after V9 card-photo correction.
