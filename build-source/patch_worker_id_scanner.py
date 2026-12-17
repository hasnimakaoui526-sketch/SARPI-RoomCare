from pathlib import Path

p = Path("app/src/main/assets/index.html")
s = p.read_text(encoding="utf-8")
if "SARPI-WORKER-ID-SCANNER-V1" in s:
    raise SystemExit("Worker ID scanner is already applied.")

old = '<label class="nw-label" for="nw-name">اسم العامل</label>\n  <input id="nw-name" class="nw-name" type="text" maxlength="90" autocomplete="name" placeholder="اكتب الاسم الكامل للعامل">'
new = """<label class="nw-label">مسح بطاقة التعريف الوطنية</label>
  <button type="button" class="nw-submit" id="nw-scan-card" style="margin-top:0">▣　تصوير البطاقة واستخراج البيانات تلقائياً</button>
  <input id="nw-card-photo" type="file" accept="image/*" capture="environment" hidden>
  <div id="nw-ocr-status" class="nw-message" aria-live="polite">وجّه الكاميرا نحو البطاقة واجعل النص واضحاً.</div>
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
s = s.replace(lib_anchor, '<script src="https://cdn.jsdelivr.net/npm/tesseract.js@5/dist/tesseract.min.js"></script>\n<script>\n/* SARPI-NEW-WORKER-ASSIGNMENT-V1 */\n/* SARPI-WORKER-ID-SCANNER-V1 */', 1)

js_anchor = " $('nw-name').addEventListener('input',()=>{if(candidate)"
scanner_js = r"""
 const scanButton=$('nw-scan-card'),photoInput=$('nw-card-photo');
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
 scanButton.addEventListener('click',()=>photoInput.click());
 photoInput.addEventListener('change',async()=>{
  const file=photoInput.files&&photoInput.files[0];if(!file)return;
  $('nw-ocr-review').style.display='none';
  $('nw-ocr-status').textContent='جارٍ قراءة البطاقة على الهاتف… قد يستغرق ذلك بعض الوقت.';
  scanButton.disabled=true;scanButton.textContent='جارٍ تحليل البطاقة…';
  try{
   if(!window.Tesseract)throw new Error('تعذر تحميل محرك قراءة النصوص. تحقق من اتصال الإنترنت ثم أعد المحاولة.');
   const result=await window.Tesseract.recognize(file,'ara+fra+eng',{logger:m=>{
    if(m.status==='recognizing text'&&typeof m.progress==='number')$('nw-ocr-status').textContent='جارٍ قراءة البطاقة: '+Math.round(m.progress*100)+'٪';
   }});
   const raw=String(result.data.text||'').trim();
   if(!raw)throw new Error('لم أتمكن من قراءة النص. جرّب تصوير البطاقة بإضاءة أفضل.');
   const lines=raw.split(/\r?\n/).map(x=>x.trim()).filter(Boolean);
   const surname=valueNear(lines,/(?:nom|اللقب)\s*[:：-]?/i);
   const given=valueNear(lines,/(?:pr[eé]nom|الاسم)\s*[:：-]?/i);
   let full=[given,surname].filter(Boolean).join(' ').trim();
   if(full.length<3){
    const likely=lines.filter(x=>/[A-Za-z\u0600-\u06FF]{2,}/.test(x)&&!/(?:r[eé]publique|alg[eé]rienne|carte|identit[eé]|naissance|national|nom|pr[eé]nom|الجمهورية|الجزائرية|بطاقة|التعريف|تاريخ|الميلاد)/i.test(x));
    if(likely.length)full=likely.slice(0,2).join(' ').replace(/\s+/g,' ').trim();
   }
   if(full)$('nw-name').value=full;
   const dateMatch=normalizeDigits(raw).match(/\b(?:0?[1-9]|[12]\d|3[01])[\/.-](?:0?[1-9]|1[0-2])[\/.-](?:19|20)\d{2}\b|\b(?:19|20)\d{2}[\/.-](?:0?[1-9]|1[0-2])[\/.-](?:0?[1-9]|[12]\d|3[01])\b/);
   if(dateMatch)$('nw-birth').value=dateMatch[0];
   const numberCandidates=normalizeDigits(raw).match(/\b\d{12,18}\b/g)||[];
   if(numberCandidates.length)$('nw-id-number').value=numberCandidates.sort((a,b)=>b.length-a.length)[0];
   $('nw-ocr-review').textContent='النص الذي قرأه الماسح للمراجعة:\n'+raw;
   $('nw-ocr-review').style.display='block';
   $('nw-ocr-status').textContent='اكتمل المسح. راجع الاسم وتاريخ الميلاد ورقم التعريف وصحّح أي خطأ قبل التأكيد.';
   if(!full)$('nw-ocr-status').textContent+=' لم يتعرف النظام بثقة على الاسم؛ أدخله يدوياً.';
  }catch(err){
   $('nw-ocr-status').textContent=err&&err.message?err.message:'حدث خطأ أثناء قراءة البطاقة.';
  }finally{
   scanButton.disabled=false;scanButton.textContent='▣　إعادة تصوير البطاقة';
   photoInput.value='';
  }
 });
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
