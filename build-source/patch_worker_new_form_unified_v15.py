from pathlib import Path
import re

p = Path("app/src/main/assets/index.html")
s = p.read_text(encoding="utf-8")
MARKER = "SARPI-WORKER-NEW-FORM-UNIFIED-SCAN-GALLERY-V15"
if MARKER in s:
    raise SystemExit("V15 is already applied")
for required in ("SARPI-WORKER-CARD-OCR-CROP-AND-MOBILE-V14",
                 "SARPI-WORKER-CARD-QUALITY-AND-MANUAL-CONFIRM-V13",
                 "SARPI-WORKER-PHONE-PHOTO-V11"):
    if required not in s:
        raise SystemExit("Missing required worker-card patch: " + required)

# 1. Replace the busy registration screen with two clear import actions,
# four requested data fields, a portrait preview, and the existing explicit
# residence/bed confirmation flow. Hidden legacy fields keep database code
# and older data compatibility intact.
start = s.find('<section id="sarpi-new-worker"')
if start < 0:
    raise SystemExit("New-worker section not found")
end = s.find("</section>", start)
if end < 0:
    raise SystemExit("New-worker section closing tag not found")
end += len("</section>")
new_section = r'''<section id="sarpi-new-worker" aria-label="عامل جديد">
 <div class="nw-card">
  <div class="nw-head">
   <div class="nw-title">عامل جديد</div>
   <button type="button" class="nw-close" id="nw-close">×</button>
  </div>
  <div class="nw-residences">
   <button type="button" class="nw-res active" data-nw-res="res1">الإقامة الأولى</button>
   <button type="button" class="nw-res" data-nw-res="res2">الإقامة الثانية</button>
  </div>
  <div class="nw-scan-actions">
   <button type="button" class="nw-submit" id="nw-scan-card"> <span>▣</span> مسح بالكاميرا</button>
   <button type="button" class="nw-gallery" id="nw-worker-photo-pick"><span>▤</span> رفع بطاقة من المعرض</button>
   <input id="nw-worker-photo-file" type="file" accept="image/*" hidden>
   <input id="nw-worker-portrait-file" type="file" accept="image/*" hidden>
   <button type="button" id="nw-worker-portrait-pick" hidden></button>
  </div>
  <div id="nw-camera-panel" class="nw-camera-panel">
   <div class="nw-camera-frame">
    <video id="nw-camera-video" autoplay playsinline muted></video>
    <div class="nw-camera-guide"></div>
   </div>
   <div id="nw-ocr-status" class="nw-message" aria-live="polite"></div>
   <div class="nw-camera-actions">
    <button type="button" id="nw-camera-retry">إعادة المسح</button>
    <button type="button" id="nw-camera-close">إغلاق الكاميرا</button>
   </div>
  </div>
  <input id="nw-name" type="hidden">
  <input id="nw-birth" type="hidden">
  <div class="nw-fields">
   <label for="nw-first-name">الاسم</label>
   <input id="nw-first-name" class="nw-name" type="text" maxlength="55" autocomplete="given-name">
   <label for="nw-surname">اللقب</label>
   <input id="nw-surname" class="nw-name" type="text" maxlength="55" autocomplete="family-name">
   <label for="nw-id-number">رقم بطاقة التعريف الوطنية</label>
   <input id="nw-id-number" class="nw-name" type="text" inputmode="numeric" maxlength="24">
   <label for="nw-card-number">رقم البطاقة المهنية (إن وجد)</label>
   <input id="nw-card-number" class="nw-name" type="text" inputmode="numeric" maxlength="16">
  </div>
  <div class="nw-photo">
   <img id="nw-worker-photo-preview" alt="الصورة الشخصية للعامل">
   <div id="nw-worker-photo-placeholder">صورة العامل</div>
   <div id="nw-card-photo-status" aria-live="polite"></div>
  </div>
  <div id="nw-ocr-review" hidden></div>
  <div id="nw-bed-preview" class="nw-result" hidden></div>
  <button type="button" class="nw-submit" id="nw-assign">عرض السرير المتاح</button>
  <div class="nw-message" id="nw-message"></div>
 </div>
</section>'''
s = s[:start] + new_section + s[end:]

# 2. Simplify the crop screen text and buttons.
s = s.replace("تحديد البطاقة قبل القراءة","قص البطاقة")
s = s.replace("دوّر الصورة حتى تصبح البطاقة أفقية، ثم اسحب الإطار الذهبي وصغّره حتى يحيط بالبطاقة وحدها دون الدفتر أو الخلفية. بعد ذلك اضغط قراءة البطاقة.",
              "ضع الإطار حول البطاقة وحدها.")
s = s.replace("اسحب الإطار حول البطاقة","البطاقة")
s = s.replace("تدوير 90°","تدوير")
s = s.replace("قراءة البطاقة واستخراج الصورة","تحليل البطاقة")

# 3. Add a clean phone-sized layout after the existing new-worker style rules.
style_at = s.find('<style id="sarpi-new-worker-style">')
if style_at < 0:
    raise SystemExit("New-worker style tag missing")
