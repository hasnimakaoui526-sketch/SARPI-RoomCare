from pathlib import Path
import re

p = Path("app/src/main/assets/index.html")
s = p.read_text(encoding="utf-8")

MARKER = "SARPI-WORKER-CARD-QUALITY-AND-MANUAL-CONFIRM-V13"
if MARKER in s:
    raise SystemExit("V13 already applied")
for required in ("SARPI-CAMERA-ALIGNMENT-V10", "SARPI-WORKER-PHONE-PHOTO-V11",
                 "SARPI-WORKER-CARD-AUTO-REGISTRATION-V12",
                 "SARPI-WORKER-ID-SCANNER-V7", "SARPI-WORKER-CARD-PHOTO-V9"):
    if required not in s:
        raise SystemExit("Missing prerequisite: " + required)

# A. Do not invent names from company headers or arbitrary OCR lines.
fallback = "if(name.length<3&&usable.length)name=usable.slice(0,2).join(' ').trim();"
if fallback not in s:
    raise SystemExit("Unsafe guessed-name OCR fallback was not found")
s = s.replace(fallback, "/* V13: never infer a worker name from unrelated card text. */", 1)

# Only accept a date that follows the printed date-of-birth label, and only
# accept a national identifier from a matching labeled line.
old_dates = "for(const source of [dateSource,fullSource]){"
new_dates = "for(const source of (dateSource?[dateSource]:[])){"
if old_dates not in s:
    raise SystemExit("Date parsing source loop anchor missing")
s = s.replace(old_dates, new_dates, 1)

old_ids = "const idCandidates=[...digitGroups(idLines.join(' ')),...digitGroups(raw)];"
new_ids = "const idCandidates=digitGroups(idLines.join(' '));"
if old_ids not in s:
    raise SystemExit("National-ID candidate anchor missing")
s = s.replace(old_ids, new_ids, 1)

# Keep only French and English OCR packs: professional cards in this flow use
# Latin-script labels and names; this avoids loading the large Arabic model.
old_lang = "Tesseract.createWorker(['ara','fra','eng'],1,"
new_lang = "Tesseract.createWorker(['fra','eng'],1,"
if old_lang not in s:
    raise SystemExit("OCR language initialization anchor missing")
s = s.replace(old_lang, new_lang, 1)

# Uploaded-card OCR tries the most likely orientation first, and only stops
# early when explicit name/date labels have a sufficiently strong OCR score.
old_angles = "for(const angle of [0,90,180,270]){"
new_angles = "for(const angle of (sw>=sh?[0,180,90,270]:[90,270,0,180])){"
if old_angles not in s:
    raise SystemExit("Uploaded-card rotation order anchor missing")
s = s.replace(old_angles, new_angles, 1)

old_break = "if(d.name&&d.birthDate&&d.name.split(/\\s+/).length>=2)break;"
new_break = "if(d.name&&d.birthDate&&d.name.split(/\\s+/).length>=2&&Number(result?.data?.confidence)>=48)break;"
if old_break not in s:
    raise SystemExit("Uploaded-card early-stop OCR confidence anchor missing")
s = s.replace(old_break, new_break, 1)

# B. Replace face extraction: test all four orientations, accept only a
# small, high-confidence face box, then crop tightly around the printed
# head-and-shoulders portrait. Never fall back to a crop of the whole card.
extractor_pattern = r" window\.sarpiExtractCardPortrait=async cardCanvas=>\{.*?\n \};\n window\.sarpiSetWorkerPhoto="
extractor = r''' window.sarpiExtractCardPortrait=async cardCanvas=>{
  if(!cardCanvas||!cardCanvas.width||!cardCanvas.height)throw new Error('صورة البطاقة غير صالحة.');
  const model=await ensurePortraitDetector();
  const sourceW=cardCanvas.width,sourceH=cardCanvas.height;
  let best=null;
  for(const angle of (sourceW>=sourceH?[0,180,90,270]:[90,270,0,180])){
   const rotated=document.createElement('canvas');
   rotated.width=angle%180?sourceH:sourceW;
   rotated.height=angle%180?sourceW:sourceH;
   const rctx=rotated.getContext('2d');
   if(!rctx)continue;
   rctx.translate(rotated.width/2,rotated.height/2);
   rctx.rotate(angle*Math.PI/180);
   rctx.drawImage(cardCanvas,-sourceW/2,-sourceH/2);
   const result=model.detect(rotated);
   const detections=Array.isArray(result?.detections)?result.detections:[];
   for(const detection of detections){
    const b=detection.boundingBox||{};
    const x=Number(b.originX),y=Number(b.originY),fw=Number(b.width),fh=Number(b.height);
    const score=Number(detection.categories?.[0]?.score)||0;
    if(!Number.isFinite(x)||!Number.isFinite(y)||fw<9||fh<9||score<.38)continue;
    const area=fw*fh,ratio=fw/fh;
    /* Reject boxes that are too large to be a face printed on the ID card. */
    if(fw>rotated.width*.18||fh>rotated.height*.24||area>rotated.width*rotated.height*.025)continue;
    if(ratio<.42||ratio>1.35)continue;
    const candidate={canvas:rotated,x,y,fw,fh,score,angle,
     quality:score*100+Math.min(20,Math.sqrt(area))*0.35};
    if(!best||candidate.quality>best.quality)best=candidate;
   }
  }
  if(!best)return '';
  const {canvas,x,y,fw,fh}=best;
  /* Face box is the anchor; this margin captures the printed portrait only. */
  let cropW=fw*2.45,cropH=fh*2.95;
  if(cropW>canvas.width*.22||cropH>canvas.height*.38)return '';
  const centerX=x+fw*.5;
  const centerY=y+fh*1.16;
  const sx=clamp(centerX-cropW*.5,0,canvas.width-cropW);
  const sy=clamp(centerY-cropH*.42,0,canvas.height-cropH);
  const portraitCanvas=document.createElement('canvas');
  portraitCanvas.width=320;portraitCanvas.height=400;
  const ctx=portraitCanvas.getContext('2d');
  if(!ctx)throw new Error('تعذر تجهيز صورة العامل.');
  ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
  ctx.drawImage(canvas,sx,sy,cropW,cropH,0,0,320,400);
  let data=portraitCanvas.toDataURL('image/jpeg',.76);
  if(data.length>180000)data=portraitCanvas.toDataURL('image/jpeg',.62);
  if(data.length>220000)throw new Error('حجم الصورة المقتطعة أكبر من الحد المسموح.');
  return data;
 };
 window.sarpiSetWorkerPhoto='''
