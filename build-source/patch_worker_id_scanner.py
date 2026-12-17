from pathlib import Path

p = Path("app/src/main/assets/index.html")
s = p.read_text(encoding="utf-8")
if "SARPI-WORKER-ID-SCANNER-V3" in s:
    raise SystemExit("Worker ID scanner is already applied.")

old = '<label class="nw-label" for="nw-name">اسم العامل</label>\n  <input id="nw-name" class="nw-name" type="text" maxlength="90" autocomplete="name" placeholder="اكتب الاسم الكامل للعامل">'
new = """<label class="nw-label">مسح بطاقة التعريف الوطنية</label>
  <button type="button" class="nw-submit" id="nw-scan-card" style="margin-top:0">▣　فتح الكاميرا ومسح البطاقة تلقائياً</button>
  <div id="nw-camera-panel" style="display:none;position:fixed;inset:0;z-index:100000;background:#07090d;padding:16px;align-items:center;justify-content:center;flex-direction:column;gap:12px">
   <div style="width:100%;max-width:520px;color:#e7ca8b;font-weight:800;text-align:center">وجّه البطاقة داخل الإطار</div>
   <div style="position:relative;width:100%;max-width:520px;aspect-ratio:4/5;background:#000;border:2px solid #b99452;border-radius:18px;overflow:hidden">
    <video id="nw-camera-video" autoplay playsinline muted style="width:100%;height:100%;object-fit:cover"></video>
    <div style="position:absolute;left:5%;top:25%;width:90%;height:50%;border:2px solid #e6c77e;border-radius:12px;box-shadow:0 0 0 999px #0003;pointer-events:none"></div>
   </div>
   <div id="nw-ocr-status" class="nw-message" aria-live="polite" style="max-width:520px;text-align:center">سيبدأ التعرف تلقائياً عند ظهور البطاقة.</div>
   <button type="button" class="nw-submit" id="nw-camera-retry" style="max-width:520px;background:#9a793d;color:#fff4d7">إعادة المحاولة</button>
   <button type="button" class="nw-submit" id="nw-camera-close" style="max-width:520px;background:#24262b;color:#f3e6c7">إغلاق الكاميرا</button>
  </div>
  <label class="nw-label" for="nw-name">الاسم واللقب (قابل للتصحيح)</label>
  <input id="nw-name" class="nw-name" type="text" maxlength="90" autocomplete="name" placeholder="سيُملأ تلقائياً بعد المسح">
  <label class="nw-label" for="nw-birth">تاريخ الميلاد</label>
  <input id="nw-birth" class="nw-name" type="text" maxlength="20" placeholder="يُستخرج إن أمكن">
  <label class="nw-label" for="nw-id-number">رقم التعريف الوطني</label>
  <input id="nw-id-number" class="nw-name" type="text" inputmode="numeric" maxlength="24" placeholder="يُستخرج إن أمكن">
  <div id="nw-ocr-review" style="display:none;margin-top:10px;padding:11px;border:1px solid #665333;border-radius:12px;background:#101216;color:#c9b98f;font-size:11px;line-height:1.8;white-space:pre-wrap;max-height:110px;overflow:auto"></div>"""
if old not in s:
    raise SystemExit("Worker name field anchor not found; no changes made.")
s = s.replace(old, new, 1)

lib_anchor = "<script>\n/* SARPI-NEW-WORKER-ASSIGNMENT-V1 */"
if lib_anchor not in s:
    raise SystemExit("New worker assignment script anchor missing.")
s = s.replace(lib_anchor, '<script src="https://cdn.jsdelivr.net/npm/tesseract.js@5/dist/tesseract.min.js"></script>\n<script>\n/* SARPI-NEW-WORKER-ASSIGNMENT-V1 */\n/* SARPI-WORKER-ID-SCANNER-V1 */\n/* SARPI-WORKER-ID-SCANNER-V3 */', 1)

