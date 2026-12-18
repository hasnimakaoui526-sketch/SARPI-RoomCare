from pathlib import Path

p = Path("app/src/main/assets/index.html")
s = p.read_text(encoding="utf-8")
if "SARPI-WORKER-ID-SCANNER-V6" in s:
    raise SystemExit("V6 already applied")
if "SARPI-WORKER-ID-SCANNER-V3" not in s:
    raise SystemExit("V3 marker missing")

# Use the latest Tesseract.js runtime. Its v7.0.0 release adds the relaxed-SIMD
# WASM build for faster recognition while retaining the existing language data.
old_runtime = '<script src="https://cdn.jsdelivr.net/npm/tesseract.js@5/dist/tesseract.min.js"></script>'
new_runtime = '<script src="https://cdn.jsdelivr.net/npm/tesseract.js@7/dist/tesseract.min.js"></script>'
if old_runtime in s:
    s = s.replace(old_runtime, new_runtime, 1)
elif new_runtime not in s:
    raise SystemExit("Tesseract.js runtime script tag not found.")

start = s.find(" const scanButton=$('nw-scan-card')")
end = s.find(" $('nw-name').addEventListener('input'", start)
if start < 0 or end < 0:
    raise SystemExit("Scanner block anchors missing")

js = r"""
 /* SARPI-WORKER-ID-SCANNER-V6 */
 const scanButton=$('nw-scan-card'),cameraPanel=$('nw-camera-panel'),video=$('nw-camera-video');
 let cameraStream=null,ocrWorker=null,scanLoopActive=false;
 const waitForScan=ms=>new Promise(resolve=>setTimeout(resolve,ms));
 const normalizeDigits=v=>String(v||'').replace(/[٠-٩]/g,d=>String('٠١٢٣٤٥٦٧٨٩'.indexOf(d))).replace(/[۰-۹]/g,d=>String('۰۱۲۳۴۵۶۷۸۹'.indexOf(d)));
 const cleanLine=v=>String(v||'').replace(/[|¦]/g,' ').replace(/[ـ_]/g,' ').replace(/\s+/g,' ').trim();
 const datePattern=/(?:^|\b)(0?[1-9]|[12]\d|3[01])[\/.\-\s](0?[1-9]|1[0-2])[\/.\-\s]((?:19|20)\d{2})(?:\b|$)|(?:^|\b)((?:19|20)\d{2})[\/.\-\s](0?[1-9]|1[0-2])[\/.\-\s](0?[1-9]|[12]\d|3[01])(?:\b|$)/;
 function stopCardCamera(hidePanel=true){
  scanLoopActive=false;
  if(cameraStream){cameraStream.getTracks().forEach(t=>t.stop());cameraStream=null;}
  video.srcObject=null;
  if(hidePanel)cameraPanel.style.display='none';
 }
 function extractAfterLabel(lines,patterns){
  for(let i=0;i<lines.length;i++){
   for(const pattern of patterns){
    const m=lines[i].match(pattern);
    if(!m)continue;
    let rest=cleanLine(lines[i].slice((m.index||0)+m[0].length).replace(/^[\s:：؛\-]+/,''));
    rest=rest.replace(/^(?:nom|pr[ée]nom|surname|given names?|الاسم|اللقب)\s*/i,'').trim();
    if(rest.length>=2&&!patterns.some(x=>x.test(rest)))return rest;
    for(let j=i+1;j<Math.min(lines.length,i+3);j++){
     const candidate=cleanLine(lines[j]);
     if(candidate.length>=2&&!/(?:date.{0,8}naissance|nationalit|nom|pr[ée]nom|الجمهورية|الجزائرية|بطاقة|التعريف|تاريخ|الميلاد|اللقب|الاسم)/i.test(candidate))return candidate;
    }
   }
  }
  return '';
 }
 function parseCardText(raw){
  const lines=String(raw||'').split(/\r?\n/).map(cleanLine).filter(Boolean);
  const surname=extractAfterLabel(lines,[/(?:^|\b)nom(?:\b|$)\s*[:：\-]?/i,/اللقب\s*[:：\-]?/i]);
  const given=extractAfterLabel(lines,[/(?:^|\b)pr[ée]nom(?:s)?(?:\b|$)\s*[:：\-]?/i,/الاسم\s*[:：\-]?/i]);
  const excluded=/(?:r[ée]publique|alg[ée]rienne|carte|identit[ée]|naissance|nationalit|date|lieu|الجمهورية|الجزائرية|بطاقة|التعريف|الجنسية|تاريخ|الميلاد|مكان|اللقب|الاسم|nom|pr[ée]nom)/i;
  const usable=lines.filter(x=>/[A-Za-z\u0600-\u06FF]{2,}/.test(x)&&!excluded.test(x)&&x.length>=3&&x.length<=48);
  let name=[given,surname].filter(Boolean).join(' ').trim();
  if(name.length<3&&usable.length)name=usable.slice(0,2).join(' ').trim();
  name=name.replace(/[^A-Za-z\u0600-\u06FF\s'-]/g,' ').replace(/\s+/g,' ').trim();
  const dateLines=lines.filter(x=>/(?:date.{0,12}naissance|تاريخ.{0,12}الميلاد)/i.test(x));
  const dateSource=normalizeDigits(dateLines.join(' '));
  const fullSource=normalizeDigits(raw);
  const matches=[];
  for(const source of [dateSource,fullSource]){
   let m;const re=new RegExp(datePattern.source,'g');
   while((m=re.exec(source))!==null){
    let value=m[1]?m[1].padStart(2,'0')+'/'+m[2].padStart(2,'0')+'/'+m[3]:m[6].padStart(2,'0')+'/'+m[5].padStart(2,'0')+'/'+m[4];
    const parts=value.split('/').map(Number),d=new Date(parts[2],parts[1]-1,parts[0]);
    if(d.getFullYear()===parts[2]&&d.getMonth()===parts[1]-1&&d.getDate()===parts[0]&&parts[2]>=1900&&parts[2]<=new Date().getFullYear())matches.push({value,labelled:source===dateSource});
   }
  }
  const birthDate=(matches.find(x=>x.labelled)||matches[0]||{}).value||'';
  const idLines=lines.filter(x=>/(?:num[eé]ro|national|identification|nin|رقم.{0,15}(?:التعريف|الوطني)|التعريف.{0,10}الوطني)/i.test(x));
  const digitGroups=source=>{
   const compact=normalizeDigits(source).replace(/[٠-٩]/g,d=>String('٠١٢٣٤٥٦٧٨٩'.indexOf(d)));
   return (compact.match(/\d[\d\s.-]{10,28}\d/g)||[]).map(x=>x.replace(/\D/g,'')).filter(x=>x.length===18);
  };
  const idCandidates=[...digitGroups(idLines.join(' ')),...digitGroups(raw)];
  const nationalId=idCandidates[0]||'';
  return {name,birthDate,nationalId};
 }
 function fieldScore(raw,d,confidence){
  const letters=(String(raw).match(/[A-Za-z\u0600-\u06FF]/g)||[]).length;
  return (d.name?30:0)+(d.birthDate?25:0)+(d.nationalId?35:0)+Math.min(letters,30)*.25+Math.max(0,Math.min(100,Number(confidence)||0))*.1;
 }
 function fillCardFields(raw,confidence,verified=null){
  const d=verified||parseCardText(raw);
  if(d.name)$('nw-name').value=d.name;
  if(d.birthDate)$('nw-birth').value=d.birthDate;
  if(d.nationalId)$('nw-id-number').value=d.nationalId;
  $('nw-ocr-review').textContent='النص المقروء من البطاقة للمراجعة (قد يحتوي على أخطاء OCR):\n'+raw;
  $('nw-ocr-review').style.display='block';
  const found=[d.name?'الاسم واللقب':null,d.birthDate?'تاريخ الميلاد':null,d.nationalId?'رقم التعريف الوطني (18 رقماً)':null].filter(Boolean);
  $('nw-ocr-status').textContent=found.length?'تم استخراج: '+found.join('، ')+'. راجع كل خانة مع البطاقة قبل الحفظ.':'لم تُحدد الحقول بثقة. النص ظاهر للمراجعة، وأدخل البيانات الناقصة يدوياً.';
  return d;
 }
 async function ensureCardOcrWorker(){
  if(ocrWorker)return ocrWorker;
  $('nw-ocr-status').textContent='تحميل محرك القراءة واللغات العربية والفرنسية والإنجليزية لأول مرة…';
  ocrWorker=await Tesseract.createWorker(['ara','fra','eng'],1,{logger:m=>{
   const st=String(m.status||'');
   if(st==='loading tesseract core')$('nw-ocr-status').textContent='تحميل محرك OCR…';
   else if(st==='loading language traineddata')$('nw-ocr-status').textContent='تحميل ملفات اللغة…';
   else if(st==='initializing tesseract')$('nw-ocr-status').textContent='تهيئة محرك القراءة…';
   else if(st==='recognizing text'&&typeof m.progress==='number')$('nw-ocr-status').textContent='تحليل الصورة '+Math.round(m.progress*100)+'٪…';
  }});
  await ocrWorker.setParameters({preserve_interword_spaces:'1',user_defined_dpi:'300'});
  return ocrWorker;
 }
 function prepareCardFrame(canvas,ctx,mode,source=video){
  const w=source.videoWidth||source.width,h=source.videoHeight||source.height;if(!w||!h)return false;
  /* Crop only the gold guide and cap OCR input size to keep Android processing fast. */
  const sx=Math.round(w*.05),sy=Math.round(h*.25),sw=Math.round(w*.90),sh=Math.round(h*.50);
  const scale=Math.min(2.2,Math.max(1.0,1600/sw));
  canvas.width=Math.round(sw*scale);canvas.height=Math.round(sh*scale);
  ctx.save();
  ctx.filter=mode==='sharp'?'grayscale(1) contrast(1.58) brightness(1.10)':'grayscale(1) contrast(1.28) brightness(1.18)';
  ctx.drawImage(source,sx,sy,sw,sh,0,0,canvas.width,canvas.height);
  ctx.restore();
  if(mode==='binary'){
   const im=ctx.getImageData(0,0,canvas.width,canvas.height),px=im.data;
   for(let i=0;i<px.length;i+=4){const v=(px[i]*.299+px[i+1]*.587+px[i+2]*.114)>155?255:0;px[i]=px[i+1]=px[i+2]=v;}
   ctx.putImageData(im,0,0);
  }
  return true;
 }
 function consensus(results){
  const counts=new Map();
  for(const r of results){
   const d=parseCardText(r.raw);
   for(const [key,value] of Object.entries(d)){
    if(!value)continue;
    const k=key+'|'+value;
    const prev=counts.get(k)||{key,value,count:0,totalScore:0,bestScore:-1};
    prev.count++;
    prev.totalScore+=Number(r.score)||0;
    if((Number(r.score)||0)>prev.bestScore)prev.bestScore=Number(r.score)||0;
    counts.set(k,prev);
   }
  }
  const best={name:'',birthDate:'',nationalId:''};
  for(const key of Object.keys(best)){
   const options=[...counts.values()].filter(x=>x.key===key)
    .sort((a,b)=>b.count-a.count||b.bestScore-a.bestScore||b.totalScore-a.totalScore);
   /* A single high-quality pass may populate a field; two passes break ties. */
   if(options.length)best[key]=options[0].value;
  }
  return best;
 }
 async function startAutomaticCardScan(){
  stopCardCamera(false);
  $('nw-ocr-review').style.display='none';
  cameraPanel.style.display='flex';
  $('nw-ocr-status').textContent='جارٍ فتح الكاميرا الخلفية…';
  scanButton.disabled=true;
  const retry=$('nw-camera-retry');if(retry)retry.disabled=true;
  scanLoopActive=true;
  const results=[];let bestRaw='',bestScore=0,attempt=0;
  const scanStarted=Date.now();
  try{
   if(!navigator.mediaDevices?.getUserMedia)throw new Error('الكاميرا غير مدعومة في WebView.');
   if(!window.Tesseract)throw new Error('محرك OCR غير محمّل. تحقق من الإنترنت ثم أعد المحاولة.');
   cameraStream=await navigator.mediaDevices.getUserMedia({audio:false,video:{facingMode:{ideal:'environment'},width:{ideal:1920},height:{ideal:1080}}});
   if(!scanLoopActive)return;
   video.srcObject=cameraStream;await video.play();
   const worker=await ensureCardOcrWorker();if(!scanLoopActive||!cameraStream)return;
   const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d',{willReadFrequently:true});
   if(!ctx)throw new Error('تعذر تجهيز صورة الكاميرا.');
   $('nw-ocr-status').textContent='ضع البطاقة كاملة داخل الإطار وثبّت الهاتف لحظة لالتقاط صورة واضحة…';
   await waitForScan(700);
   for(let wait=0;wait<20&&scanLoopActive&&(!video.videoWidth||video.readyState<2);wait++)await waitForScan(100);
   if(!scanLoopActive)return;
   if(!video.videoWidth||!video.videoHeight)throw new Error('لم تصل صورة الكاميرا بعد. أعد المحاولة.');
   /* Freeze one frame so both readings compare the exact same card image. */
   const source=document.createElement('canvas');
   source.width=video.videoWidth;source.height=video.videoHeight;
   const sourceCtx=source.getContext('2d');
   if(!sourceCtx)throw new Error('تعذر التقاط صورة البطاقة.');
   sourceCtx.drawImage(video,0,0,source.width,source.height);
   const modes=['sharp','binary'];
   for(let pass=0;pass<modes.length&&scanLoopActive&&cameraStream;pass++){
    const mode=modes[pass];
    $('nw-ocr-status').textContent=pass===0?'القراءة الذكية 1/2 · تحليل الصورة المحسّنة…':'تحسين اختياري 2/2 · فحص الجزء غير الواضح فقط…';
    if(!prepareCardFrame(canvas,ctx,mode,source))throw new Error('تعذر تجهيز إطار البطاقة.');
    await worker.setParameters({tessedit_pageseg_mode:mode==='binary'?'11':'6'});
    const result=await worker.recognize(canvas);attempt++;
    if(!scanLoopActive)break;
    const raw=String(result?.data?.text||'').trim(),confidence=Number(result?.data?.confidence)||0,d=parseCardText(raw);
    const score=fieldScore(raw,d,confidence);
    if(raw.length&&score>bestScore){bestScore=score;bestRaw=raw;}
    if(raw.length)results.push({raw,score});
    const agreed=consensus(results);
    const found=[agreed.name?'الاسم':null,agreed.birthDate?'الميلاد':null,agreed.nationalId?'الرقم الوطني':null].filter(Boolean);
    $('nw-ocr-status').textContent='القراءة '+attempt+'/2 · '+(found.length?'اكتُشف: '+found.join('، '):'جارٍ التحقق من وضوح النص…');
    /* Stop after the first pass when the two core fields are present. */
    if(agreed.name&&agreed.birthDate)break;
   }
   if(scanLoopActive){
    const agreed=consensus(results);
    if(bestRaw){
     fillCardFields(bestRaw,null,agreed);
     const elapsed=((Date.now()-scanStarted)/1000).toFixed(1);
     $('nw-ocr-status').textContent='اكتمل المسح الذكي بعد '+attempt+' قراءة في '+elapsed+' ثانية. راجع الخانات قبل الحفظ؛ الحقول غير المقروءة تُترك فارغة.';
    }else $('nw-ocr-status').textContent='لم تُقرأ البطاقة بوضوح. نظّف العدسة، حسّن الإضاءة وثبّت البطاقة داخل الإطار ثم أعد المحاولة، أو أدخل البيانات يدوياً.';
   }
   stopCardCamera(false);
  }catch(err){
   $('nw-ocr-status').textContent='تعذر إكمال المسح: '+(err?.message||'خطأ غير معروف')+' · تحقق من اتصال الإنترنت وصلاحية الكاميرا.';
   stopCardCamera(false);
  }finally{
   scanButton.disabled=false;if(retry)retry.disabled=false;
  }
 }
 scanButton.addEventListener('click',startAutomaticCardScan);
 $('nw-camera-close').addEventListener('click',()=>stopCardCamera(true));
 $('nw-camera-retry').addEventListener('click',startAutomaticCardScan);
"""
s = s[:start] + js + "\n" + s[end:]
p.write_text(s, encoding="utf-8")
print("PASS: V6 Tesseract.js 7, frozen-frame OCR, adaptive one-or-two-pass recognition, validated extraction, and review-first field filling.")