style_end = s.find("</style>", style_at)
if style_end < 0:
    raise SystemExit("New-worker style close missing")
compact_css = r"""
#sarpi-new-worker{align-items:flex-start;justify-content:center;overflow-y:auto;overscroll-behavior:contain;-webkit-overflow-scrolling:touch;padding:calc(env(safe-area-inset-top,0px) + 7px) 9px calc(env(safe-area-inset-bottom,0px) + 9px)}
#sarpi-new-worker .nw-card{width:min(100%,420px);max-height:calc(100dvh - env(safe-area-inset-top,0px) - env(safe-area-inset-bottom,0px) - 14px);overflow-y:auto;overflow-x:hidden;padding:12px 13px calc(13px + env(safe-area-inset-bottom,0px));margin:auto}
#sarpi-new-worker .nw-head{margin-bottom:10px}
#sarpi-new-worker .nw-title{font-size:17px}
#sarpi-new-worker .nw-residences{display:grid;grid-template-columns:1fr 1fr;gap:7px;margin-bottom:10px}
#sarpi-new-worker .nw-res{min-height:42px;font-size:11px}
#sarpi-new-worker .nw-scan-actions{display:grid;grid-template-columns:1fr 1fr;gap:7px;margin:8px 0 12px}
#sarpi-new-worker .nw-scan-actions button{min-height:46px;margin:0!important;padding:8px 6px;font-size:12px;border-radius:12px}
#sarpi-new-worker .nw-gallery{border:1px solid #8d7042;background:#1a1b20;color:#f0d59d;font-weight:900}
#sarpi-new-worker .nw-fields{display:grid;gap:5px}
#sarpi-new-worker .nw-fields label{display:block;margin:5px 2px 0;color:#d7c49a;font-size:11px;font-weight:800}
#sarpi-new-worker .nw-fields .nw-name{height:39px;font-size:13px}
#sarpi-new-worker .nw-photo{display:flex;align-items:center;gap:10px;margin-top:10px;padding:8px 10px;border:1px solid #665333;border-radius:12px;background:#111319;min-height:72px}
#sarpi-new-worker #nw-worker-photo-preview{display:none;width:48px;height:58px;object-fit:cover;border:1px solid #d0ad67;border-radius:8px}
#sarpi-new-worker #nw-worker-photo-placeholder{display:grid;place-items:center;width:48px;height:58px;border:1px dashed #8e7040;border-radius:8px;color:#bda16b;font-size:10px;text-align:center}
#sarpi-new-worker #nw-card-photo-status{flex:1;color:#bfae88;font-size:10px;line-height:1.4}
#sarpi-new-worker #nw-assign{position:sticky;bottom:0;z-index:9;min-height:44px;height:auto;margin-top:10px;padding:9px 10px;box-shadow:0 -7px 16px #080a0f,0 6px 18px #0008}
#sarpi-new-worker #nw-message{min-height:0;margin-top:6px;font-size:10px}
#sarpi-new-worker #nw-bed-preview{margin-top:9px;padding:10px}
#nw-camera-panel{display:none;position:fixed;inset:0;z-index:100000;background:#07090d;padding:calc(env(safe-area-inset-top,0px) + 9px) 12px calc(env(safe-area-inset-bottom,0px) + 10px);align-items:center;justify-content:center;flex-direction:column;gap:9px;overflow:auto}
#nw-camera-panel .nw-camera-frame{position:relative;width:min(calc(100vw - 28px),440px);aspect-ratio:1.586/1;max-height:52dvh;border:1px solid #b28d4d;border-radius:15px;background:#030406;overflow:hidden}
#nw-camera-panel video{width:100%;height:100%;object-fit:cover}
#nw-camera-panel .nw-camera-guide{position:absolute;inset:3%;border:2px solid #e6c77e;border-radius:10px;pointer-events:none}
#nw-camera-panel .nw-camera-actions{display:grid;grid-template-columns:1fr 1fr;gap:8px;width:min(calc(100vw - 28px),440px)}
#nw-camera-panel .nw-camera-actions button{min-height:42px;border:1px solid #876a3f;border-radius:11px;background:#1a1c21;color:#efd7a1;font-weight:800}
#nw-card-cropper{padding:calc(env(safe-area-inset-top,0px) + 7px) 9px calc(env(safe-area-inset-bottom,0px) + 9px)}
#nw-card-cropper .nwc-shell{padding:10px}
#nw-card-cropper .nwc-help{margin:3px 0 8px;font-size:10px}
#nw-card-cropper .nwc-tools{margin-top:8px}
#nw-card-cropper button{min-height:40px}
"""
s = s[:style_end] + compact_css + s[style_end:]

# 4. Reset the new visible fields and suppress the legacy explanatory copy.
open_anchor = "$('nw-name').value='';$('nw-birth').value='';$('nw-id-number').value='';$('nw-card-number').value='';"
if open_anchor not in s:
    raise SystemExit("Worker reset fields anchor missing")
