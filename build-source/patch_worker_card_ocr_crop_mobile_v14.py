from pathlib import Path
import re

p = Path("app/src/main/assets/index.html")
s = p.read_text(encoding="utf-8")

MARKER = "SARPI-WORKER-CARD-OCR-CROP-AND-MOBILE-V14"
if MARKER in s:
    raise SystemExit("V14 card cropper and mobile layout already applied")
for required in ("SARPI-WORKER-CARD-QUALITY-AND-MANUAL-CONFIRM-V13",
                 "SARPI-WORKER-PHONE-PHOTO-V11",
                 "SARPI-WORKER-ID-SCANNER-V7"):
    if required not in s:
        raise SystemExit("Missing prerequisite: " + required)

# A. Mobile-first registration sheet. The whole form becomes scrollable within
# the available visual viewport and the main action remains reachable.
css_anchor = "#sarpi-new-worker.open{display:flex}\n#sarpi-new-worker *{box-sizing:border-box}"
css_new = """#sarpi-new-worker.open{display:flex}
#sarpi-new-worker{align-items:flex-start;justify-content:center;overflow-y:auto;overscroll-behavior:contain;-webkit-overflow-scrolling:touch;padding:calc(env(safe-area-inset-top,0px) + 8px) 10px calc(env(safe-area-inset-bottom,0px) + 12px)}
#sarpi-new-worker *{box-sizing:border-box}
#sarpi-new-worker .nw-card{width:min(100%,430px);max-height:calc(100vh - env(safe-area-inset-top,0px) - env(safe-area-inset-bottom,0px) - 16px);overflow-y:auto;overflow-x:hidden;overscroll-behavior:contain;-webkit-overflow-scrolling:touch;margin:auto;padding:clamp(12px,2.2vh,20px) 14px calc(16px + env(safe-area-inset-bottom,0px))}
@supports(height:100dvh){
 #sarpi-new-worker .nw-card{max-height:calc(100dvh - env(safe-area-inset-top,0px) - env(safe-area-inset-bottom,0px) - 16px)}
}
#sarpi-new-worker .nw-head{margin-bottom:10px}
#sarpi-new-worker .nw-label{margin:10px 2px 6px;font-size:11px}
#sarpi-new-worker .nw-res{min-height:48px}
#sarpi-new-worker .nw-name{height:44px}
#sarpi-new-worker .nw-submit{height:auto;min-height:48px;margin-top:12px;padding:10px 12px}
#sarpi-new-worker #nw-assign{position:sticky;bottom:0;z-index:8;margin-top:12px;box-shadow:0 -8px 18px #0b0d12,0 7px 22px #0007}
#sarpi-new-worker #nw-message{padding:0 4px 4px;font-size:10px}
#sarpi-new-worker #nw-worker-photo-area{margin-top:10px!important;padding:10px!important}
#sarpi-new-worker #nw-worker-photo-preview{width:84px!important;height:106px!important}
#sarpi-new-worker #nw-ocr-review{max-height:84px!important}
#nw-camera-panel{padding:calc(env(safe-area-inset-top,0px) + 10px) 12px calc(env(safe-area-inset-bottom,0px) + 12px)!important;overflow-y:auto}
#nw-camera-panel .nw-submit{min-height:44px}
"""
if css_anchor not in s:
    raise SystemExit("Worker sheet CSS anchor missing")
s = s.replace(css_anchor, css_new, 1)

# B. A separate professional-card number is not an 18-digit national ID.
id_anchor = '<input id="nw-id-number" class="nw-name" type="text" inputmode="numeric" maxlength="24" placeholder="يُستخرج إن أمكن">'
id_replacement = id_anchor + '''
  <label class="nw-label" for="nw-card-number">رقم البطاقة المهنية</label>
  <input id="nw-card-number" class="nw-name" type="text" inputmode="numeric" maxlength="16" placeholder="رقم البطاقة إن وُجد">'''
if id_anchor not in s:
    raise SystemExit("National ID input anchor missing")
s = s.replace(id_anchor, id_replacement, 1)

# Reset the additional field on every new registration form.
reset_anchor = "$('nw-id-number').value='';$('nw-ocr-review').style.display='none';"
reset_new = "$('nw-id-number').value='';$('nw-card-number').value='';$('nw-ocr-review').style.display='none';"
if reset_anchor not in s:
    raise SystemExit("Worker form reset anchor missing")
s = s.replace(reset_anchor, reset_new, 1)