s2, count = re.subn(extractor_pattern, lambda _m: extractor, s, count=1, flags=re.S)
if count != 1:
    raise SystemExit("Could not replace the old oversized/incorrect portrait cropper")
s = s2
if "sourceW=cardCanvas.width" not in s or "if(fw>rotated.width*.18" not in s:
    raise SystemExit("V13 strict portrait extraction did not persist in the HTML.")
if "window.sarpiSetWorkerPhoto=async(data,sourceLabel)=>" not in s:
    raise SystemExit("Worker photo persistence function was lost during portrait replacement.")

# The live camera sends only the actual card guide to face extraction rather
# than the whole portrait camera frame and background.
camera_old = "const cardPortrait=await window.sarpiExtractCardPortrait(captured);"
camera_new = """const portraitCardCanvas=document.createElement('canvas');
    portraitCardCanvas.width=capturedCrop.sw;portraitCardCanvas.height=capturedCrop.sh;
    const portraitCardCtx=portraitCardCanvas.getContext('2d');
    if(!portraitCardCtx)throw new Error('تعذر تجهيز منطقة البطاقة.');
    portraitCardCtx.drawImage(captured,capturedCrop.sx,capturedCrop.sy,capturedCrop.sw,capturedCrop.sh,0,0,capturedCrop.sw,capturedCrop.sh);
    const cardPortrait=await window.sarpiExtractCardPortrait(portraitCardCanvas);"""
if camera_old not in s:
    raise SystemExit("Camera portrait extraction source anchor missing")
s = s.replace(camera_old, camera_new, 1)

# C. Delete the V12 auto-register function, which bypassed the explicit
# confirmation flow already built into the worker-registration screen.
auto_pattern = r" window\.sarpiAutoRegisterNewWorker=async function\(\)\{.*?\n \};\n"
s2, count = re.subn(auto_pattern, "", s, count=1, flags=re.S)
if count != 1:
    raise SystemExit("V12 automatic registration function was not found")
s = s2

# Replace the automatic save call with a prepared state. The user must press
# "عرض السرير المتاح" and then the visible explicit confirmation button.
old_auto_block = r'''   const words=cleanName.split(/\s+/).filter(Boolean);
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
   }'''
new_manual_block = r'''   const words=cleanName.split(/\s+/).filter(Boolean);
   const looksLikeName=words.length>=2&&!/(MULTICATERING|ALGERIA|PROFESSIONNELLE|CARTE|JARDINIER|GROUPE)/i.test(cleanName);
   $('nw-assign').style.display='';
   $('nw-assign').textContent='عرض السرير المتاح';
   if(looksLikeName){
    if(status)status.textContent='تم تجهيز المعلومات والصورة الشخصية. راجع الاسم والتاريخ والرقم ثم اضغط «عرض السرير المتاح»؛ لن يُسجل العامل قبل تأكيدك.';
    $('nw-message').textContent='البيانات جاهزة للمراجعة فقط. لن يتم إنشاء ملف العامل أو تغيير الغرفة قبل ضغط زر التأكيد النهائي.';
   }else{
    if(status)status.textContent='تم استخراج الصورة، لكن الاسم لم يُقرأ بوضوح. اكتب الاسم واللقب بنفسك ثم اضغط «عرض السرير المتاح».';
    $('nw-message').textContent='لم يتم تسجيل العامل. أكمل الاسم يدوياً ثم اعرض السرير عند الاستعداد.';
    $('nw-name').focus();
   }
   $('nw-assign').scrollIntoView({behavior:'smooth',block:'center'});'''