s = s.replace(open_anchor,
              "$('nw-name').value='';$('nw-birth').value='';$('nw-id-number').value='';$('nw-card-number').value='';$('nw-first-name').value='';$('nw-surname').value='';",
              1)
s = s.replace("$('nw-message').textContent='سيبحث داخل الإقامة المختارة. لا يُحفظ العامل ولا يُخصّص السرير إلا بعد ضغطك على زر «تأكيد تسجيل العامل وإسناد السرير».';",
              "$('nw-message').textContent='';",1)

# 5. Use a stricter label-based parser for multilingual Algerian/Francophone
# cards. Keep professional card number separate from the 18-digit NIN.
parser_pattern = r" function parseCardText\(raw\)\{.*?\n \}\n function nINGroups"
parser_replacement = r''' function parseCardText(raw){
  const lines=String(raw||'').normalize('NFKC').split(/\r?\n/)
   .map(x=>cleanLine(x).replace(/^[\s=><|:;,.]+/,'').trim()).filter(Boolean);
  const all=lines.join('\n');
  const noise=/(?:MULTICATERING|ALGERIA|CARTE|PROFESSIONNELLE|FONCTION|JARDINIER|GROUPE|SANG|NATIONALIT|REPUBLIQUE|PROFESSION)/i;
  const letters=/[A-Za-zÀ-ÖØ-öø-ÿ\u0600-\u06FF]{2}/;
  const tidy=v=>String(v||'').replace(/^[\s:：=;,.#-]+|[\s:：=;,.#-]+$/g,'')
   .replace(/[^A-Za-zÀ-ÖØ-öø-ÿ\u0600-\u06FF\s'-]/g,' ').replace(/\s+/g,' ').trim().toUpperCase();
  function valueFor(labels){
   for(let i=0;i<lines.length;i++){
    const line=lines[i];
    const re=new RegExp('^\\s*(?:'+labels+')\\s*[:：=;.-]?\\s*(.*)$','i');
    const m=line.match(re);
    if(!m)continue;
    let value=tidy(m[1]);
    if(value&&letters.test(value)&&!noise.test(value))return value;
    for(let j=i+1;j<Math.min(lines.length,i+3);j++){
     const next=lines[j];
     if(!next||noise.test(next)||/^(?:date|fonction|carte|nom|pr[ée]noms?|n[°ºo]|nin)\b/i.test(next))continue;
     const candidate=tidy(next);
     if(letters.test(candidate)&&!noise.test(candidate)&&!/\d{3,}/.test(candidate))return candidate;
    }
   }
   return '';
  }
  const surname=valueFor('nom|surname|last\\s*name|family\\s*name|اللقب');
  const givenNames=valueFor('pr[ée]noms?|given\\s*names?|first\\s*names?|forenames?|الاسم');
  const name=[givenNames,surname].filter(Boolean).join(' ').trim();

  const digits=v=>normalizeDigits(v).replace(/[^0-9]/g,'');
  let nationalId='';
  const ninLabel=/(?:\bNIN\b|national\s*(?:identity|identification)\s*(?:number|no)?|num[eé]ro.{0,18}(?:identification|national)|identification.{0,16}nationale|رقم.{0,18}(?:التعريف|الهوية|الوطني)|التعريف.{0,12}الوطني)/i;
  for(let i=0;i<lines.length&&!nationalId;i++){
   if(ninLabel.test(lines[i])){
    for(let j=i;j<Math.min(lines.length,i+2);j++){
     const compact=digits(lines[j]);
     const m=compact.match(/\d{18}/);
     if(m){nationalId=m[0];break}
    }
   }
  }
  if(!nationalId){
   for(const line of lines){
    const compact=digits(line);
    if(compact.length===18){nationalId=compact;break}
   }
  }

  let cardNumber='';
  const professional=/carte\s+professionnelle|professional\s+card|MULTICATERING/i.test(all);
  if(professional){
   for(const line of lines){
    const normalized=normalizeDigits(line);
    const m=normalized.match(/(?:N\s*[°ºo]|N[o0]|No|num[eé]ro)\s*[:：#.-]?\s*(\d{4,9})(?!\d)/i);
    if(m){cardNumber=m[1];break}
   }
  }
  return {name,surname,givenNames,birthDate:'',nationalId,cardNumber};
 }
 function nINGroups'''
s2,count=re.subn(parser_pattern,lambda _m:parser_replacement,s,count=1,flags=re.S)
if count!=1:
    raise SystemExit("Could not install the V15 card parser")
s=s2