# C. Parse printed French/English card labels carefully, supporting values on
# the same line or the next OCR line. Generic N° becomes a professional card
# number, never a national identity number.
parser_pattern = r" function parseCardText\(raw\)\{.*?\n \}\n function fieldScore"
parser_replacement = r''' function parseCardText(raw){
  const lines=String(raw||'').normalize('NFKC').split(/\r?\n/)
   .map(x=>cleanLine(x).replace(/^[\s=><|:;,.]+/,'').trim()).filter(Boolean);
  const all=lines.join('\n');
  const noise=/(?:MULTICATERING|ALGERIA|CARTE|PROFESSIONNELLE|FONCTION|JARDINIER|GROUPE|SANG|NATIONALIT|REPUBLIQUE)/i;
  const nextLabel=/(?:\bpr[ée]noms?\b|\bnom\b|\bsurname\b|\bgiven\s*names?\b|\bdate\b|\bfonction\b|\bprofession\b|\bnin\b|\bnum[eé]ro\b|\bn[°ºo]\b|تاريخ|اللقب|الاسم|التعريف)/i;
  function extractValue(labelRe){
   for(let i=0;i<lines.length;i++){
    const line=lines[i],m=labelRe.exec(line);
    if(!m)continue;
    let rest=line.slice((m.index||0)+m[0].length).replace(/^[\s:：=;,.#-]+/,'').trim();
    if(rest){
     const stop=rest.search(nextLabel);
     if(stop>0)rest=rest.slice(0,stop);
     rest=rest.replace(/^[\s:：=;,.#-]+|[\s:：=;,.#-]+$/g,'').trim();
     if(rest.length>=2&&!noise.test(rest)&&/[A-Za-zÀ-ÖØ-öø-ÿ\u0600-\u06FF]{2}/.test(rest)&&!/^[0-9]/.test(rest))return rest;
    }
    for(let j=i+1;j<Math.min(lines.length,i+3);j++){
     const candidate=lines[j].trim();
     if(!candidate||noise.test(candidate)||nextLabel.test(candidate))continue;
     if(/^\d/.test(candidate)||!/[A-Za-zÀ-ÖØ-öø-ÿ\u0600-\u06FF]{2}/.test(candidate))continue;
     return candidate;
    }
   }
   return '';
  }
  const surnameRaw=extractValue(/(?:\bnom(?:\s+de\s+famille)?\b|\bsurname\b|\bfamily\s*name\b|اللقب)/i);
  const givenRaw=extractValue(/(?:\bpr[ée]noms?\b|\bgiven\s*names?\b|\bfirst\s*names?\b|الاسم)/i);
  const cleanName=v=>String(v||'').replace(/[^A-Za-zÀ-ÖØ-öø-ÿ\u0600-\u06FF\s'-]/g,' ')
    .replace(/\s+/g,' ').trim().toUpperCase();
  const surname=cleanName(surnameRaw);
  const givenNames=cleanName(givenRaw);
  const name=[givenNames,surname].filter(Boolean).join(' ').trim();

  const dateLines=lines.filter(x=>/(?:date\s*(?:de\s*)?naissance|date\s+of\s+birth|\bD[O0]B\b|تاريخ.{0,8}الميلاد)/i.test(x));
  const dateSource=normalizeDigits(dateLines.join(' '));
  const dateMatches=[];
  let dm;const dateRe=new RegExp(datePattern.source,'g');
  while((dm=dateRe.exec(dateSource))!==null){
   const value=dm[1]?dm[1].padStart(2,'0')+'/'+dm[2].padStart(2,'0')+'/'+dm[3]:dm[6].padStart(2,'0')+'/'+dm[5].padStart(2,'0')+'/'+dm[4];
   const [day,month,year]=value.split('/').map(Number),d=new Date(year,month-1,day);
   if(d.getFullYear()===year&&d.getMonth()===month-1&&d.getDate()===day&&year>=1900&&year<=new Date().getFullYear())dateMatches.push(value);
  }
  const birthDate=dateMatches[0]||'';

  const ninLines=lines.filter(x=>/(?:\bNIN\b|national\s*(?:identity|identification)\s*(?:number|no)?|num[eé]ro.{0,14}(?:identification|national)|identification.{0,12}nationale|رقم.{0,15}(?:التعريف|الوطني)|التعريف.{0,10}الوطني)/i.test(x));
  const digits=v=>normalizeDigits(v).replace(/\D/g,'');
  const nationalCandidates=nINGroups(ninLines,digits);
  const nationalId=nationalCandidates[0]||'';

  const cardLines=lines.filter(x=>/(?:\bN\s*[°ºo]|\bN[o0]\b|\bnum[eé]ro\b|\bno[.:]?\b)/i.test(x));
  let cardNumber='';
  for(const line of cardLines){
   if(/(?:NIN|national|identification|التعريف|الوطني)/i.test(line))continue;
   const m=normalizeDigits(line).match(/(?:N[°ºo]|N[O0]|No|num[eé]ro)\s*[:：#.-]?\s*(\d{3,12})/i);
   if(m){cardNumber=m[1];break}
  }
  if(!cardNumber){
   const professional=/(?:carte\s+professionnelle|professional\s+card)/i.test(all);
   if(professional){
    for(const line of lines){
     if(noise.test(line)||/(?:nom|prenom|naissance|fonction)/i.test(line))continue;
     const m=normalizeDigits(line).match(/\b(\d{4,9})\b/);
     if(m){cardNumber=m[1];break}
    }
   }
  }
  return {name,surname,givenNames,birthDate,nationalId,cardNumber};
 }
 function nINGroups(lines,digits){
  const out=[];
  for(const line of lines){
   const compact=digits(line);
   const m=compact.match(/\d{18}/);
   if(m)out.push(m[0]);
  }
  return out;
 }
 function fieldScore'''
s2, count = re.subn(parser_pattern, lambda _m: parser_replacement, s, count=1, flags=re.S)
if count != 1:
    raise SystemExit("Could not replace card text parser")

# Include professional card number in OCR quality scoring and consensus.
s = s2
s = s.replace("(d.nationalId?35:0)", "(d.nationalId?35:0)+(d.cardNumber?18:0)", 1)
s = s.replace("const best={name:'',surname:'',givenNames:'',birthDate:'',nationalId:'',cardNumber:''};", "const best={name:'',surname:'',givenNames:'',birthDate:'',nationalId:'',cardNumber:''};", 1)