if old_auto_block not in s:
    raise SystemExit("V12 auto-registration block not found for safe replacement")
s = s.replace(old_auto_block, new_manual_block, 1)

# Clear stale photo state before processing another uploaded card, and ensure
# failed photo detection does not leave an old portrait queued for registration.
upload_anchor = "   if(status)status.textContent='تم اختيار الصورة. جارٍ قراءة بيانات البطاقة تلقائياً…';"
upload_replacement = """   window.sarpiPendingWorkerPhotoData='';
   const preview=$('nw-worker-photo-preview'),placeholder=$('nw-worker-photo-placeholder');
   if(preview){preview.removeAttribute('src');preview.style.display='none'}
   if(placeholder)placeholder.style.display='grid';
   if(status)status.textContent='تم اختيار الصورة. جارٍ قراءة بيانات البطاقة تلقائياً…';"""
if upload_anchor not in s:
    raise SystemExit("New card upload start anchor missing")
s = s.replace(upload_anchor, upload_replacement, 1)

# Never fill a previous name/date/NIN into a new card's OCR result.
ocr_clear = "   $('nw-ocr-review').style.display='none';\n   const cardCanvas=await readUploadedCardCanvas(file);"
ocr_clear_new = """   $('nw-ocr-review').style.display='none';
   $('nw-name').value='';$('nw-birth').value='';$('nw-id-number').value='';
   const cardCanvas=await readUploadedCardCanvas(file);"""
if ocr_clear not in s:
    raise SystemExit("Uploaded OCR clear-fields anchor missing")
s = s.replace(ocr_clear, ocr_clear_new, 1)

# Replace misleading copy and make the final confirmation unmistakable.
s = s.replace(
 'اختر صورة البطاقة من الهاتف؛ سيقرأ التطبيق البيانات ويستخرج الصورة الشخصية ويسجل العامل ويخصص سريره تلقائياً.',
 'اختر صورة البطاقة من الهاتف؛ سيقرأ التطبيق المعلومات ويجهّز الصورة الشخصية ثم ينتظر تأكيدك للتسجيل.'
)
s = s.replace(
 'اكتملت قراءة البيانات واستخراج الصورة. جارٍ تسجيل العامل وتخصيص سريره تلقائياً…',
 'اكتملت قراءة البيانات واستخراج الصورة. راجعها قبل تأكيد التسجيل.'
)
s = s.replace(
 'نعم، أسكنه في هذا السرير',
 'تأكيد تسجيل العامل وإسناد السرير'
)
# Insert explicit preview instruction into the bed chooser copy.
s = s.replace(
 'سيبحث داخل الإقامة التي اخترتها فقط، ولن يسكن العامل دون تأكيدك.',
 'سيبحث داخل الإقامة المختارة. لا يُحفظ العامل ولا يُخصّص السرير إلا بعد ضغطك على زر «تأكيد تسجيل العامل وإسناد السرير».'
)

# Marker and assertions.
anchor = "/* SARPI-WORKER-CARD-AUTO-REGISTRATION-V12 */"
if anchor not in s:
    raise SystemExit("V12 marker missing for V13")
s = s.replace(anchor, anchor + "\n/* " + MARKER + " */", 1)
if "sarpiAutoRegisterNewWorker" in s:
    raise SystemExit("Unsafe auto-register reference remains")
if "SARPI-WORKER-CARD-QUALITY-AND-MANUAL-CONFIRM-V13" not in s:
    raise SystemExit("V13 marker insertion failed")
if "Tesseract.createWorker(['fra','eng'],1," not in s:
    raise SystemExit("OCR language reduction missing")
if "const idCandidates=digitGroups(idLines.join(' '));" not in s:
    raise SystemExit("Labeled national-id-only validation missing")

p.write_text(s, encoding="utf-8")
print("PASS: V13 disables automatic worker creation; card upload now fills fields and prepares a portrait only; the original bed-preview and explicit confirmation actions are required to save. OCR no longer guesses names from company text or takes unlabeled dates/number strings. Portrait extraction tries four orientations, accepts only a small high-confidence face, and refuses whole-card fallback. OCR downloads only French and English language packs.")

# Build trigger: execute V13 manual-confirmation and isolated-portrait correction.

# Concurrency trigger: latest-quality build supersedes stalled previous signed build.

# Rebuild trigger: corrected extractor replacement boundary; preserve photo-save handler.

# Rebuild trigger: apply V13.1 isolated portrait extractor and preserve the worker photo persistence handler.