# 6. Rewire field population: visible first-name/surname inputs are independent;
# the hidden combined name remains the single canonical worker display name.
fill_pattern = r" function fillCardFields\(raw,confidence,verified=null\)\{.*?\n \}\n async function ensureCardOcrWorker"
fill_replacement = r''' function syncWorkerName(){
  const given=$('nw-first-name').value.trim(),surname=$('nw-surname').value.trim();
  $('nw-name').value=[given,surname].filter(Boolean).join(' ').trim();
 }
 function invalidateBedCandidate(){
  if(candidate){candidate=null;$('nw-bed-preview').style.display='none';$('nw-assign').style.display='';
   $('nw-assign').textContent='عرض السرير المتاح';$('nw-message').textContent=''}
 }
 function fillCardFields(raw,confidence,verified=null){
  const d=verified||parseCardText(raw);
  $('nw-first-name').value=d.givenNames||'';
  $('nw-surname').value=d.surname||'';
  syncWorkerName();
  $('nw-birth').value=d.birthDate||'';
  $('nw-id-number').value=d.nationalId||'';
  $('nw-card-number').value=d.cardNumber||'';
  $('nw-ocr-review').textContent=raw;
  $('nw-ocr-review').style.display='none';
  const found=[d.givenNames?'الاسم':null,d.surname?'اللقب':null,
   d.nationalId?'رقم التعريف':null,d.cardNumber?'رقم مهني':null].filter(Boolean);
  $('nw-card-photo-status').textContent=found.join(' · ');
  invalidateBedCandidate();
  return d;
 }
 async function ensureCardOcrWorker'''
s2,count=re.subn(fill_pattern,lambda _m:fill_replacement,s,count=1,flags=re.S)
if count!=1:
    raise SystemExit("Could not replace V15 field population handler")
s=s2

# 7. Ensure consensus carries every relevant field from OCR passes.
cons_pattern = r" function consensus\(results\)\{.*?\n \}\n window\.sarpiRecognizeUploadedWorkerCard="
cons_replacement = r''' function consensus(results){
  const best={name:'',surname:'',givenNames:'',birthDate:'',nationalId:'',cardNumber:''};
  let bestScore=-1;
  for(const r of results){
   const d=parseCardText(r.raw);
   const score=fieldScore(r.raw,d,r.confidence||r.score);
   if(score>bestScore){bestScore=score;Object.assign(best,d)}
  }
  best.name=[best.givenNames,best.surname].filter(Boolean).join(' ').trim();
  return best;
 }
 window.sarpiRecognizeUploadedWorkerCard='''
s2,count=re.subn(cons_pattern,lambda _m:cons_replacement,s,count=1,flags=re.S)
if count!=1:
    raise SystemExit("Could not replace OCR consensus")
s=s2

# 8. One analysis path for camera and gallery. It performs three targeted
# OCR reads: complete card, text side, and enhanced text side. The professional
# number is not treated as a national ID; the portrait is extracted separately.
unified = r''' window.sarpiAnalyzeWorkerCard=async function(cardCanvas,sourceLabel){
  if(!cardCanvas||!cardCanvas.width||!cardCanvas.height)throw new Error('صورة البطاقة غير صالحة.');
  const worker=await ensureCardOcrWorker();
  const W=cardCanvas.width,H=cardCanvas.height;
  let card=cardCanvas;
  if(W<H){
   const rotated=document.createElement('canvas');rotated.width=H;rotated.height=W;
   const rc=rotated.getContext('2d');rc.translate(H/2,W/2);rc.rotate(-Math.PI/2);rc.drawImage(cardCanvas,-W/2,-H/2);card=rotated;
  }
  const jobs=[];
  function makeVariant(source,contrast,threshold){
   const c=document.createElement('canvas');c.width=source.width;c.height=source.height;
   const x=c.getContext('2d',{willReadFrequently:true});if(!x)throw new Error('تعذر تجهيز صورة البطاقة.');
   x.filter='grayscale(1) contrast('+contrast+') brightness(1.08)';
   x.drawImage(source,0,0,c.width,c.height);x.filter='none';
   if(threshold){
    const im=x.getImageData(0,0,c.width,c.height),px=im.data;
    for(let i=0;i<px.length;i+=4){const v=(px[i]*.299+px[i+1]*.587+px[i+2]*.114)>158?255:0;px[i]=px[i+1]=px[i+2]=v}
    x.putImageData(im,0,0);
   }
   return c;
  }
  const upscale=source=>{
   const scale=Math.min(2.0,2600/Math.max(source.width,source.height));
   const c=document.createElement('canvas');c.width=Math.round(source.width*scale);c.height=Math.round(source.height*scale);
   const x=c.getContext('2d');x.imageSmoothingEnabled=true;x.imageSmoothingQuality='high';x.drawImage(source,0,0,c.width,c.height);return c;
  };
  const full=upscale(card);
  const textRegion=document.createElement('canvas');
  textRegion.width=Math.round(full.width*.74);textRegion.height=Math.round(full.height*.88);
  const tc=textRegion.getContext('2d');tc.drawImage(full,Math.round(full.width*.25),Math.round(full.height*.06),textRegion.width,textRegion.height,0,0,textRegion.width,textRegion.height);
  jobs.push({image:makeVariant(full,1.45,false),psm:'6'});
  jobs.push({image:makeVariant(upscale(textRegion),1.55,false),psm:'6'});
  jobs.push({image:makeVariant(upscale(textRegion),1.85,true),psm:'11'});
  const results=[];
  for(const job of jobs){
   await worker.setParameters({tessedit_pageseg_mode:job.psm,preserve_interword_spaces:'1',user_defined_dpi:'300'});
   const result=await worker.recognize(job.image);
   const raw=String(result?.data?.text||'').trim();
   if(raw)results.push({raw,confidence:Number(result?.data?.confidence)||0});
  }
  if(!results.length)throw new Error('لم تُقرأ أي كتابة من البطاقة.');
  const scored=results.map(r=>({ ...r,data:parseCardText(r.raw)}))
   .sort((a,b)=>fieldScore(b.raw,b.data,b.confidence)-fieldScore(a.raw,a.data,a.confidence));
  const best=scored[0],merged=consensus(results);
  const data={
   givenNames:merged.givenNames||best.data.givenNames||'',
   surname:merged.surname||best.data.surname||'',
   name:[merged.givenNames||best.data.givenNames,merged.surname||best.data.surname].filter(Boolean).join(' ').trim(),
   nationalId:merged.nationalId||best.data.nationalId||'',
   cardNumber:merged.cardNumber||best.data.cardNumber||'',
   birthDate:''
  };
  fillCardFields(best.raw,best.confidence,data);
  let portrait='';
  try{portrait=await window.sarpiExtractCardPortrait(card)}
  catch(error){console.warn('SARPI worker portrait extraction:',error)}
  if(portrait){
   await window.sarpiCardPortraitCaptured(portrait);
   $('nw-card-photo-status').textContent += ( $('nw-card-photo-status').textContent ? ' · ' : '' )+'الصورة جاهزة';
  }else{
   $('nw-card-photo-status').textContent += ( $('nw-card-photo-status').textContent ? ' · ' : '' )+'لم تُحدد الصورة؛ ارفع صورة العامل منفصلة';
  }
  syncWorkerName();
  if(!data.givenNames||!data.surname){
   $('nw-message').textContent='راجع الاسم واللقب وصحّحهما قبل اختيار السرير.';
  }else{
   $('nw-message').textContent='';
  }
  return {...data,portrait,raw:best.raw};
 };
 window.sarpiRecognizeUploadedWorkerCard=async source=>window.sarpiAnalyzeWorkerCard(source,'gallery');
'''
cam_anchor = " async function startAutomaticCardScan(){"
if cam_anchor not in s:
    raise SystemExit("Camera scan function anchor missing")