# The UI should reflect the exact values found, and clear stale data first.
fill_pattern = r" function fillCardFields\(raw,confidence,verified=null\)\{.*?\n \}\n async function ensureCardOcrWorker"
fill_replacement = r''' function fillCardFields(raw,confidence,verified=null){
  const d=verified||parseCardText(raw);
  $('nw-name').value=d.name||'';
  $('nw-birth').value=d.birthDate||'';
  $('nw-id-number').value=d.nationalId||'';
  $('nw-card-number').value=d.cardNumber||'';
  $('nw-ocr-review').textContent='النص الذي قرأه الماسح للمراجعة:\n'+raw;
  $('nw-ocr-review').style.display='block';
  const found=[d.givenNames?'الاسم':null,d.surname?'اللقب':null,d.birthDate?'تاريخ الميلاد':null,
   d.nationalId?'رقم التعريف الوطني':null,d.cardNumber?'رقم البطاقة المهنية':null].filter(Boolean);
  $('nw-ocr-status').textContent=found.length
   ?'تم التعرف على: '+found.join('، ')+'. راجع الحقول وقارنها بالبطاقة قبل عرض السرير.'
   :'لم تُقرأ الحقول المطلوبة بثقة. النص الخام ظاهر للمراجعة ويمكنك تصحيح الخانات يدوياً.';
  return d;
 }
 async function ensureCardOcrWorker'''
s2,count=re.subn(fill_pattern,lambda _m:fill_replacement,s,count=1,flags=re.S)
if count!=1:
    raise SystemExit("Could not replace card field writer")
s=s2

# D. Upgrade the gallery OCR path: resize/correct contrast, read a cropped
# card with card-specific page segmentation, try four orientations, and do a
# single sparse-text retry on the strongest orientation instead of 16 passes.
ocr_pattern = r" window\.sarpiRecognizeUploadedWorkerCard=async function\(source\)\{.*?\n \};\n async function startAutomaticCardScan"
ocr_replacement = r''' window.sarpiRecognizeUploadedWorkerCard=async function(source){
  if(!source||!(source.width||source.videoWidth))throw new Error('صورة البطاقة غير صالحة.');
  const worker=await ensureCardOcrWorker(),rawW=source.width||source.videoWidth,rawH=source.height||source.videoHeight;
  const maxSide=2600,scale=Math.min(1.65,maxSide/Math.max(rawW,rawH));
  const base=document.createElement('canvas');
  base.width=Math.max(1,Math.round(rawW*scale));base.height=Math.max(1,Math.round(rawH*scale));
  const bctx=base.getContext('2d',{willReadFrequently:true});
  if(!bctx)throw new Error('تعذر تجهيز صورة البطاقة.');
  bctx.imageSmoothingEnabled=true;bctx.imageSmoothingQuality='high';
  bctx.drawImage(source,0,0,base.width,base.height);
  const pixels=bctx.getImageData(0,0,base.width,base.height),px=pixels.data;
  for(let i=0;i<px.length;i+=4){
   const lum=px[i]*.299+px[i+1]*.587+px[i+2]*.114;
   const v=Math.max(0,Math.min(255,(lum-112)*1.48+128));
   px[i]=px[i+1]=px[i+2]=v;
  }
  bctx.putImageData(pixels,0,0);
  let best={raw:'',score:-1,confidence:0,data:null,canvas:null};
  const angles=base.width>=base.height?[0,180,90,270]:[90,270,0,180];
  for(const angle of angles){
   const rotated=document.createElement('canvas');
   rotated.width=angle%180?base.height:base.width;
   rotated.height=angle%180?base.width:base.height;
   const ctx=rotated.getContext('2d');if(!ctx)continue;
   ctx.translate(rotated.width/2,rotated.height/2);
   ctx.rotate(angle*Math.PI/180);
   ctx.drawImage(base,-base.width/2,-base.height/2);
   await worker.setParameters({tessedit_pageseg_mode:'6',preserve_interword_spaces:'1',user_defined_dpi:'300'});
   const result=await worker.recognize(rotated);
   const raw=String(result?.data?.text||'').trim(),confidence=Number(result?.data?.confidence)||0;
   const d=parseCardText(raw),score=fieldScore(raw,d,confidence)+confidence*.12;
   if(raw&&score>best.score)best={raw,score,confidence,data:d,canvas:rotated};
   if(d.surname&&d.givenNames&&(d.birthDate||d.cardNumber)&&confidence>=38)break;
  }
  if(!best.raw)throw new Error('لم يتمكن الماسح من قراءة نص البطاقة. تأكد من قص البطاقة وحدها.');
  if(!best.data?.surname||!best.data?.givenNames){
   await worker.setParameters({tessedit_pageseg_mode:'11',preserve_interword_spaces:'1',user_defined_dpi:'300'});
   const retry=await worker.recognize(best.canvas);
   const raw=String(retry?.data?.text||'').trim(),confidence=Number(retry?.data?.confidence)||0,d=parseCardText(raw);
   const score=fieldScore(raw,d,confidence)+confidence*.12;
   if(raw&&score>best.score)best={raw,score,confidence,data:d,canvas:best.canvas};
  }
  fillCardFields(best.raw,best.confidence,best.data);
  return {...best.data,raw:best.raw,confidence:best.confidence};
 };
 async function startAutomaticCardScan'''
s2,count=re.subn(ocr_pattern,lambda _m:ocr_replacement,s,count=1,flags=re.S)
if count!=1:
    raise SystemExit("Could not upgrade uploaded-card OCR path")
s=s2

