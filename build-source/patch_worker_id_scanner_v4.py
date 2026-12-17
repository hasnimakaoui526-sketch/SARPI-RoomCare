from pathlib import Path
p=Path("app/src/main/assets/index.html")
s=p.read_text(encoding="utf-8")
if "SARPI-WORKER-ID-SCANNER-V4" in s: raise SystemExit("V4 already applied")
if "SARPI-WORKER-ID-SCANNER-V3" not in s: raise SystemExit("V3 marker missing")
start=s.find(" const scanButton=$('nw-scan-card')")
end=s.find(" $('nw-name').addEventListener('input'",start)
if start<0 or end<0: raise SystemExit("Scanner block anchors missing")
js=r"""
 /* SARPI-WORKER-ID-SCANNER-V4 */
 const scanButton=$('nw-scan-card'),cameraPanel=$('nw-camera-panel'),video=$('nw-camera-video');
 let cameraStream=null,ocrWorker=null,scanLoopActive=false;
 const waitForScan=ms=>new Promise(resolve=>setTimeout(resolve,ms));
 const normalizeDigits=v=>String(v||'').replace(/[٠-٩]/g,d=>String('٠١٢٣٤٥٦٧٨٩'.indexOf(d))).replace(/[۰-۹]/g,d=>String('۰۱۲۳۴۵۶۷۸۹'.indexOf(d)));
 const cleanLine=v=>String(v||'').replace(/[|¦]/g,' ').replace(/[ـ_]/g,' ').replace(/\s+/g,' ').trim();
 function stopCardCamera(hidePanel=true){scanLoopActive=false;if(cameraStream){cameraStream.getTracks().forEach(t=>t.stop());cameraStream=null;}video.srcObject=null;if(hidePanel)cameraPanel.style.display='none';}
 function findLabeledValue(lines,labels){
  for(let i=0;i<lines.length;i++){const line=lines[i];const label=labels.find(x=>x.test(line));if(!label)continue;let rest=cleanLine(line.replace(label,' ').replace(/^[\s:：؛\-]+/,''));if(rest.length>=2&&!labels.some(x=>x.test(rest)))return rest;for(let j=i+1;j<Math.min(lines.length,i+3);j++){const candidate=cleanLine(lines[j]);if(candidate.length>=2&&!labels.some(x=>x.test(candidate)))return candidate;}}
  return '';
 }
 function parseCardText(raw){
  const lines=String(raw||'').split(/\r?\n/).map(cleanLine).filter(Boolean);
  const surname=findLabeledValue(lines,[/(?:^|\b)nom(?:\b|$)/i,/اللقب/i]);
  const given=findLabeledValue(lines,[/(?:^|\b)pr[ée]nom(?:\b|$)/i,/الاسم/i]);
  const exclude=/(?:r[ée]publique|alg[ée]rienne|carte|identit[ée]|naissance|national|nom|pr[ée]nom|date|lieu|الجمهورية|الجزائرية|بطاقة|التعريف|اللقب|الاسم|تاريخ|الميلاد|مكان)/i;
  const usable=lines.filter(x=>/[A-Za-z\u0600-\u06FF]{2,}/.test(x)&&!exclude.test(x)&&x.length<55);
  let name=[given,surname].filter(Boolean).join(' ').trim();if(name.length<3&&usable.length)name=usable.slice(0,2).join(' ').trim();
  name=name.replace(/[^A-Za-z\u0600-\u06FF\s'-]/g,' ').replace(/\s+/g,' ').trim();
  const normalized=normalizeDigits(raw);
  const dateRegex=/(?:^|\b)(0?[1-9]|[12]\d|3[01])[\/.\-\s](0?[1-9]|1[0-2])[\/.\-\s]((?:19|20)\d{2})(?:\b|$)|(?:^|\b)((?:19|20)\d{2})[\/.\-\s](0?[1-9]|1[0-2])[\/.\-\s](0?[1-9]|[12]\d|3[01])(?:\b|$)/;
  const dateLines=lines.filter(x=>/(?:date.{0,12}naissance|تاريخ.{0,12}الميلاد)/i.test(x));
  const dm=(normalizeDigits(dateLines.join(' '))+' '+normalized).match(dateRegex);
  let birthDate='';if(dm)birthDate=dm[1]?(dm[1].padStart(2,'0')+'/'+dm[2].padStart(2,'0')+'/'+dm[3]):(dm[6].padStart(2,'0')+'/'+dm[5].padStart(2,'0')+'/'+dm[4]);
  const digitRuns=normalized.match(/\d[\d\s.-]{10,28}\d/g)||[];
  const ids=digitRuns.map(x=>x.replace(/\D/g,'')).filter(x=>x.length>=12&&x.length<=20).sort((a,b)=>Math.abs(a.length-18)-Math.abs(b.length-18));
  return {name,birthDate,nationalId:ids[0]||''};
 }
 function scoreCard(raw,d){const letters=(String(raw).match(/[A-Za-z\u0600-\u06FF]/g)||[]).length;return (d.name?35:0)+(d.birthDate?25:0)+(d.nationalId?35:0)+Math.min(letters,30)+Math.min(String(raw).length/20,10);}
 function fillCardFields(raw){
  const d=parseCardText(raw);if(d.name)$('nw-name').value=d.name;if(d.birthDate)$('nw-birth').value=d.birthDate;if(d.nationalId)$('nw-id-number').value=d.nationalId;
  $('nw-ocr-review').textContent='النص المستخرج من البطاقة للمراجعة:\n'+raw;$('nw-ocr-review').style.display='block';
  const found=[d.name?'الاسم واللقب':null,d.birthDate?'تاريخ الميلاد':null,d.nationalId?'رقم التعريف الوطني':null].filter(Boolean);
  $('nw-ocr-status').textContent=found.length?'تم استخراج: '+found.join('، ')+'. راجع الخانات وصحّح الاسم واللقب قبل الحفظ.':'تم التقاط النص لكن تعذر تحديد الحقول بثقة. راجع النص وأدخل البيانات الناقصة يدوياً.';
  return d;
 }
 async function ensureCardOcrWorker(){
  if(ocrWorker)return ocrWorker;
  $('nw-ocr-status').textContent='تحميل محرك OCR واللغات العربية والفرنسية والإنجليزية…';
  ocrWorker=await Tesseract.createWorker(['ara','fra','eng'],1,{logger:m=>{const st=String(m.status||'');if(st==='loading tesseract core')$('nw-ocr-status').textContent='تحميل محرك القراءة…';else if(st==='loading language traineddata')$('nw-ocr-status').textContent='تحميل ملفات اللغات…';else if(st==='initializing tesseract')$('nw-ocr-status').textContent='تهيئة محرك القراءة…';else if(st==='recognizing text'&&typeof m.progress==='number')$('nw-ocr-status').textContent='تحليل البطاقة '+Math.round(m.progress*100)+'٪…';}});
  await ocrWorker.setParameters({preserve_interword_spaces:'1'});return ocrWorker;
 }
 function prepareCardFrame(canvas,ctx,mode){
  const w=video.videoWidth,h=video.videoHeight;if(!w||!h)return false;
  const sx=Math.round(w*.025),sy=Math.round(h*.025),sw=Math.round(w*.95),sh=Math.round(h*.95),scale=Math.min(2.2,Math.max(1.4,1500/sw));
  canvas.width=Math.round(sw*scale);canvas.height=Math.round(sh*scale);ctx.save();ctx.filter=mode==='soft'?'grayscale(1) contrast(1.45) brightness(1.12)':'grayscale(1) contrast(1.85) brightness(1.08)';ctx.drawImage(video,sx,sy,sw,sh,0,0,canvas.width,canvas.height);ctx.restore();
  if(mode==='threshold'){const im=ctx.getImageData(0,0,canvas.width,canvas.height),d=im.data;for(let i=0;i<d.length;i+=4){const v=(d[i]+d[i+1]+d[i+2])/3>150?255:0;d[i]=d[i+1]=d[i+2]=v;}ctx.putImageData(im,0,0);}return true;
 }
 async function startAutomaticCardScan(){
  stopCardCamera(false);$('nw-ocr-review').style.display='none';cameraPanel.style.display='flex';$('nw-ocr-status').textContent='جارٍ فتح الكاميرا الخلفية…';scanButton.disabled=true;
  const retry=$('nw-camera-retry');if(retry)retry.disabled=true;scanLoopActive=true;let bestRaw='',bestScore=0,attempt=0;
  try{
   if(!navigator.mediaDevices?.getUserMedia)throw new Error('الكاميرا غير مدعومة في WebView.');
   if(!window.Tesseract)throw new Error('محرك OCR غير محمّل. تحقق من الإنترنت ثم أعد المحاولة.');
   cameraStream=await navigator.mediaDevices.getUserMedia({audio:false,video:{facingMode:{ideal:'environment'},width:{ideal:1920},height:{ideal:1080}}});if(!scanLoopActive)return;
   video.srcObject=cameraStream;await video.play();const worker=await ensureCardOcrWorker();if(!scanLoopActive||!cameraStream)return;
   const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d',{willReadFrequently:true});if(!ctx)throw new Error('تعذر تجهيز الصورة.');
   const modes=['soft','threshold'],started=Date.now();
   while(scanLoopActive&&cameraStream&&attempt<8&&Date.now()-started<150000){
    if(video.readyState<2||!video.videoWidth){await waitForScan(300);continue;}
    for(const mode of modes){if(!scanLoopActive)break;prepareCardFrame(canvas,ctx,mode);await worker.setParameters({tessedit_pageseg_mode:mode==='soft'?'6':'11'});attempt++;
     const result=await worker.recognize(canvas);if(!scanLoopActive)break;const raw=String(result?.data?.text||'').trim(),d=parseCardText(raw),score=scoreCard(raw,d);
     if(score>bestScore){bestScore=score;bestRaw=raw;}if(d.name||d.birthDate||d.nationalId){fillCardFields(raw);stopCardCamera(false);break;}
    }
    if(!scanLoopActive)break;$('nw-ocr-status').textContent='تم فحص '+attempt+' صور محسّنة. '+(bestRaw?'جارٍ مقارنة أفضل قراءة…':'ثبّت البطاقة واجعل الإضاءة جيدة.');await waitForScan(700);
   }
   if(scanLoopActive){if(bestRaw)fillCardFields(bestRaw);const d=parseCardText(bestRaw);if(!d.name&&!d.birthDate&&!d.nationalId)$('nw-ocr-status').textContent='لم يتمكن OCR من تحديد البيانات تلقائياً. النص المقروء ظاهر للمراجعة؛ أدخل الحقول الناقصة أو أعد المحاولة بصورة أوضح.';stopCardCamera(false);}
  }catch(err){$('nw-ocr-status').textContent='تعذر إكمال المسح: '+(err?.message||'خطأ غير معروف')+' · اضغط إعادة المحاولة.';stopCardCamera(false);}
  finally{scanButton.disabled=false;if(retry)retry.disabled=false;}
 }
 scanButton.addEventListener('click',startAutomaticCardScan);
 $('nw-camera-close').addEventListener('click',()=>stopCardCamera(true));
 $('nw-camera-retry').addEventListener('click',startAutomaticCardScan);
"""
s=s[:start]+js+"\n"+s[end:]
p.write_text(s,encoding="utf-8")
print("PASS: V4 multilingual OCR, multi-pass preprocessing, and field extraction installed.")