if "window.sarpiAnalyzeWorkerCard=async function" in s:
    raise SystemExit("Unified V15 card analyzer already exists")
s=s.replace(cam_anchor,unified+cam_anchor,1)

# 9. The rear-camera and gallery flows now both call the same analyzer.
camera_old_start = "   $('nw-ocr-status').textContent='تم تصوير البطاقة وإغلاق الكاميرا. جارٍ استخراج الصورة الشخصية المطبوعة عليها…';"
camera_old_end = "   stopCardCamera(false);\n  }catch(err){"
ci=s.find(camera_old_start)
ce=s.find(camera_old_end,ci)
if ci<0 or ce<0:
    raise SystemExit("Camera post-capture processing block missing")
camera_new = r'''   cameraPanel.style.display='none';
   const cardCanvas=document.createElement('canvas');
   cardCanvas.width=capturedCrop.sw;cardCanvas.height=capturedCrop.sh;
   const cardCtx=cardCanvas.getContext('2d');
   if(!cardCtx)throw new Error('تعذر تجهيز البطاقة.');
   cardCtx.drawImage(captured,capturedCrop.sx,capturedCrop.sy,capturedCrop.sw,capturedCrop.sh,0,0,cardCanvas.width,cardCanvas.height);
   $('nw-ocr-status').textContent='جارٍ تحليل البطاقة…';
   await window.sarpiAnalyzeWorkerCard(cardCanvas,'camera');
   stopCardCamera(true);
'''
s=s[:ci]+camera_new+s[ce+len("   stopCardCamera(false);\n"):]
# Close camera overlay after any failure too.
s=s.replace("   stopCardCamera(false);\n  }finally{\n   scanButton.disabled=false;",
            "   stopCardCamera(true);\n  }finally{\n   scanButton.disabled=false;",1)