# V14 portrait extraction: use a detected face as a tight anchor, then a
# bounded left-side portrait slot for the known professional-card layout.
extractor_pattern = r" window\.sarpiExtractCardPortrait=async cardCanvas=>\{.*?\n \};\n window\.sarpiSetWorkerPhoto="
extractor_replacement = r''' window.sarpiExtractCardPortrait=async cardCanvas=>{
  if(!cardCanvas||!cardCanvas.width||!cardCanvas.height)throw new Error('صورة البطاقة غير صالحة.');
  const W=cardCanvas.width,H=cardCanvas.height;
  let detectorModel=null,best=null;
  try{detectorModel=await ensurePortraitDetector()}catch(error){console.warn('Face detector unavailable; using card portrait zone.',error)}
  if(detectorModel){
   for(const angle of (W>=H?[0,180,90,270]:[90,270,0,180])){
    const rotated=document.createElement('canvas');
    rotated.width=angle%180?H:W;rotated.height=angle%180?W:H;
    const rc=rotated.getContext('2d');if(!rc)continue;
    rc.translate(rotated.width/2,rotated.height/2);rc.rotate(angle*Math.PI/180);
    rc.drawImage(cardCanvas,-W/2,-H/2);
    let detections=[];
    try{detections=detectorModel.detect(rotated)?.detections||[]}catch(_){}
    for(const d of detections){
     const b=d.boundingBox||{},x=Number(b.originX),y=Number(b.originY),fw=Number(b.width),fh=Number(b.height);
     const confidence=Number(d.categories?.[0]?.score)||0;
     if(!Number.isFinite(x)||!Number.isFinite(y)||fw<7||fh<7||confidence<.22)continue;
     if(fw>rotated.width*.22||fh>rotated.height*.30)continue;
     const area=fw*fh,candidate={canvas:rotated,x,y,fw,fh,confidence,quality:confidence*100+Math.sqrt(area)*.2};
     if(!best||candidate.quality>best.quality)best=candidate;
    }
   }
  }
  const out=document.createElement('canvas');out.width=320;out.height=400;
  const ctx=out.getContext('2d');if(!ctx)throw new Error('تعذر تجهيز صورة العامل.');
  ctx.fillStyle='#f4f0e8';ctx.fillRect(0,0,320,400);
  if(best){
   const {canvas,x,y,fw,fh}=best;
   const cropW=Math.min(fw*2.75,canvas.width*.30),cropH=Math.min(fh*3.25,canvas.height*.82);
   const sx=clamp(x+fw*.5-cropW*.5,0,canvas.width-cropW);
   const sy=clamp(y-fh*.28,0,canvas.height-cropH);
   ctx.drawImage(canvas,sx,sy,cropW,cropH,0,0,320,400);
  }else{
   /* Bounded fallback for this professional-card layout: portrait at left.
      It cannot accidentally save the whole card or the desk background. */
   let portraitCard=cardCanvas;
   if(W<H){
    portraitCard=document.createElement('canvas');portraitCard.width=H;portraitCard.height=W;
    const rc=portraitCard.getContext('2d');
    if(!rc)throw new Error('تعذر تدوير البطاقة.');
    rc.translate(H/2,W/2);rc.rotate(-Math.PI/2);rc.drawImage(cardCanvas,-W/2,-H/2);
   }
   const pw=portraitCard.width,ph=portraitCard.height;
   const sx=pw*.025,sy=ph*.105,sw=pw*.295,sh=ph*.78;
   const fit=Math.min(320/sw,400/sh),dw=sw*fit,dh=sh*fit;
   ctx.drawImage(portraitCard,sx,sy,sw,sh,(320-dw)/2,(400-dh)/2,dw,dh);
  }
  let data=out.toDataURL('image/jpeg',.82);
  if(data.length>180000)data=out.toDataURL('image/jpeg',.68);
  if(data.length>220000)throw new Error('حجم الصورة الشخصية أكبر من الحد المسموح.');
  return data;
 };
 window.sarpiSetWorkerPhoto='''
s2,count=re.subn(extractor_pattern,lambda _m:extractor_replacement,s,count=1,flags=re.S)
if count!=1:
    raise SystemExit("Could not replace portrait cropper with face-anchored/bounded crop")
s=s2
if "const pw=portraitCard.width,ph=portraitCard.height" not in s or "window.sarpiSetWorkerPhoto=async(data,sourceLabel)=>" not in s:
    raise SystemExit("V14 portrait-crop validation failed")

# Append the final mobile overrides after the legacy rules so they win the CSS cascade.
worker_style=s.find('<style id="sarpi-new-worker-style">')
if worker_style<0:
    raise SystemExit("Worker registration style block missing")
style_end=s.find('</style>',worker_style)
if style_end<0:
    raise SystemExit("Worker registration style closing tag missing")
mobile_css = r"""
#sarpi-new-worker{align-items:flex-start;overflow-y:auto;overscroll-behavior:contain;-webkit-overflow-scrolling:touch;padding:calc(env(safe-area-inset-top,0px) + 8px) 10px calc(env(safe-area-inset-bottom,0px) + 12px)}
#sarpi-new-worker .nw-card{width:min(100%,430px);max-height:calc(100vh - env(safe-area-inset-top,0px) - env(safe-area-inset-bottom,0px) - 16px);overflow-y:auto;overflow-x:hidden;overscroll-behavior:contain;-webkit-overflow-scrolling:touch;padding:12px 14px calc(16px + env(safe-area-inset-bottom,0px))}
@supports(height:100dvh){#sarpi-new-worker .nw-card{max-height:calc(100dvh - env(safe-area-inset-top,0px) - env(safe-area-inset-bottom,0px) - 16px)}}
#sarpi-new-worker .nw-head{margin-bottom:10px}
#sarpi-new-worker .nw-label{margin:10px 2px 6px;font-size:11px}
#sarpi-new-worker .nw-res{min-height:48px}
#sarpi-new-worker .nw-name{height:44px}
#sarpi-new-worker .nw-submit{height:auto;min-height:46px;margin-top:10px;padding:10px 12px}
#sarpi-new-worker #nw-assign{position:sticky;bottom:0;z-index:8;margin-top:10px;box-shadow:0 -8px 18px #0b0d12,0 7px 22px #0007}
#sarpi-new-worker #nw-message{padding:0 4px 4px;font-size:10px}
#sarpi-new-worker #nw-worker-photo-area{margin-top:10px!important;padding:10px!important}
#sarpi-new-worker #nw-worker-photo-preview{width:84px!important;height:106px!important}
#sarpi-new-worker #nw-ocr-review{max-height:84px!important}
#nw-camera-panel{padding:calc(env(safe-area-inset-top,0px) + 10px) 12px calc(env(safe-area-inset-bottom,0px) + 12px)!important;overflow-y:auto}
"""
s=s[:style_end] + mobile_css + s[style_end:]

