from pathlib import Path

p = Path("app/src/main/assets/index.html")
s = p.read_text(encoding="utf-8")

if "SARPI-WORKER-FACE-PROFILE-V8" in s:
    raise SystemExit("Worker face/profile feature already applied")
if "SARPI-WORKER-ID-SCANNER-V7" not in s:
    raise SystemExit("Expected the existing V7 worker ID scanner before adding face profiles")

# Add a face-photo capture section to the existing new-worker form.
photo_anchor = '<input id="nw-id-number" class="nw-name" type="text" inputmode="numeric" maxlength="24" placeholder="يُستخرج إن أمكن">'
photo_controls = '''<input id="nw-id-number" class="nw-name" type="text" inputmode="numeric" maxlength="24" placeholder="يُستخرج إن أمكن">
  <div id="nw-worker-photo-area" style="margin-top:16px;padding:14px;border:1px solid #6a5737;border-radius:16px;background:#111319;text-align:center">
   <div style="color:#e5ca91;font-size:12px;font-weight:900;margin-bottom:9px">صورة العامل الشخصية</div>
   <img id="nw-worker-photo-preview" alt="صورة العامل" style="display:none;width:112px;height:140px;object-fit:cover;border-radius:16px;border:2px solid #d0ad67;margin:0 auto 10px">
   <div id="nw-worker-photo-placeholder" style="width:88px;height:88px;margin:0 auto 10px;border-radius:50%;display:grid;place-items:center;background:#24201a;border:1px solid #9c7a43;color:#e4c47e;font-size:34px">♙</div>
   <button type="button" class="nw-submit" id="nw-face-capture" style="margin:4px 0 0;height:44px">◉　مسح الوجه والتقاط الصورة تلقائياً</button>
   <div id="nw-face-photo-status" class="nw-message">يُكتشف وجه واحد وتُلتقط الصورة تلقائياً. يجب موافقة العامل قبل التصوير.</div>
  </div>'''
if photo_anchor not in s:
    raise SystemExit("Worker national-ID input anchor missing")
s = s.replace(photo_anchor, photo_controls, 1)

# Add a dedicated worker-profile directory entry to the home screen.
if 'id="sarpi-worker-profiles-launch"' not in s:
    home_at = s.find('id="sarpi-new-worker-launch"')
    if home_at < 0:
        raise SystemExit("New worker home card anchor missing")
    home_end = s.find("</button>", home_at)
    if home_end < 0:
        raise SystemExit("New worker home card closing button missing")
    profile_card = '''
<button class="module-card" id="sarpi-worker-profiles-launch" type="button"><span class="module-emblem">◉</span><span class="module-copy"><small>08 · WORKER DIRECTORY</small><strong>ملفات العمال</strong><span>صور العمال وبياناتهم والإقامة والغرفة.</span></span><span class="module-arrow">‹</span></button>'''
    s = s[:home_end + len("</button>")] + profile_card + s[home_end + len("</button>"):]

# Reset the pending photo when opening a fresh registration form.
old_open = "function open(){panel.classList.add('open');candidate=null;$('nw-name').value='';$('nw-birth').value='';$('nw-id-number').value='';"
new_open = "function open(){panel.classList.add('open');candidate=null;window.sarpiPendingWorkerPhotoData='';$('nw-name').value='';$('nw-birth').value='';$('nw-id-number').value='';const _p=document.getElementById('nw-worker-photo-preview'),_ph=document.getElementById('nw-worker-photo-placeholder');if(_p){_p.removeAttribute('src');_p.style.display='none'}if(_ph)_ph.style.display='grid';const _ps=document.getElementById('nw-face-photo-status');if(_ps)_ps.textContent='يُكتشف وجه واحد وتُلتقط الصورة تلقائياً. يجب موافقة العامل قبل التصوير.';"
if old_open not in s:
    raise SystemExit("Worker-registration open handler anchor missing")
s = s.replace(old_open, new_open, 1)

