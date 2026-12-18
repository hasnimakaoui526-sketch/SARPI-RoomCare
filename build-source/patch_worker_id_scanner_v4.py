from pathlib import Path

p = Path("app/src/main/assets/index.html")
s = p.read_text(encoding="utf-8")
if "SARPI-WORKER-ID-SCANNER-V7" in s:
    raise SystemExit("V7 already applied")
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
 /* SARPI-WORKER-ID-SCANNER-V7 */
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
 function cardGuideCrop(source=video){
  const w=source.videoWidth||source.width,h=source.videoHeight||source.height;
  if(!w||!h)return null;
  const rect=video.parentElement?.getBoundingClientRect?.();
  const boxAspect=rect&&rect.width>0&&rect.height>0?rect.width/rect.height:4/5;
  const sourceAspect=w/h;
  let vx=0,vy=0,vw=w,vh=h;
  /* Match object-fit:cover exactly; avoid reading the sides cropped out of the live preview. */
  if(sourceAspect>boxAspect){vw=h*boxAspect;vx=(w-vw)/2;}
  else{vh=w/boxAspect;vy=(h-vh)/2;}
  return {sx:Math.round(vx+vw*.05),sy:Math.round(vy+vh*.25),
   sw:Math.round(vw*.90),sh:Math.round(vh*.50)};
 }
 function prepareCardFrame(canvas,ctx,mode,source=video,crop=null){
  const w=source.videoWidth||source.width,h=source.videoHeight||source.height;
  const area=crop||cardGuideCrop(source);
  if(!w||!h||!area||area.sw<2||area.sh<2)return false;
  const scale=Math.min(2.2,Math.max(1.0,1600/area.sw));
  canvas.width=Math.round(area.sw*scale);canvas.height=Math.round(area.sh*scale);
  ctx.save();
  ctx.filter=mode==='sharp'?'grayscale(1) contrast(1.58) brightness(1.10)':'grayscale(1) contrast(1.28) brightness(1.18)';
  ctx.drawImage(source,area.sx,area.sy,area.sw,area.sh,0,0,canvas.width,canvas.height);
  ctx.restore();
  if(mode==='binary'){
   const im=ctx.getImageData(0,0,canvas.width,canvas.height),px=im.data;
   for(let i=0;i<px.length;i+=4){const v=(px[i]*.299+px[i+1]*.587+px[i+2]*.114)>155?255:0;px[i]=px[i+1]=px[i+2]=v;}
   ctx.putImageData(im,0,0);
  }
  return true;
 }
 function measureCardFrame(source,crop,sampleCanvas,sampleCtx,previous){
  sampleCanvas.width=240;sampleCanvas.height=150;
  sampleCtx.drawImage(source,crop.sx,crop.sy,crop.sw,crop.sh,0,0,240,150);
  const data=sampleCtx.getImageData(0,0,240,150).data;
  const gray=new Uint8Array(240*150);
  let sum=0,sumSq=0,edgeCount=0,lapSum=0,lapSq=0,motionSum=0;
  for(let i=0,p=0;i<data.length;i+=4,p++){
   const v=Math.round(data[i]*.299+data[i+1]*.587+data[i+2]*.114);
   gray[p]=v;sum+=v;sumSq+=v*v;
   if(previous)motionSum+=Math.abs(v-previous[p]);
  }
  for(let y=1;y<149;y++)for(let x=1;x<239;x++){
   const p=y*240+x,c=gray[p],right=gray[p+1],down=gray[p+240];
   if(Math.abs(c-right)>22)edgeCount++;
   if(Math.abs(c-down)>22)edgeCount++;
   const lap=4*c-gray[p-1]-gray[p+1]-gray[p-240]-gray[p+240];
   lapSum+=lap;lapSq+=lap*lap;
  }
  const total=240*150,mean=sum/total,variance=Math.max(0,sumSq/total-mean*mean);
  const lapN=238*148,lapMean=lapSum/lapN,sharpness=Math.max(0,lapSq/lapN-lapMean*lapMean);
  const edgeDensity=edgeCount/(2*lapN),motion=previous?motionSum/total:999;
  const readable=mean>38&&mean<248&&Math.sqrt(variance)>18&&edgeDensity>.014&&sharpness>25;
  return {gray,mean,contrast:Math.sqrt(variance),edgeDensity,sharpness,motion,readable};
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
 window.sarpiRecognizeUploadedWorkerCard=async function(source){
  if(!source||!(source.width||source.videoWidth))throw new Error('صورة البطاقة غير صالحة.');
  const worker=await ensureCardOcrWorker(),results=[];
  const maxSide=2200,sw=source.width||source.videoWidth,sh=source.height||source.videoHeight;
  const scale=Math.min(1,maxSide/Math.max(sw,sh));
  const base=document.createElement('canvas');base.width=Math.max(1,Math.round(sw*scale));base.height=Math.max(1,Math.round(sh*scale));
  const bctx=base.getContext('2d');if(!bctx)throw new Error('تعذر تجهيز صورة البطاقة.');
  bctx.drawImage(source,0,0,base.width,base.height);
  let bestRaw='',bestScore=-1,bestData={name:'',birthDate:'',nationalId:''};
  for(const angle of [0,90,180,270]){
   const rotated=document.createElement('canvas');
   rotated.width=angle%180?base.height:base.width;
   rotated.height=angle%180?base.width:base.height;
   const rctx=rotated.getContext('2d');if(!rctx)continue;
   rctx.translate(rotated.width/2,rotated.height/2);
   rctx.rotate(angle*Math.PI/180);
   rctx.drawImage(base,-base.width/2,-base.height/2);
   await worker.setParameters({tessedit_pageseg_mode:'11',preserve_interword_spaces:'1',user_defined_dpi:'300'});
   const result=await worker.recognize(rotated);
   const raw=String(result?.data?.text||'').trim();
   if(!raw)continue;
   const d=parseCardText(raw),score=fieldScore(raw,d,result?.data?.confidence);
   results.push({raw,score});
   if(score>bestScore){bestScore=score;bestRaw=raw;bestData=d}
   if(d.name&&d.birthDate&&d.name.split(/\s+/).length>=2)break;
  }
  if(!bestRaw){
   $('nw-ocr-status').textContent='لم يتم العثور على نص واضح في الصورة. اختر صورة كاملة للبطاقة مع إضاءة جيدة.';
   return {name:'',birthDate:'',nationalId:'',raw:''};
  }
  const agreed=consensus(results);
  fillCardFields(bestRaw,null,{
   name:agreed.name||bestData.name,
   birthDate:agreed.birthDate||bestData.birthDate,
   nationalId:agreed.nationalId||bestData.nationalId
  });
  return {...(agreed.name||bestData.name?{name:agreed.name||bestData.name}:{}),
   birthDate:agreed.birthDate||bestData.birthDate,
   nationalId:agreed.nationalId||bestData.nationalId,raw:bestRaw};
 };
 async function startAutomaticCardScan(){
  stopCardCamera(false);
  $('nw-ocr-review').style.display='none';
  cameraPanel.style.display='flex';
  scanButton.disabled=true;
  const retry=$('nw-camera-retry');if(retry)retry.disabled=true;
  scanLoopActive=true;
  const scanStarted=Date.now();
  try{
   if(!window.Tesseract)throw new Error('محرك OCR غير محمّل. تحقق من الإنترنت ثم أعد المحاولة.');
   /* Load and initialize OCR before opening the camera: no need to hold the phone while languages download. */
   $('nw-ocr-status').textContent='جارٍ تجهيز محرك القراءة قبل تشغيل الكاميرا…';
   const worker=await ensureCardOcrWorker();
   if(!scanLoopActive)return;
   if(!navigator.mediaDevices?.getUserMedia)throw new Error('الكاميرا غير مدعومة في WebView.');
   $('nw-ocr-status').textContent='تم تجهيز الماسح. تُفتح الكاميرا الآن وتلتقط البطاقة تلقائياً عند وضوحها وثباتها…';
   cameraStream=await navigator.mediaDevices.getUserMedia({audio:false,video:{
    facingMode:{ideal:'environment'},width:{ideal:1920},height:{ideal:1080},
    focusMode:{ideal:'continuous'},exposureMode:{ideal:'continuous'}
   }});
   if(!scanLoopActive)return;
   video.srcObject=cameraStream;await video.play();
   const track=cameraStream.getVideoTracks()[0];
   try{
    const caps=track?.getCapabilities?.()||{},advanced={};
    if(Array.isArray(caps.focusMode)&&caps.focusMode.includes('continuous'))advanced.focusMode='continuous';
    if(Array.isArray(caps.exposureMode)&&caps.exposureMode.includes('continuous'))advanced.exposureMode='continuous';
    if(Array.isArray(caps.whiteBalanceMode)&&caps.whiteBalanceMode.includes('continuous'))advanced.whiteBalanceMode='continuous';
    if(Object.keys(advanced).length)await track.applyConstraints({advanced:[advanced]});
   }catch(_){}
   await waitForScan(900);
   const sampleCanvas=document.createElement('canvas'),sampleCtx=sampleCanvas.getContext('2d',{willReadFrequently:true});
   const captureCanvas=document.createElement('canvas'),captureCtx=captureCanvas.getContext('2d');
   if(!sampleCtx||!captureCtx)throw new Error('تعذر تجهيز التقاط صورة البطاقة.');
   $('nw-ocr-status').textContent='وجّه البطاقة داخل الإطار الذهبي فقط. سيُلتقط التصوير تلقائياً عند ثبات الصورة ووضوح الكتابة؛ لا تضغط أي زر ولا تنتظر بعد الالتقاط.';
   let previous=null,stableFrames=0,qualityFrames=0,lastStatus=0,captured=null,capturedCrop=null;
   const detectionStarted=Date.now();
   while(scanLoopActive&&cameraStream&&Date.now()-detectionStarted<25000){
    if(video.readyState<2||!video.videoWidth){await waitForScan(180);continue;}
    const crop=cardGuideCrop(video);
    if(!crop){await waitForScan(180);continue;}
    const q=measureCardFrame(video,crop,sampleCanvas,sampleCtx,previous);
    if(q.readable&&q.motion<8.5){stableFrames++;qualityFrames++;}
    else if(q.readable&&q.motion<13){stableFrames=Math.max(0,stableFrames-1);qualityFrames++;}
    else{stableFrames=0;qualityFrames=0;}
    previous=q.gray;
    if(stableFrames>=5){
     captureCanvas.width=video.videoWidth;captureCanvas.height=video.videoHeight;
     captureCtx.drawImage(video,0,0,captureCanvas.width,captureCanvas.height);
     captured=captureCanvas;capturedCrop=crop;
     break;
    }
    if(Date.now()-lastStatus>1100){
     $('nw-ocr-status').textContent=q.readable
      ?'اكتُشفت كتابة البطاقة. جارٍ تثبيت التركيز تلقائياً…'
      :'ابعد البطاقة قليلاً عن اللمعان وقرّبها داخل الإطار حتى تظهر الكتابة بوضوح…';
     lastStatus=Date.now();
    }
    await waitForScan(180);
   }
   if(!scanLoopActive)return;
   if(!captured){
    stopCardCamera(false);
    $('nw-ocr-status').textContent='لم تُلتقط البطاقة تلقائياً لأن الصورة لم تصبح واضحة وثابتة. أعد توجيه الكاميرا نحو البطاقة مع إضاءة أفضل ثم اضغط إعادة المحاولة.';
    return;
   }
   /* Stop camera immediately after the automatic shutter; OCR now runs on the frozen image. */
   if(cameraStream){cameraStream.getTracks().forEach(t=>t.stop());cameraStream=null;}
   video.srcObject=null;
   $('nw-ocr-status').textContent='تم التقاط البطاقة تلقائياً وإغلاق الكاميرا. جارٍ تحليل الصورة…';
   const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d',{willReadFrequently:true});
   if(!ctx)throw new Error('تعذر تجهيز صورة البطاقة للتحليل.');
   const results=[];let bestRaw='',bestScore=0,attempt=0;
   const modes=['sharp','binary'];
   for(let pass=0;pass<modes.length&&scanLoopActive;pass++){
    const mode=modes[pass];
    $('nw-ocr-status').textContent=pass===0?'تم التصوير. قراءة البطاقة وتحليل الحقول…':'تحسين القراءة والتحقق من الحقول…';
    if(!prepareCardFrame(canvas,ctx,mode,captured,capturedCrop))throw new Error('تعذر قص منطقة البطاقة.');
    await worker.setParameters({tessedit_pageseg_mode:mode==='binary'?'11':'6'});
    const result=await worker.recognize(canvas);attempt++;
    if(!scanLoopActive)break;
    const raw=String(result?.data?.text||'').trim(),confidence=Number(result?.data?.confidence)||0,d=parseCardText(raw);
    const score=fieldScore(raw,d,confidence);
    if(raw.length&&score>bestScore){bestScore=score;bestRaw=raw;}
    if(raw.length)results.push({raw,score});
    const agreed=consensus(results);
    if(agreed.name&&agreed.birthDate)break;
   }
   if(scanLoopActive){
    const agreed=consensus(results);
    if(bestRaw){
     fillCardFields(bestRaw,null,agreed);
     const elapsed=((Date.now()-scanStarted)/1000).toFixed(1);
     $('nw-ocr-status').textContent='اكتمل الالتقاط والتحليل تلقائياً خلال '+elapsed+' ثانية. راجع البيانات قبل الحفظ؛ لم يحتج الأمر إلى حمل الهاتف أثناء التحليل.';
    }else $('nw-ocr-status').textContent='تم التقاط الصورة، لكن النص لم يُقرأ بوضوح. راجع الإضاءة والانعكاس ثم أعد المسح.';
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
print("PASS: V7 preloaded OCR, automatic stable-and-sharp card capture, autofocus, exact preview crop, immediate camera release, and OCR on the frozen image.")