# E. Crop editor: allow the user to rotate, reposition and resize a landscape
# crop around the actual card before OCR/portrait extraction. This is vital for
# gallery photos where the card occupies only part of a larger photograph.
crop_markup = r'''
<style id="sarpi-card-cropper-v14">
#nw-card-cropper{position:fixed;inset:0;z-index:100220;display:none;align-items:flex-start;justify-content:center;overflow-y:auto;padding:calc(env(safe-area-inset-top,0px) + 10px) 12px calc(env(safe-area-inset-bottom,0px) + 12px);background:#07090e;direction:rtl;color:#f5e8c9}
#nw-card-cropper.open{display:flex}
#nw-card-cropper *{box-sizing:border-box}
#nw-card-cropper .nwc-shell{width:min(100%,520px);margin:auto;padding:14px;border:1px solid #9e7d47;border-radius:20px;background:linear-gradient(150deg,#262015,#10141b 72%);box-shadow:0 20px 70px #000b}
#nw-card-cropper .nwc-title{font-size:17px;font-weight:900;color:#f0d394;text-align:center}
#nw-card-cropper .nwc-help{font-size:11px;color:#c8b78e;line-height:1.8;text-align:center;margin:7px 0 12px}
#nw-card-cropper .nwc-stage-wrap{width:100%;display:flex;justify-content:center;overflow:hidden;border-radius:12px;background:#050608;min-height:160px}
#nw-card-cropper .nwc-stage{position:relative;flex:none;overflow:hidden;touch-action:none;user-select:none}
#nw-card-cropper #nw-crop-image{display:block;width:100%;height:100%;object-fit:fill;pointer-events:none}
#nw-card-cropper .nwc-box{position:absolute;left:5%;top:28%;width:90%;height:44%;border:2px solid #f5d68f;box-shadow:0 0 0 999px #0009;cursor:move;touch-action:none}
#nw-card-cropper .nwc-box:after{content:'اسحب الإطار حول البطاقة';position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);padding:4px 7px;border-radius:7px;background:#07090dbd;color:#ffe8b5;font-size:10px;white-space:nowrap;pointer-events:none}
#nw-card-cropper .nwc-handle{position:absolute;right:-8px;bottom:-8px;width:24px;height:24px;border:2px solid #16120b;border-radius:50%;background:#f1d08a;box-shadow:0 0 0 1px #f5d68f;touch-action:none}
#nw-card-cropper .nwc-tools{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:12px}
#nw-card-cropper button{min-height:44px;border-radius:12px;font:inherit;font-size:12px;font-weight:900}
#nw-card-cropper .nwc-quiet{border:1px solid #735c37;background:#17191e;color:#efd59d}
#nw-card-cropper .nwc-main{grid-column:1/-1;border:1px solid #e3c47e;background:linear-gradient(100deg,#a77e3d,#f0d394);color:#17120a}
#nw-card-cropper button:disabled{opacity:.5}
@media(max-height:680px){
 #nw-card-cropper .nwc-shell{padding:10px}
 #nw-card-cropper .nwc-help{margin:4px 0 8px;font-size:10px}
 #nw-card-cropper .nwc-stage-wrap{min-height:120px}
 #nw-card-cropper .nwc-tools{margin-top:8px}
 #nw-card-cropper button{min-height:40px}
}
</style>
<section id="nw-card-cropper" aria-label="قص البطاقة المهنية">
 <div class="nwc-shell">
  <div class="nwc-title">تحديد البطاقة قبل القراءة</div>
  <div class="nwc-help">دوّر الصورة حتى تصبح البطاقة أفقية، ثم اسحب الإطار الذهبي وصغّره حتى يحيط بالبطاقة وحدها دون الدفتر أو الخلفية. بعد ذلك اضغط قراءة البطاقة.</div>
  <div class="nwc-stage-wrap"><div class="nwc-stage" id="nw-crop-stage"><img id="nw-crop-image" alt="صورة البطاقة"><div class="nwc-box" id="nw-crop-box"><div class="nwc-handle" id="nw-crop-handle"></div></div></div></div>
  <div class="nwc-tools">
   <button type="button" class="nwc-quiet" id="nw-crop-rotate">تدوير 90°</button>
   <button type="button" class="nwc-quiet" id="nw-crop-reset">إعادة ضبط الإطار</button>
   <button type="button" class="nwc-quiet" id="nw-crop-cancel">إلغاء</button>
   <button type="button" class="nwc-main" id="nw-crop-read">قراءة البطاقة واستخراج الصورة</button>
  </div>
 </div>
</section>
'''
section_anchor = '</section>\n<script src="https://cdn.jsdelivr.net/npm/tesseract.js@7/dist/tesseract.min.js"></script>\n<script>\n/* SARPI-NEW-WORKER-ASSIGNMENT-V1 */'
if section_anchor not in s:
    raise SystemExit("Registration section/cropper insertion anchor missing")
s=s.replace(section_anchor,'</section>\n'+crop_markup+'\n<script src="https://cdn.jsdelivr.net/npm/tesseract.js@7/dist/tesseract.min.js"></script>\n<script>\n/* SARPI-NEW-WORKER-ASSIGNMENT-V1 */',1)