js_anchor = " $('nw-name').addEventListener('input',()=>{if(candidate)"
scanner_js = r"""
 const scanButton=$('nw-scan-card'),cameraPanel=$('nw-camera-panel'),video=$('nw-camera-video');
 let cameraStream=null,ocrWorker=null,scanLoopActive=false;
 const waitForScan=ms=>new Promise(resolve=>setTimeout(resolve,ms));
 const normalizeDigits=v=>String(v||'').replace(/[٠-٩]/g,d=>String('٠١٢٣٤٥٦٧٨٩'.indexOf(d))).replace(/[۰-۹]/g,d=>String('۰۱۲۳۴۵۶۷۸۹'.indexOf(d)));
 function valueNear(lines,pattern){
  for(let i=0;i<lines.length;i++){
   if(pattern.test(lines[i])){
    const inline=lines[i].replace(pattern,'').replace(/[：:؛;]/g,' ').trim();
    if(inline.length>1&&!/^(?:nom|pr[eé]nom|الاسم|اللقب)$/i.test(inline))return inline;
    if(lines[i+1]&&lines[i+1].trim().length>1)return lines[i+1].trim();
   }
  }
  return '';
 }
 function stopCardCamera(hidePanel=true){
  scanLoopActive=false;
  if(cameraStream){cameraStream.getTracks().forEach(t=>t.stop());cameraStream=null;}
  video.srcObject=null;
  if(hidePanel)cameraPanel.style.display='none';
 }
 function fillCardFields(raw){
  const lines=raw.split(/\r?\n/).map(x=>x.trim()).filter(Boolean);
  const surname=valueNear(lines,/(?:^|\s)nom\s*[:：-]?|اللقب/i);
  const given=valueNear(lines,/(?:^|\s)pr[eé]nom\s*[:：-]?|الاسم/i);
  let full=[given,surname].filter(Boolean).join(' ').trim();
  if(full.length<3){
   const likely=lines.filter(x=>/[A-Za-z\u0600-\u06FF]{2,}/.test(x)&&!/(?:r[eé]publique|alg[eé]rienne|carte|identit[eé]|naissance|national|nom|pr[eé]nom|الجمهورية|الجزائرية|بطاقة|التعريف|تاريخ|الميلاد)/i.test(x));
   if(likely.length)full=likely.slice(0,2).join(' ').replace(/\s+/g,' ').trim();
  }
  if(full)$('nw-name').value=full;
  const normalized=normalizeDigits(raw);
  const dateLines=lines.filter(x=>/(?:date.{0,8}naissance|تاريخ.{0,8}الميلاد)/i.test(x));
  const dateSource=normalizeDigits(dateLines.join(' '));
  const datePattern=/\b(?:0?[1-9]|[12]\d|3[01])[\/.-](?:0?[1-9]|1[0-2])[\/.-](?:19|20)\d{2}\b|\b(?:19|20)\d{2}[\/.-](?:0?[1-9]|1[0-2])[\/.-](?:0?[1-9]|[12]\d|3[01])\b/;
  const dateMatch=(dateSource.match(datePattern)||normalized.match(datePattern));
  if(dateMatch)$('nw-birth').value=dateMatch[0];
  const numberCandidates=normalized.match(/\b\d{12,18}\b/g)||[];
  if(numberCandidates.length)$('nw-id-number').value=numberCandidates.sort((a,b)=>b.length-a.length)[0];
  $('nw-ocr-review').textContent='النص الذي قرأه الماسح للمراجعة:\n'+raw;
  $('nw-ocr-review').style.display='block';
  $('nw-ocr-status').textContent='تمت قراءة نص البطاقة. راجع البيانات وصحّحها قبل تأكيد الحفظ.';
  if(!full)$('nw-ocr-status').textContent+=' لم يتعرف النظام بثقة على الاسم؛ أدخله يدوياً.';
 }
 async function ensureCardOcrWorker(){
  if(ocrWorker)return ocrWorker;
  $('nw-ocr-status').textContent='جارٍ تحميل محرك قراءة البطاقة واللغتين العربية والفرنسية…';
  ocrWorker=await Tesseract.createWorker(['ara','fra'],1,{logger:m=>{
   const status=String(m.status||'');
   if(status==='loading tesseract core')$('nw-ocr-status').textContent='جارٍ تحميل محرك القراءة…';
   else if(status==='loading language traineddata')$('nw-ocr-status').textContent='جارٍ تحميل ملفات اللغة العربية والفرنسية…';
   else if(status==='initializing tesseract')$('nw-ocr-status').textContent='جارٍ تجهيز محرك القراءة…';
   else if(status==='recognizing text'&&typeof m.progress==='number')$('nw-ocr-status').textContent='جارٍ تحليل صورة البطاقة: '+Math.round(m.progress*100)+'٪';
  }});
  if(typeof ocrWorker.setParameters==='function'){
   await ocrWorker.setParameters({preserve_interword_spaces:'1'});
  }
  return ocrWorker;
 }
 function prepareCardFrame(canvas,ctx){
  const w=video.videoWidth,h=video.videoHeight;
  if(!w||!h)return false;
  const sx=Math.round(w*.035),sy=Math.round(h*.04);
  const sw=Math.max(1,Math.round(w*.93)),sh=Math.max(1,Math.round(h*.92));
  const targetW=Math.min(1600,Math.max(1100,sw));
  const scale=targetW/sw;
  canvas.width=targetW;canvas.height=Math.round(sh*scale);
  ctx.save();
  try{
   ctx.filter='grayscale(1) contrast(1.28) brightness(1.08)';
   ctx.drawImage(video,sx,sy,sw,sh,0,0,canvas.width,canvas.height);
  }finally{ctx.restore();}
  return true;
 }
 function cardTextConfidence(raw){
  const text=String(raw||'').trim();
  const letters=(text.match(/[A-Za-z\u0600-\u06FF]/g)||[]).length;
  const digits=normalizeDigits(text).replace(/\D/g,'');
  const fieldSignal=/(?:nom|pr[eé]nom|date|naissance|الجمهورية|بطاقة|التعريف|اللقب|الميلاد)/i.test(text);
  const dateSignal=/\b(?:0?[1-9]|[12]\d|3[01])[\/.-](?:0?[1-9]|1[0-2])[\/.-](?:19|20)\d{2}\b|\b(?:19|20)\d{2}[\/.-](?:0?[1-9]|1[0-2])[\/.-](?:0?[1-9]|[12]\d|3[01])\b/.test(normalizeDigits(text));
  return {letters,digits:digits.length,good:text.length>=18&&letters>=7&&(fieldSignal||dateSignal||digits.length>=5)};
 }
 async function startAutomaticCardScan(){
  stopCardCamera(false);
  $('nw-ocr-review').style.display='none';
  cameraPanel.style.display='flex';
  $('nw-ocr-status').textContent='جارٍ فتح الكاميرا الخلفية…';
  scanButton.disabled=true;
  const retry=$('nw-camera-retry');
  if(retry)retry.disabled=true;
  scanLoopActive=true;
  let bestRaw='',attempt=0;
  try{
   if(!navigator.mediaDevices?.getUserMedia)throw new Error('الكاميرا المباشرة غير مدعومة في WebView الحالي.');
   if(!window.Tesseract)throw new Error('تعذر تحميل محرك OCR. تحقق من اتصال الإنترنت ثم أعد المحاولة.');
   cameraStream=await navigator.mediaDevices.getUserMedia({audio:false,video:{facingMode:{ideal:'environment'},width:{ideal:1280},height:{ideal:720}}});
   if(!scanLoopActive)return;
   video.srcObject=cameraStream;
   await video.play();
   const worker=await ensureCardOcrWorker();
   if(!scanLoopActive||!cameraStream)return;
   const canvas=document.createElement('canvas');
   const ctx=canvas.getContext('2d',{willReadFrequently:true});
   if(!ctx)throw new Error('تعذر تجهيز صورة الكاميرا للتحليل.');
   $('nw-ocr-status').textContent='ضع البطاقة كاملة داخل الإطار وثبّت الهاتف. سيقرأ التطبيق الصورة تلقائياً.';
   const started=Date.now();
   while(scanLoopActive&&cameraStream&&attempt<12&&Date.now()-started<120000){
    if(video.readyState<2||!video.videoWidth){await waitForScan(250);continue;}
    prepareCardFrame(canvas,ctx);
    attempt++;
    const result=await worker.recognize(canvas);
    if(!scanLoopActive)break;
    const raw=String(result?.data?.text||'').trim();
    if(raw.length>bestRaw.length)bestRaw=raw;
    const confidence=cardTextConfidence(raw);
    if(confidence.good){
     fillCardFields(raw);
     stopCardCamera(false);
     break;
    }
    const sample=raw.replace(/\s+/g,' ').slice(0,75);
    $('nw-ocr-status').textContent=raw.length
      ?'المحاولة '+attempt+'/12 · تمت قراءة نص أولي، جارٍ تحسين النتيجة… '+sample
      :'المحاولة '+attempt+'/12 · لم تظهر كتابة واضحة. قرّب البطاقة وثبّت الهاتف.';
    await waitForScan(1100);
   }
   if(scanLoopActive){
    if(bestRaw.length>=12){
     fillCardFields(bestRaw);
     $('nw-ocr-status').textContent='انتهى المسح بعد عدة محاولات. عُرض النص المقروء للمراجعة؛ أكمل الحقول الناقصة يدوياً.';
    }else{
     $('nw-ocr-status').textContent='لم تُقرأ البطاقة بوضوح. نظّف العدسة، زِد الإضاءة، واجعل البطاقة كاملة داخل الإطار ثم اضغط «إعادة المحاولة».';
    }
    stopCardCamera(false);
   }
  }catch(err){
   $('nw-ocr-status').textContent='تعذر إكمال المسح: '+(err?.message||'خطأ غير معروف')+' · اضغط إعادة المحاولة.';
   stopCardCamera(false);
  }finally{
   scanButton.disabled=false;
   if(retry)retry.disabled=false;
  }
 }
 scanButton.addEventListener('click',startAutomaticCardScan);
 $('nw-camera-close').addEventListener('click',()=>stopCardCamera(true));
 $('nw-camera-retry').addEventListener('click',startAutomaticCardScan);
"""
if js_anchor not in s:
    raise SystemExit("New worker name input handler anchor missing.")