# 10. Gallery crop and camera are the same analysis, and the user sees only
# concise progress rather than verbose help text.
gallery_pattern = r" async function analyzeCroppedCard\(\)\{.*?\n \}\n \$\('nw-crop-read'\)\.addEventListener"
gallery_replacement = r''' async function analyzeCroppedCard(){
  if(!sarpiCropSource)return;
  const readButton=$('nw-crop-read');
  readButton.disabled=true;readButton.textContent='جارٍ التحليل…';
  try{
   const src=sarpiCropSource,r=sarpiCropRect;
   const sx=Math.round(src.width*r.x),sy=Math.round(src.height*r.y);
   const sw=Math.max(1,Math.round(src.width*r.w)),sh=Math.max(1,Math.round(src.height*r.h));
   const scale=Math.min(1.5,2600/Math.max(sw,sh));
   const cardCanvas=document.createElement('canvas');
   cardCanvas.width=Math.max(1,Math.round(sw*scale));cardCanvas.height=Math.max(1,Math.round(sh*scale));
   const ctx=cardCanvas.getContext('2d');
   if(!ctx)throw new Error('تعذر قص البطاقة.');
   ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
   ctx.drawImage(src,sx,sy,sw,sh,0,0,cardCanvas.width,cardCanvas.height);
   cropper.classList.remove('open');
   window.sarpiPendingWorkerPhotoData='';
   const preview=$('nw-worker-photo-preview'),placeholder=$('nw-worker-photo-placeholder');
   if(preview){preview.removeAttribute('src');preview.style.display='none'}
   if(placeholder)placeholder.style.display='grid';
   $('nw-first-name').value='';$('nw-surname').value='';$('nw-name').value='';
   $('nw-id-number').value='';$('nw-card-number').value='';
   $('nw-card-photo-status').textContent='جارٍ تحليل البطاقة…';
   await window.sarpiAnalyzeWorkerCard(cardCanvas,'gallery');
   sarpiCropSource=null;
   $('nw-assign').scrollIntoView({behavior:'smooth',block:'center'});
  }catch(error){
   $('nw-card-photo-status').textContent='تعذر تحليل البطاقة: '+(error?.message||'خطأ');
   cropper.classList.add('open');
  }finally{
   readButton.disabled=false;readButton.textContent='تحليل البطاقة';
  }
 }
 $('nw-crop-read').addEventListener'''
s2,count=re.subn(gallery_pattern,lambda _m:gallery_replacement,s,count=1,flags=re.S)
if count!=1:
    raise SystemExit("Could not unify gallery analyzer call")
s=s2

# 11. A printed portrait is usually on the left of this professional-card
# layout. Detect its face in an enlarged left strip, then crop tightly around
# the face and shoulders. If no face is detected, only use the small portrait
# slot; never crop the card's center or its text.
extract_pattern = r" window\.sarpiExtractCardPortrait=async cardCanvas=>\{.*?\n \};\n window\.sarpiSetWorkerPhoto="
extract_replacement = r''' window.sarpiExtractCardPortrait=async cardCanvas=>{
  if(!cardCanvas||!cardCanvas.width||!cardCanvas.height)throw new Error('صورة البطاقة غير صالحة.');
  const W=cardCanvas.width,H=cardCanvas.height;
  let card=cardCanvas;
  if(W<H){
   card=document.createElement('canvas');card.width=H;card.height=W;
   const rc=card.getContext('2d');rc.translate(H/2,W/2);rc.rotate(-Math.PI/2);rc.drawImage(cardCanvas,-W/2,-H/2);
  }
  const cw=card.width,ch=card.height;
  /* Search only the portrait column, excluding card text by design. */
  const roi={x:Math.round(cw*.015),y:Math.round(ch*.10),w:Math.round(cw*.285),h:Math.round(ch*.82)};
  const region=document.createElement('canvas');region.width=roi.w;region.height=roi.h;
  const rc=region.getContext('2d');rc.drawImage(card,roi.x,roi.y,roi.w,roi.h,0,0,roi.w,roi.h);
  let chosen=null;
  try{
   const model=await ensurePortraitDetector();
   const scale=Math.min(4,1400/Math.max(region.width,region.height));
   const enlarged=document.createElement('canvas');enlarged.width=Math.round(region.width*scale);enlarged.height=Math.round(region.height*scale);
   const ec=enlarged.getContext('2d');ec.imageSmoothingEnabled=true;ec.imageSmoothingQuality='high';ec.drawImage(region,0,0,enlarged.width,enlarged.height);
   const detections=model.detect(enlarged)?.detections||[];
   for(const d of detections){
    const b=d.boundingBox||{},x=Number(b.originX)/scale,y=Number(b.originY)/scale,w=Number(b.width)/scale,h=Number(b.height)/scale;
    const confidence=Number(d.categories?.[0]?.score)||0;
    if(confidence<.16||w<3||h<4||w>region.width*.72||h>region.height*.55)continue;
    const score=confidence*100+Math.sqrt(w*h);
    if(!chosen||score>chosen.score)chosen={x,y,w,h,score};
   }
  }catch(error){console.warn('Face detector unavailable; using portrait column crop.',error)}
  const out=document.createElement('canvas');out.width=320;out.height=400;
  const ctx=out.getContext('2d');if(!ctx)throw new Error('تعذر تجهيز صورة العامل.');
  if(chosen){
   const cropW=Math.min(region.width*.92,chosen.w*2.25);
   const cropH=Math.min(region.height*.96,chosen.h*2.85);
   const sx=clamp(chosen.x+chosen.w/2-cropW/2,0,region.width-cropW);
   const sy=clamp(chosen.y-chosen.h*.30,0,region.height-cropH);
   ctx.drawImage(region,sx,sy,cropW,cropH,0,0,320,400);
  }else{
   /* Tight portrait slot for the known left-photo professional card format. */
   const sx=Math.round(cw*.025),sy=Math.round(ch*.14),sw=Math.round(cw*.225),sh=Math.round(ch*.72);
   ctx.drawImage(card,sx,sy,sw,sh,0,0,320,400);
  }
  let data=out.toDataURL('image/jpeg',.84);
  if(data.length>190000)data=out.toDataURL('image/jpeg',.70);
  if(data.length>220000)throw new Error('تعذر ضغط صورة العامل.');
  return data;
 };
 window.sarpiSetWorkerPhoto='''