# F. Replace the gallery handler: existing profiles still accept a direct
# personal-photo upload; new workers go through the visible card crop screen.
handler_pattern = (
 r" photoInput\.addEventListener\('change',async\(\)=>\{.*?"
 r"\n \}\);\n let detector=null,detectorPromise=null;"
)
handler_replacement = r''' let sarpiCropSource=null,sarpiCropRect={x:.05,y:.28,w:.90,h:.44},sarpiCropImageUrl='';
 const cropper=$('nw-card-cropper'),cropStage=$('nw-crop-stage'),cropImage=$('nw-crop-image'),cropBox=$('nw-crop-box');
 function paintCropRect(){
  cropBox.style.left=(sarpiCropRect.x*100)+'%';cropBox.style.top=(sarpiCropRect.y*100)+'%';
  cropBox.style.width=(sarpiCropRect.w*100)+'%';cropBox.style.height=(sarpiCropRect.h*100)+'%';
 }
 function resetCropRect(){
  const ratio=cropStage.clientWidth/Math.max(1,cropStage.clientHeight);
  let w=.90,h=w*ratio/1.586;
  if(h>.82){h=.82;w=h*1.586/ratio}
  sarpiCropRect={x:(1-w)/2,y:(1-h)/2,w,h};paintCropRect();
 }
 function showCropper(canvas){
  sarpiCropSource=canvas;
  cropImage.onload=()=>{
   const ratio=canvas.width/canvas.height;
   const maxW=Math.max(240,Math.min(window.innerWidth-52,490));
   const maxH=Math.max(150,Math.min(window.innerHeight*.48,390));
   let w=maxW,h=w/ratio;if(h>maxH){h=maxH;w=h*ratio}
   cropStage.style.width=Math.round(w)+'px';cropStage.style.height=Math.round(h)+'px';
   cropImage.style.width='100%';cropImage.style.height='100%';
   requestAnimationFrame(resetCropRect);
  };
  cropImage.src=canvas.toDataURL('image/jpeg',.94);
  cropper.classList.add('open');
 }
 function rotateCropSource(){
  if(!sarpiCropSource)return;
  const src=sarpiCropSource,rot=document.createElement('canvas');
  rot.width=src.height;rot.height=src.width;
  const ctx=rot.getContext('2d');if(!ctx)return;
  ctx.translate(rot.width/2,rot.height/2);ctx.rotate(Math.PI/2);
  ctx.drawImage(src,-src.width/2,-src.height/2);
  showCropper(rot);
 }
 let cropPointer=null;
 cropBox.addEventListener('pointerdown',event=>{
  event.preventDefault();cropBox.setPointerCapture(event.pointerId);
  const stageRect=cropStage.getBoundingClientRect();
  cropPointer={id:event.pointerId,mode:event.target.closest('#nw-crop-handle')?'resize':'move',
   startX:event.clientX,startY:event.clientY,rect:{...sarpiCropRect},stageW:stageRect.width,stageH:stageRect.height};
 });
 cropBox.addEventListener('pointermove',event=>{
  if(!cropPointer||cropPointer.id!==event.pointerId)return;
  const st=cropPointer,dx=(event.clientX-st.startX)/st.stageW,dy=(event.clientY-st.startY)/st.stageH;
  if(st.mode==='move'){
   sarpiCropRect.x=Math.max(0,Math.min(1-st.rect.w,st.rect.x+dx));
   sarpiCropRect.y=Math.max(0,Math.min(1-st.rect.h,st.rect.y+dy));
  }else{
   const aspect=st.stageW/st.stageH;
   let w=Math.max(.18,Math.min(1-st.rect.x,st.rect.w+dx));
   let h=w*aspect/1.586;
   if(h>1-st.rect.y){h=1-st.rect.y;w=h*1.586/aspect}
   if(w>=.18&&h>=.12)sarpiCropRect={...st.rect,w,h};
  }
  paintCropRect();
 });
 const stopCropPointer=()=>{cropPointer=null};
 cropBox.addEventListener('pointerup',stopCropPointer);cropBox.addEventListener('pointercancel',stopCropPointer);
 $('nw-crop-rotate').addEventListener('click',rotateCropSource);
 $('nw-crop-reset').addEventListener('click',resetCropRect);
 $('nw-crop-cancel').addEventListener('click',()=>{cropper.classList.remove('open');sarpiCropSource=null});
 async function analyzeCroppedCard(){
  if(!sarpiCropSource)return;
  const readButton=$('nw-crop-read'),status=$('nw-card-photo-status');
  readButton.disabled=true;readButton.textContent='جارٍ التحليل…';
  try{
   const src=sarpiCropSource,r=sarpiCropRect;
   const sx=Math.round(src.width*r.x),sy=Math.round(src.height*r.y);
   const sw=Math.max(1,Math.round(src.width*r.w)),sh=Math.max(1,Math.round(src.height*r.h));
   const maxSide=2600,scale=Math.min(1,maxSide/Math.max(sw,sh));
   const cardCanvas=document.createElement('canvas');
   cardCanvas.width=Math.max(1,Math.round(sw*scale));cardCanvas.height=Math.max(1,Math.round(sh*scale));
   const ctx=cardCanvas.getContext('2d');
   if(!ctx)throw new Error('تعذر تجهيز قص البطاقة.');
   ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
   ctx.drawImage(src,sx,sy,sw,sh,0,0,cardCanvas.width,cardCanvas.height);
   cropper.classList.remove('open');
   window.sarpiPendingWorkerPhotoData='';
   const preview=$('nw-worker-photo-preview'),placeholder=$('nw-worker-photo-placeholder');
   if(preview){preview.removeAttribute('src');preview.style.display='none'}
   if(placeholder)placeholder.style.display='grid';
   $('nw-name').value='';$('nw-birth').value='';$('nw-id-number').value='';$('nw-card-number').value='';
   if(status)status.textContent='تم قص البطاقة وحدها. جارٍ تحسين الكتابة وقراءة الحقول…';
   const fields=await window.sarpiRecognizeUploadedWorkerCard(cardCanvas);
   if(status)status.textContent='تم تحليل البطاقة. جارٍ تحديد الصورة الشخصية المطبوعة…';
   let portrait='';
   try{portrait=await window.sarpiExtractCardPortrait(cardCanvas)}
   catch(photoError){console.warn('SARPI portrait detection:',photoError)}
   if(portrait){
    await window.sarpiCardPortraitCaptured(portrait);
   }else{
    if(status)status.textContent='تمت قراءة البطاقة، لكن لم يثبت مكان الصورة الشخصية. لم نحفظ صورة خاطئة؛ يمكنك رفع صورة العامل منفصلة.';
   }
   const hasName=Boolean(fields?.givenNames&&fields?.surname);
   const found=[fields?.givenNames?'الاسم':null,fields?.surname?'اللقب':null,fields?.birthDate?'تاريخ الميلاد':null,fields?.cardNumber?'رقم البطاقة المهنية':null,fields?.nationalId?'رقم التعريف الوطني':null,portrait?'الصورة الشخصية':null].filter(Boolean);
   $('nw-assign').style.display='';
   $('nw-assign').textContent='عرض السرير المتاح';
   if(status)status.textContent=(found.length?'اكتمل التحليل: '+found.join('، ')+'. ':'')+(portrait?'تم عزل الصورة الشخصية.':'لم يتم عزل الصورة الشخصية؛ لم نستخدم صورة البطاقة كبديل. يمكنك رفع صورة العامل منفصلة.')+' صحّح الحقول قبل التسجيل.';
   if(!hasName){
    $('nw-message').textContent='لم تُقرأ خانتا الاسم واللقب بثقة. لم يتم التسجيل. أكمل الاسم واللقب يدوياً ثم اعرض السرير.';
    $('nw-name').focus();
   }else{
    $('nw-message').textContent='البيانات والصورة جاهزة للمراجعة فقط. لن يُسجل العامل إلا بعد اختيار السرير ثم ضغط تأكيد التسجيل.';
   }
   sarpiCropSource=null;
   $('nw-assign').scrollIntoView({behavior:'smooth',block:'center'});
  }catch(error){
   if(status)status.textContent='تعذر تحليل البطاقة: '+(error?.message||'خطأ غير معروف')+'. يمكنك تعديل إطار القص وتجربة صورة أوضح.';
   cropper.classList.add('open');
  }finally{
   readButton.disabled=false;readButton.textContent='قراءة البطاقة واستخراج الصورة';
  }
 }
 $('nw-crop-read').addEventListener('click',analyzeCroppedCard);
 photoInput.addEventListener('change',async()=>{
  const file=photoInput.files&&photoInput.files[0];if(!file)return;
  const status=$('nw-card-photo-status'),button=$('nw-worker-photo-pick');
  button.disabled=true;
  try{
   if(!String(file.type||'').startsWith('image/'))throw new Error('اختر صورة صالحة للبطاقة.');
   if(window.sarpiCardPhotoEditWorkerId){
    if(status)status.textContent='جارٍ تجهيز الصورة الشخصية من الهاتف…';
    const portrait=await fileAsPortrait(file);
    await window.sarpiSetWorkerPhoto(portrait,'من الهاتف');return;
   }
   $('nw-ocr-review').style.display='none';
   const fullImage=await readUploadedCardCanvas(file);
   showCropper(fullImage);
   if(status)status.textContent='حدد البطاقة وحدها داخل الإطار الذهبي، ثم اضغط قراءة البطاقة.';
  }catch(error){
   if(status)status.textContent='تعذر فتح الصورة: '+(error?.message||'خطأ غير معروف');
  }finally{button.disabled=false;photoInput.value=''}
 });
 let detector=null,detectorPromise=null;'''