s = s.replace(js_anchor, scanner_js + "\n" + js_anchor, 1)

old_open = "function open(){panel.classList.add('open');candidate=null;$('nw-name').value='';$('nw-bed-preview').style.display='none';"
new_open = "function open(){panel.classList.add('open');candidate=null;$('nw-name').value='';$('nw-birth').value='';$('nw-id-number').value='';$('nw-ocr-review').style.display='none';$('nw-ocr-status').textContent='وجّه الكاميرا نحو البطاقة واجعل النص واضحاً.';$('nw-bed-preview').style.display='none';"
if old_open not in s:
    raise SystemExit("New worker open handler anchor missing.")
s = s.replace(old_open, new_open, 1)

# Persist the extracted identity fields with the confirmed worker assignment.
old_commit = "target.people=next;\n   await save();"
new_commit = """target.people=next;
   if(!Array.isArray(db.workers))db.workers=[];
   const workerRecord={id:'worker-'+Date.now(),name,birthDate:$('nw-birth').value.trim(),nationalId:$('nw-id-number').value.trim(),residenceId:selected.residence,residenceName:selected.residence==='res1'?'الإقامة الأولى':'الإقامة الثانية',roomId:target.id,roomNumber:String(target.number),bedIndex:bedIndex+1,createdAt:new Date().toISOString()};
   db.workers.push(workerRecord);
   await save();"""
if old_commit not in s:
    raise SystemExit("Worker commit save anchor missing.")
s = s.replace(old_commit, new_commit, 1)

old_catch = "if(original)target.people=original;else delete target.people;"
new_catch = "if(original)target.people=original;else delete target.people; if(previousWorkers)db.workers=previousWorkers;else delete db.workers;"
if old_catch not in s:
    raise SystemExit("Worker rollback anchor missing.")
# Preserve a copy before attempting the save.
before_busy = "  busy=true;\n  const original=Array.isArray(target.people)?target.people.slice():null;"
after_busy = "  busy=true;\n  const original=Array.isArray(target.people)?target.people.slice():null;\n  const previousWorkers=Array.isArray(db.workers)?db.workers.slice():null;"
if before_busy not in s:
    raise SystemExit("Worker transaction anchor missing.")
s = s.replace(before_busy, after_busy, 1)
s = s.replace(old_catch, new_catch, 1)

p.write_text(s, encoding="utf-8")
print("PASS: camera OCR, editable extracted fields, and confirmed persistent worker identity records installed.")