s2,count=re.subn(extract_pattern,lambda _m:extract_replacement,s,count=1,flags=re.S)
if count!=1:
    raise SystemExit("Could not replace worker portrait extraction")
s=s2

# 12. Keep the photo save handler, simplify the status, and hide the legacy
# separate-photo control from the new-worker registration view.
s=s.replace("if(status)status.textContent='تم تجهيز الصورة الشخصية '+sourceLabel+'. ستُحفظ عند تأكيد تسجيل العامل.';",
            "if(status)status.textContent='الصورة جاهزة';",1)
s=s.replace("if(status)status.textContent='تم تحديث الصورة الشخصية '+sourceLabel+' وحفظها في ملف العامل.';",
            "if(status)status.textContent='تم تحديث الصورة';",1)

# 13. Sync visible first/last name into the single canonical name used by the
# room bed allocator. Changing any data invalidates a displayed bed candidate.
old_listener = " $('nw-name').addEventListener('input',()=>{if(candidate){candidate=null;$('nw-bed-preview').style.display='none';$('nw-assign').style.display='';$('nw-assign').textContent='عرض السرير المتاح';$('nw-message').textContent='تغير الاسم. اعرض السرير من جديد.'}});"
if old_listener not in s:
    marker='/* SARPI-WORKER-CARD-OCR-CROP-AND-MOBILE-V14 */'
    if marker not in s:
        raise SystemExit("V14 marker missing for listener fallback")
    fallback = """ ['nw-first-name','nw-surname'].forEach(id=>{
  const field=$(id);
  if(field)field.addEventListener('input',()=>{syncWorkerName();invalidateBedCandidate()});
 });
 $('nw-name').addEventListener('input',()=>invalidateBedCandidate());
 """
    s=s.replace(marker,fallback+marker,1)
new_listener = r''' ['nw-first-name','nw-surname'].forEach(id=>$(id).addEventListener('input',()=>{
  syncWorkerName();invalidateBedCandidate();
 }));
 $('nw-name').addEventListener('input',()=>invalidateBedCandidate());'''
s=s.replace(old_listener,new_listener,1)

# 14. Preserve first name and surname as separate worker properties in addition
# to the combined name already used for room occupancy.
record_old = "const workerRecord={id:'worker-'+Date.now(),name,birthDate:$('nw-birth').value.trim(),nationalId:"
record_new = "const workerRecord={id:'worker-'+Date.now(),name,firstName:$('nw-first-name').value.trim(),surname:$('nw-surname').value.trim(),birthDate:$('nw-birth').value.trim(),nationalId:"
if record_old not in s:
    raise SystemExit("Worker record creation shape not found")
s=s.replace(record_old,record_new,1)

# Make sure selecting a different residence or reopening the form resets the
# newly separated names as well.
s=s.replace("$('nw-name').value='';$('nw-birth').value='';$('nw-id-number').value='';$('nw-card-number').value='';",
            "$('nw-name').value='';$('nw-birth').value='';$('nw-id-number').value='';$('nw-card-number').value='';$('nw-first-name').value='';$('nw-surname').value='';",1)

# 15. Correct camera guide geometry so the capture crop matches the visible
# landscape card rectangle on both portrait and landscape camera sensors.
camera_crop_pattern = r" function cardGuideCrop\(source=video\)\{.*?\n \}\n function prepareCardFrame"
camera_crop_replacement = r''' function cardGuideCrop(source=video){
  const w=source.videoWidth||source.width,h=source.videoHeight||source.height;
  if(!w||!h)return null;
  const aspect=w/h,frame=video.parentElement;
  if(frame){
   const maxHeight=Math.min(360,Math.max(170,Math.round(window.innerHeight*.42)));
   const maxWidth=Math.max(220,window.innerWidth-28);
   const frameWidth=Math.min(Math.round(maxHeight*aspect),maxWidth);
   const frameHeight=Math.round(frameWidth/aspect);
   frame.style.width=frameWidth+'px';frame.style.height=frameHeight+'px';
   frame.style.aspectRatio=w+' / '+h;frame.style.maxWidth='calc(100vw - 28px)';
   frame.style.maxHeight='52dvh';frame.style.marginInline='auto';
   video.style.width='100%';video.style.height='100%';video.style.objectFit='cover';video.style.transform='none';
   const guide=frame.children[1];
   if(guide){
    const gw=Math.min(90,90*1.586/aspect),gh=Math.min(90,90*aspect/1.586);
    guide.style.width=gw+'%';guide.style.height=gh+'%';
    guide.style.left=((100-gw)/2)+'%';guide.style.top=((100-gh)/2)+'%';
   }
  }
  const gw=Math.min(.90,.90*1.586/aspect),gh=Math.min(.90,.90*aspect/1.586);
  return {sx:Math.round(w*(1-gw)/2),sy:Math.round(h*(1-gh)/2),
   sw:Math.round(w*gw),sh:Math.round(h*gh)};
 }
 function prepareCardFrame'''