s2,count=re.subn(handler_pattern,lambda _m:handler_replacement,s,count=1,flags=re.S)
if count!=1:
    raise SystemExit("Could not replace gallery handler with card cropper flow")
s=s2

# G. Add a separate personal-photo file path for when the printed portrait is
# too tiny, blurry or not detected. This never substitutes the full card.
photo_area_anchor = '<button id="nw-worker-photo-pick" type="button" style="width:100%;margin-top:10px;padding:12px;border:1px solid #b99452;border-radius:12px;background:linear-gradient(135deg,#302616,#17191e);color:#f1d69e;font-size:13px;font-weight:900">اختيار صورة البطاقة من الهاتف</button>'
photo_area_new = photo_area_anchor + '''
   <input id="nw-worker-portrait-file" type="file" accept="image/*" style="display:none">
   <button id="nw-worker-portrait-pick" type="button" style="width:100%;margin-top:7px;padding:10px;border:1px solid #75603c;border-radius:11px;background:#181a20;color:#e8d19d;font-size:11px;font-weight:800">رفع صورة العامل منفصلة</button>'''
if photo_area_anchor not in s:
    raise SystemExit("Card upload button anchor missing")
s=s.replace(photo_area_anchor,photo_area_new,1)

# Bind the optional separate profile-photo selector in the worker photo module.
photo_bind_anchor = " const photoInput=$('nw-worker-photo-file');\n $('nw-worker-photo-pick').addEventListener('click',()=>photoInput.click());"
photo_bind_new = """ const photoInput=$('nw-worker-photo-file');
 const portraitInput=$('nw-worker-portrait-file');
 $('nw-worker-photo-pick').addEventListener('click',()=>photoInput.click());
 $('nw-worker-portrait-pick').addEventListener('click',()=>portraitInput.click());
 portraitInput.addEventListener('change',async()=>{
  const file=portraitInput.files&&portraitInput.files[0];if(!file)return;
  const button=$('nw-worker-portrait-pick'),status=$('nw-card-photo-status');
  button.disabled=true;
  try{
   const data=await fileAsPortrait(file);
   await window.sarpiCardPortraitCaptured(data);
   if(status)status.textContent='تم تجهيز صورة العامل المنفصلة. ستُحفظ عند تأكيد تسجيله.';
  }catch(error){if(status)status.textContent='تعذر تجهيز صورة العامل: '+(error?.message||'خطأ غير معروف')}
  finally{button.disabled=false;portraitInput.value=''}
 });"""