# Persist the compressed portrait in the existing worker record.
record_old = "bedIndex:bedIndex+1,createdAt:new Date().toISOString()};"
record_new = "bedIndex:bedIndex+1,photoDataUrl:window.sarpiPendingWorkerPhotoData||'',photoUpdatedAt:window.sarpiPendingWorkerPhotoData?new Date().toISOString():'',createdAt:new Date().toISOString()};"
if record_old not in s:
    raise SystemExit("Worker-record creation anchor missing")
s = s.replace(record_old, record_new, 1)

feature = r"""
<style id="sarpi-worker-face-profile-v8">
#sarpi-face-capture,#sarpi-worker-profiles{position:fixed;inset:0;z-index:100120;display:none;align-items:center;justify-content:center;padding:14px;background:rgba(3,5,9,.94);backdrop-filter:blur(12px);direction:rtl;color:#f4ead4}
#sarpi-face-capture{z-index:100140}
#sarpi-face-capture.open,#sarpi-worker-profiles.open{display:flex}
#sarpi-face-capture * ,#sarpi-worker-profiles *{box-sizing:border-box}
#sarpi-face-capture .sf-card,#sarpi-worker-profiles .sp-card{width:min(100%,480px);max-height:92vh;overflow:auto;padding:18px;border:1px solid #a8874d;border-radius:22px;background:linear-gradient(145deg,#292116,#101319 65%);box-shadow:0 24px 80px #000b}
#sarpi-face-capture .sf-head,#sarpi-worker-profiles .sp-head{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:12px}
#sarpi-face-capture .sf-title,#sarpi-worker-profiles .sp-title{font-size:17px;font-weight:900;color:#f0d295}
#sarpi-face-capture .sf-close,#sarpi-worker-profiles .sp-close{width:38px;height:38px;border:1px solid #705a36;border-radius:12px;background:#17191e;color:#f4d798;font-size:22px}
#sarpi-face-capture .sf-view{position:relative;width:min(100%,340px);aspect-ratio:4/5;margin:10px auto;border:2px solid #b89454;border-radius:20px;overflow:hidden;background:#050608}
#sarpi-face-capture video{width:100%;height:100%;object-fit:cover;transform:scaleX(-1)}
#sarpi-face-capture .sf-oval{position:absolute;left:22%;top:14%;width:56%;height:68%;border:2px solid #e7c779;border-radius:50%;box-shadow:0 0 0 999px #0005;pointer-events:none}
#sarpi-face-capture .sf-status{min-height:46px;text-align:center;color:#ddc58f;font-size:12px;line-height:1.8;padding:5px}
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
<section id="sarpi-face-capture" aria-label="مسح وجه العامل">
 <div class="sf-card">
  <div class="sf-head"><div><div class="sf-title">مسح وجه العامل</div><div style="font-size:10px;color:#b9ad95;margin-top:3px">التقاط تلقائي لصورة الملف الشخصي</div></div><button type="button" class="sf-close" id="sf-close">×</button></div>
  <div class="sf-view"><video id="sf-video" autoplay playsinline muted></video><div class="sf-oval"></div></div>
  <div id="sf-status" class="sf-status">جارٍ تجهيز كاشف الوجه المحلي…</div>
  <div style="font-size:10px;color:#95866b;text-align:center;line-height:1.7">ضع الوجه داخل الإطار وانظر إلى الكاميرا. سيتم التصوير تلقائياً عند اكتشاف وجه واحد واضح وثابت.</div>
 </div>
</section>
<section id="sarpi-worker-profiles" aria-label="ملفات العمال">
 <div class="sp-card">
  <div class="sp-head"><div class="sp-title">ملفات العمال الشخصية</div><button type="button" class="sp-close" id="sp-close">×</button></div>
  <div class="sp-sub">صور العمال وبيانات التسجيل ومكان الإقامة. الصور تحفظ مع سجل العامل وتنتقل إلى بقية أجهزة التطبيق عبر المزامنة.</div>
  <div id="sp-count" class="sp-count"></div>
  <div id="sp-list" class="sp-list"></div>
 </div>
</section>
<script>
/* SARPI-WORKER-FACE-PROFILE-V8 */
(()=>{
 if(window.__sarpiWorkerFaceProfileV8)return;window.__sarpiWorkerFaceProfileV8=true;
 const $=id=>document.getElementById(id);
 const facePanel=$('sarpi-face-capture'),profilesPanel=$('sarpi-worker-profiles'),faceVideo=$('sf-video');
 let faceStream=null,faceDetector=null,faceDetectorPromise=null,faceScanActive=false,editingWorkerId=null;
 const modelUrl='https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/1/blaze_face_short_range.tflite';
 const wasmUrl='https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@1.4.0/wasm';
 function stopFaceCamera(hide=true){
  faceScanActive=false;
  if(faceStream){faceStream.getTracks().forEach(t=>t.stop());faceStream=null;}
  if(faceVideo)faceVideo.srcObject=null;
  if(hide)facePanel.classList.remove('open');
 }
 async function ensureFaceDetector(){
  if(faceDetector)return faceDetector;
  if(faceDetectorPromise)return faceDetectorPromise;
  faceDetectorPromise=(async()=>{
   $('sf-status').textContent='جارٍ تحميل مكتبة اكتشاف الوجه والنموذج…';
   const visionModule=await import('https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@1.4.0/+esm');
   const vision=await visionModule.FilesetResolver.forVisionTasks(wasmUrl);
   const options={baseOptions:{modelAssetPath:modelUrl,delegate:'GPU'},runningMode:'VIDEO',minDetectionConfidence:.68,minSuppressionThreshold:.35};
   try{faceDetector=await visionModule.FaceDetector.createFromOptions(vision,options);}
   catch(gpuError){options.baseOptions.delegate='CPU';faceDetector=await visionModule.FaceDetector.createFromOptions(vision,options);}
   return faceDetector;
  })().catch(error=>{faceDetectorPromise=null;throw error;});
  return faceDetectorPromise;
 }
 function clamp(v,min,max){return Math.max(min,Math.min(max,v))}
 function profilePhotoFromFrame(video,box){
  const w=video.videoWidth,h=video.videoHeight;
  const faceW=Number(box.width)||w*.25,faceH=Number(box.height)||h*.25;
  let cropH=Math.max(faceH*3.0,Math.min(h,w*.95));
  let cropW=cropH*.8;
  if(cropW>w){cropW=w;cropH=cropW/0.8}
  if(cropH>h){cropH=h;cropW=Math.min(w,cropH*.8)}
  const centerX=(Number(box.originX)||0)+faceW/2;
  const top=(Number(box.originY)||0)-faceH*.52;
  const sx=clamp(centerX-cropW/2,0,w-cropW);
  const sy=clamp(top,0,h-cropH);
  const canvas=document.createElement('canvas');canvas.width=320;canvas.height=400;
  const ctx=canvas.getContext('2d');
  if(!ctx)throw new Error('تعذر تجهيز صورة الملف الشخصي.');
  ctx.save();ctx.translate(canvas.width,0);ctx.scale(-1,1);
  ctx.drawImage(video,sx,sy,cropW,cropH,0,0,canvas.width,canvas.height);
  ctx.restore();
  let data=canvas.toDataURL('image/jpeg',.68);
  if(data.length>150000)data=canvas.toDataURL('image/jpeg',.52);
  if(data.length>200000)throw new Error('حجم الصورة أكبر من المسموح. اقترب من الوجه ثم أعد التصوير.');
  return data;
 }
 function showPendingPhoto(data){
  window.sarpiPendingWorkerPhotoData=data;
  const img=$('nw-worker-photo-preview'),placeholder=$('nw-worker-photo-placeholder'),status=$('nw-face-photo-status');
  if(img){img.src=data;img.style.display='block'}
  if(placeholder)placeholder.style.display='none';
  if(status)status.textContent='تم التقاط صورة العامل بنجاح. ستُحفظ داخل ملفه عند تأكيد التسجيل.';
 }
 async function launchFaceCapture(workerId=null){
  stopFaceCamera(false);editingWorkerId=workerId||null;facePanel.classList.add('open');faceScanActive=true;
  $('sf-status').textContent='جارٍ تجهيز كاشف الوجه قبل تشغيل الكاميرا…';
  try{
   const detector=await ensureFaceDetector();
   if(!faceScanActive)return;
   if(!navigator.mediaDevices?.getUserMedia)throw new Error('الكاميرا غير مدعومة في WebView.');
   faceStream=await navigator.mediaDevices.getUserMedia({audio:false,video:{facingMode:{ideal:'user'},width:{ideal:1280},height:{ideal:720}}});
   if(!faceScanActive)return;
   faceVideo.srcObject=faceStream;await faceVideo.play();
   const track=faceStream.getVideoTracks()[0];
   try{
    const caps=track.getCapabilities?track.getCapabilities():{},advanced={};
    if(Array.isArray(caps.focusMode)&&caps.focusMode.includes('continuous'))advanced.focusMode='continuous';
    if(Array.isArray(caps.exposureMode)&&caps.exposureMode.includes('continuous'))advanced.exposureMode='continuous';
    if(Object.keys(advanced).length)await track.applyConstraints({advanced:[advanced]});
   }catch(_){}
   $('sf-status').textContent='ضع وجه العامل داخل البيضاوي، مع إضاءة أمامية جيدة. سيحدث التصوير تلقائياً.';
   await new Promise(resolve=>setTimeout(resolve,500));
   let stable=0,previous=null,lastStatus=0,captured=false;
   const detectionStart=Date.now();
   while(faceScanActive&&faceStream&&Date.now()-detectionStart<25000){
    if(faceVideo.readyState<2||!faceVideo.videoWidth){await new Promise(r=>setTimeout(r,100));continue;}
    const result=detector.detectForVideo(faceVideo,performance.now());
    const detections=result&&Array.isArray(result.detections)?result.detections:[];
    if(detections.length===1){
     const d=detections[0],box=d.boundingBox||{},score=Number(d.categories&&d.categories[0]&&d.categories[0].score)||0;
     const x=(Number(box.originX)||0)+(Number(box.width)||0)/2;
     const y=(Number(box.originY)||0)+(Number(box.height)||0)/2;
     const width=Number(box.width)||0,height=Number(box.height)||0;
     const centered=x>faceVideo.videoWidth*.30&&x<faceVideo.videoWidth*.70&&y>faceVideo.videoHeight*.25&&y<faceVideo.videoHeight*.72;
     const large=width>faceVideo.videoWidth*.14&&height>faceVideo.videoHeight*.16;
     const good=score>=.68&&centered&&large;
     const stableNow=previous&&Math.abs(previous.x-x)<faceVideo.videoWidth*.035&&Math.abs(previous.y-y)<faceVideo.videoHeight*.035;
     if(good&&stableNow)stable++;else if(good)stable=1;else stable=0;
     previous={x,y};
     if(stable>=5){
      const photo=profilePhotoFromFrame(faceVideo,box);
      if(faceStream){faceStream.getTracks().forEach(t=>t.stop());faceStream=null;}
      faceVideo.srcObject=null;faceScanActive=false;
      if(editingWorkerId){
       const worker=(Array.isArray(db.workers)?db.workers:[]).find(x=>String(x.id)===String(editingWorkerId));
       if(!worker)throw new Error('لم يتم العثور على ملف العامل لتحديث صورته.');
       worker.photoDataUrl=photo;worker.photoUpdatedAt=new Date().toISOString();
       await save();stopFaceCamera();renderWorkerProfiles();
       $('sp-count').textContent='تم تحديث صورة '+(worker.name||'العامل')+' وحفظها بنجاح.';
      }else{showPendingPhoto(photo);stopFaceCamera();}
      captured=true;break;
     }
     if(Date.now()-lastStatus>850){$('sf-status').textContent='تم اكتشاف وجه واحد. '+(good?'اثبت لثانية قصيرة لالتقاط الصورة تلقائياً…':'ضع الوجه في وسط الإطار واقترب قليلاً…');lastStatus=Date.now()}
    }else{
     stable=0;previous=null;
     if(Date.now()-lastStatus>850){$('sf-status').textContent=detections.length>1?'يجب أن يظهر شخص واحد فقط في الإطار.':'لم يظهر وجه واضح بعد. انظر مباشرة إلى الكاميرا وحسّن الإضاءة.';lastStatus=Date.now()}
    }
    await new Promise(r=>setTimeout(r,160));
   }
   if(faceScanActive&&!captured){
    stopFaceCamera();$('nw-face-photo-status').textContent='انتهت مهلة اكتشاف الوجه. يمكنك إعادة المحاولة.';
    $('sf-status').textContent='لم يثبت وجه واحد واضح داخل الإطار خلال المهلة. اضغط مسح الوجه للمحاولة مجدداً.';
   }
  }catch(error){stopFaceCamera();$('sf-status').textContent='تعذر تشغيل مسح الوجه: '+(error.message||'خطأ غير معروف')+'. تحقق من اتصال الإنترنت وصلاحية الكاميرا.';}
 }
 function renderWorkerProfiles(){
  const workers=Array.isArray(db.workers)?db.workers.slice():[];
  workers.sort((a,b)=>String(a.name||'').localeCompare(String(b.name||''),'ar'));
  $('sp-count').textContent='إجمالي ملفات العمال: '+workers.length;
  if(!workers.length){$('sp-list').innerHTML='<div class="sp-empty">لا توجد ملفات عمال مسجلة بعد.<br>استخدم قسم «عامل جديد» لتسجيل أول عامل وإضافة صورته.</div>';return}
  $('sp-list').innerHTML=workers.map(w=>{
   const photo=w.photoDataUrl?'<img class="sp-avatar" src="'+String(w.photoDataUrl).replace(/"/g,'&quot;')+'" alt="صورة العامل">':'<div class="sp-avatar sp-avatar-empty">♙</div>';
   const meta=[w.residenceName||'',w.roomNumber?'غرفة '+w.roomNumber:'',w.bedIndex?'سرير '+w.bedIndex:'',w.birthDate||''].filter(Boolean).join(' · ');
   const masked=w.nationalId?' · رقم التعريف: ••••'+String(w.nationalId).slice(-4):'';
   return '<article class="sp-worker">'+photo+'<div><div class="sp-name">'+esc(w.name||'عامل دون اسم')+'</div><div class="sp-meta">'+esc(meta)+esc(masked)+'</div><div class="sp-meta">'+(w.photoDataUrl?'صورة شخصية محفوظة':'لم تُضف صورة شخصية')+'</div></div><button type="button" class="sp-action" data-sp-photo="'+esc(w.id)+'">'+(w.photoDataUrl?'تحديث الصورة':'مسح الوجه')+'</button></article>';
  }).join('');
 }
 function openWorkerProfiles(){renderWorkerProfiles();profilesPanel.classList.add('open')}
 document.addEventListener('click',event=>{
  if(event.target.closest('#nw-face-capture'))launchFaceCapture(null);
  if(event.target.closest('#sarpi-worker-profiles-launch'))openWorkerProfiles();
  const photoButton=event.target.closest('[data-sp-photo]');
  if(photoButton)launchFaceCapture(photoButton.getAttribute('data-sp-photo'));
 });
 $('sf-close').addEventListener('click',()=>stopFaceCamera());
 $('sp-close').addEventListener('click',()=>profilesPanel.classList.remove('open'));
 window.addEventListener('pagehide',()=>{stopFaceCamera();if(faceDetector){try{faceDetector.close()}catch(_){}}});
})();
</script>
"""

body_pos = s.lower().rfind("</body>")
if body_pos < 0:
    raise SystemExit("HTML body closing tag missing")
s = s[:body_pos] + feature + "\n" + s[body_pos:]

p.write_text(s, encoding="utf-8")
print("PASS: V8 face detection and automatic portrait capture, worker profile directory, photo persistence and cloud sync fields.")