s2,count=re.subn(camera_crop_pattern,lambda _m:camera_crop_replacement,s,count=1,flags=re.S)
if count!=1:
    raise SystemExit("Could not set camera guide to exact card aspect ratio")
s=s2

# Short camera status text; no instructional paragraphs in the main form.
s=s.replace("_ps.textContent='عند اختيار صورة البطاقة، ستُقرأ البيانات وتُستخرج الصورة الشخصية ويُحفظ ملف العامل تلقائياً.';",
            "_ps.textContent='';",1)
s=s.replace("$('nw-name').focus()}","$('nw-first-name').focus()}",1)
s=s.replace("'جارٍ تجهيز محرك القراءة قبل تشغيل الكاميرا…'","'جارٍ تجهيز الماسح…'",1)
s=s.replace("'تم تجهيز الماسح. تُفتح الكاميرا الآن وتلتقط البطاقة تلقائياً عند وضوحها وثباتها…'","'وجّه البطاقة داخل الإطار…'",1)
s=s.replace("'ضع البطاقة المهنية كاملة داخل الإطار الذهبي، بحيث تظهر الصورة الشخصية والبيانات كلها. سيُلتقط التصوير تلقائياً عند وضوح البطاقة.'","'ضع البطاقة كاملة داخل الإطار.'",1)
s=s.replace("'تم رصد البطاقة. ثبّت الهاتف لحظة واحدة وسيتم التصوير تلقائياً…'","'تم رصد البطاقة…'",1)
s=s.replace("'ضع البطاقة داخل الإطار الذهبي، وتجنب الانعكاس حتى تظهر الصورة والكتابة بوضوح…'","'ثبّت البطاقة داخل الإطار.'",1)
s=s.replace("Date.now()-detectionStarted>6500","Date.now()-detectionStarted>3200",1)

# Keep the old exported gallery method as an alias to the unified OCR path.
if "window.sarpiRecognizeUploadedWorkerCard=async source=>window.sarpiAnalyzeWorkerCard(source,'gallery');" not in s:
    camera_anchor=" async function startAutomaticCardScan(){"
    if camera_anchor not in s:
        raise SystemExit("Unified OCR alias insertion point missing")
    s=s.replace(camera_anchor,
     " window.sarpiRecognizeUploadedWorkerCard=async source=>window.sarpiAnalyzeWorkerCard(source,'gallery');\n"+camera_anchor,1)

# Avoid leaving a camera or crop overlay open when the form is closed.
s=s.replace("function close(){panel.classList.remove('open')}",
 "function close(){stopCardCamera(true);const crop=document.getElementById('nw-card-cropper');if(crop)crop.classList.remove('open');panel.classList.remove('open')}",1)

# V15 marker and fail-closed structural checks.
marker_anchor = "/* SARPI-WORKER-CARD-OCR-CROP-AND-MOBILE-V14 */"
if marker_anchor not in s:
    raise SystemExit("V14 marker not found")
s=s.replace(marker_anchor,marker_anchor+"\n/* "+MARKER+" */",1)
checks = [
 'id="nw-first-name"', 'id="nw-surname"', 'id="nw-id-number"', 'id="nw-card-number"',
 'id="nw-scan-card"', 'id="nw-worker-photo-pick"', 'window.sarpiAnalyzeWorkerCard=async function',
 'function syncWorkerName()', 'firstName:', 'surname:',
]
missing=[x for x in checks if x not in s]
if missing:
    raise SystemExit("V15 required form/analyzer pieces missing: "+repr(missing))
if "sarpiAutoRegisterNewWorker" in s:
    raise SystemExit("Automatic worker registration must remain disabled")
if 'window.sarpiCardPortraitCaptured(portrait)' not in s:
    raise SystemExit("Worker portrait persistence call missing")

p.write_text(s, encoding="utf-8")
print("PASS: V15 new-worker screen now has only camera scan and gallery upload, unified OCR path, separate name/surname/NIN/professional-card fields, face-anchored left-column portrait extraction, compact phone layout, and explicit manual registration confirmation.")

# V15.1: correct JavaScript regular-expression escaping, raise portrait sensitivity, and close all overlays with the form.

# V15.2: regex literals in the NIN and professional-number parser use single regex escapes.

# V15.3 camera guide geometry and minimal labels.

# V15.3 build trigger after unified card OCR and compact worker-screen integration.