if photo_bind_anchor not in s:
    raise SystemExit("Photo picker binding anchor missing")
s=s.replace(photo_bind_anchor,photo_bind_new,1)

# H. Persist and display professional card number independently of the
# national ID number.
record_old = "nationalId:$('nw-id-number').value.trim(),residenceId:selected.residence"
record_new = "nationalId:$('nw-id-number').value.trim(),cardNumber:$('nw-card-number').value.trim(),residenceId:selected.residence"
if record_old not in s:
    raise SystemExit("Worker record national ID anchor missing")
s=s.replace(record_old,record_new,1)

meta_old = "w.birthDate||''].filter(Boolean).join(' · ');"
meta_new = "w.birthDate||'',w.cardNumber?'رقم البطاقة '+w.cardNumber:''].filter(Boolean).join(' · ');"
if meta_old in s:
    s=s.replace(meta_old,meta_new,1)

# Any manual change invalidates a previously previewed bed candidate.
input_listener_anchor = " $('nw-name').addEventListener('input',()=>{if(candidate){"
if input_listener_anchor not in s:
    raise SystemExit("Worker assignment input listener anchor missing")
# Add the additional fields to the same invalidation behavior.
listener_end = " $('nw-name').addEventListener('input',()=>{if(candidate){candidate=null;$('nw-bed-preview').style.display='none';$('nw-assign').style.display='';$('nw-assign').textContent='عرض السرير المتاح';$('nw-message').textContent='تغير الاسم. اعرض السرير من جديد.'}});"
listener_new = listener_end + """
 ['nw-birth','nw-id-number','nw-card-number'].forEach(id=>$(id).addEventListener('input',()=>{
  if(candidate){candidate=null;$('nw-bed-preview').style.display='none';$('nw-assign').style.display='';
   $('nw-assign').textContent='عرض السرير المتاح';$('nw-message').textContent='تغيرت بيانات العامل. اعرض السرير من جديد.'}
 }));"""
if listener_end in s:
    s=s.replace(listener_end,listener_new,1)
else:
    # Earlier source variants use a differently formatted name listener.
    # Preserve it and add invalidation for the additional editable fields.
    extra_listener = """
 ['nw-birth','nw-id-number','nw-card-number'].forEach(id=>{
  const field=document.getElementById(id);
  if(field)field.addEventListener('input',()=>{
   if(candidate){candidate=null;$('nw-bed-preview').style.display='none';$('nw-assign').style.display='';
    $('nw-assign').textContent='عرض السرير المتاح';$('nw-message').textContent='تغيرت بيانات العامل. اعرض السرير من جديد.'}
  });
 });
"""
    marker_at = "/* " + MARKER + " */"
    # Insert immediately before the V14 marker is added below, using the
    # stable worker-form script area rather than a brittle minified listener.
    script_tail = "p.write_text(s,encoding='utf-8')"
    if script_tail not in s:
        script_tail = "p.write_text(s, encoding='utf-8')"
    if script_tail not in s:
        raise SystemExit("Could not locate V14 script write point")
    s=s.replace(script_tail, "s=s.replace('/* SARPI-WORKER-CARD-AUTO-REGISTRATION-V12 */', '/* SARPI-WORKER-CARD-AUTO-REGISTRATION-V12 */\\n'+"+JSON.stringify(extra_listener)+",1)\n"+script_tail,1)

# Clear the extra number field when changing residences or opening the form,
# and never register a guessed value from a previous card.
if "SARPI-WORKER-CARD-AUTO-REGISTRATION-V12" not in s:
    raise SystemExit("V12 marker vanished before V14 marker insertion")
anchor="/* SARPI-WORKER-CARD-AUTO-REGISTRATION-V12 */"
s=s.replace(anchor,anchor+"\n/* "+MARKER+" */",1)

# Fail closed on the critical behavioral invariants.
if "sarpiAutoRegisterNewWorker" in s:
    raise SystemExit("Automatic worker registration remains in generated source")
if 'id="nw-card-cropper"' not in s or 'id="nw-crop-read"' not in s:
    raise SystemExit("Card crop editor was not inserted")
if "cardNumber:$('nw-card-number').value.trim()" not in s:
    raise SystemExit("Professional card number is not persisted separately")
if "function nINGroups" not in s or "const nationalCandidates=nINGroups" not in s:
    raise SystemExit("Card parser validation failed")

p.write_text(s, encoding="utf-8")
print("PASS: V14 mobile viewport fit, adjustable rotate/crop UI, enhanced card-only OCR, strict labeled field extraction, distinct professional-card number, explicit registration confirmation, and separate optional worker portrait upload.")

# V14.1 robustness refinement for label matching and crop retry.

# V14.2: replace oversized portrait crop with face-anchored crop and bounded left-card fallback; finalize CSS after legacy rules.

# Release trigger: apply V14 after the workflow has the V14 step enabled.

# V14.3 validation fix: check the actual cropper section ID.

# V14.3 retry trigger after correcting the cropper markup assertion.

# V14.4 validation fix: require the labeled national-ID candidate parser instead of rejecting it.

# V14.4 rebuild trigger after fixing the parser validation condition.

# V14.5 syntax fix: let the untouched fieldScore argument list follow its name exactly once.

# V14.5 rebuild trigger after correcting the OCR function signature.
