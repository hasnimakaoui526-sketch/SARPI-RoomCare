from pathlib import Path
import re

ROOT = Path(".")
HTML = ROOT / "app/src/main/assets/index.html"
GRADLE = ROOT / "app/build.gradle"
MARKER = "SARPI-WORKER-FAST-UNICODE-OCR-V26"

html = HTML.read_text(encoding="utf-8")
if MARKER in html:
    raise SystemExit("V26 is already applied")
for required in (
    "SARPI-NUQTA-PREINSTALLED-OFFLINE-V25",
    "SARPI-WORKER-PPOCRV5-ARABIC-MOBILE-V23",
    'id="nw-first-name"',
    'id="nw-surname"',
    "function parseCardText(raw)",
    "window.sarpiAnalyzeWorkerCard=async function",
):
    if required not in html:
        raise SystemExit("Missing required scanner base: " + required)

old_word = "const word=/[A-Za-zÀ-ÖØ-öø-ÿ]{2,}(?:['’-][A-Za-zÀ-ÖØ-öø-ÿ]{2,})*/g;"
new_word = r"const word=/[\p{L}\p{M}]{2,}(?:['’\-‐‑–][\p{L}\p{M}]{2,})*/gu;"
if html.count(old_word) != 1:
    raise SystemExit("Expected Latin-only OCR token expression exactly once")
html = html.replace(old_word, new_word, 1)

old_stop = r"const stop=/\b(?:pr[ée]noms?|given\s*names?|first\s*names?|forenames?|nom|surname|last\s*name|family\s*name|date|fonction|profession|carte|n\s*[°ºo]|nin|national|identification)\b|الاسم|اللقب|رقم|تاريخ|التعريف|الميلاد/i;"
new_stop = r"const stop=/(?:\b(?:pr[ée]noms?|given\s*names?|given\s*name|first\s*names?|first\s*name|forenames?|forename|nom|surname|last\s*name|family\s*name|apellidos?|apellido|sobrenome|nachname|familienname|cognome|vorname|nombre|nome|фамилия|имя|date|birth|fonction|profession|carte|n\s*[°ºo]|nin|national|identification)\b|الاسم|اللقب|اسم\s+العائلة|الاسماء|رقم|تاريخ|التعريف|الميلاد|姓氏|姓|名字|名前|名|성명|이름|שם\s+משפחה|שם\s+פרטי|नाम)/iu;"
if html.count(old_stop) != 1:
    raise SystemExit("Expected current stop-label expression exactly once")
html = html.replace(old_stop, new_stop, 1)

old_surname = r"const surname=extractLabelValue(/(?:\bN\s*[O0]\s*M\b|\bNOM\b|\bNORN\b|\bSURNAME\b|\bLAST\s*NAME\b|\bFAMILY\s*NAME\b|اللقب)/i,3);"
new_surname = r"const surname=extractLabelValue(/(?:\bN\s*[O0]\s*M\b|\bNOM\b|\bNORN\b|\bSURNAME\b|\bLAST\s*NAME\b|\bFAMILY\s*NAME\b|\bAPELLIDOS?\b|\bSOBRENOME\b|\bNACHNAME\b|\bFAMILIENNAME\b|\bCOGNOME\b|ФАМИЛИЯ|姓氏|姓|苗字|성명|שם\s*משפחה|اللقب|اسم\s+العائلة|اسم\s+الأسرة)/iu,3);"
if html.count(old_surname) != 1:
    raise SystemExit("Expected surname extraction expression exactly once")
html = html.replace(old_surname, new_surname, 1)

old_given = r"const givenNames=extractLabelValue(/(?:\bP\s*R\s*[ÉE]?\s*N\s*[O0]?\s*M(?:S|5)?\b|\bPR[ÉE]N[O0]M(?:S|5)?\b|\bGIVEN\s*NAMES?\b|\bFIRST\s*NAMES?\b|\bFORENAMES?\b|الاسم)/i,4);"
new_given = r"const givenNames=extractLabelValue(/(?:\bP\s*R\s*[ÉE]?\s*N\s*[O0]?\s*M(?:S|5)?\b|\bPR[ÉE]N[O0]M(?:S|5)?\b|\bGIVEN\s*NAMES?\b|\bFIRST\s*NAMES?\b|\bFORENAMES?\b|\bVORNAME\b|\bNOMBRE\b|\bNOME\b|ИМЯ|名字|名前|名|이름|שם\s*פרטי|الاسم|الأسماء|الاسم\s+الشخصي|نام)/iu,4);"
if html.count(old_given) != 1:
    raise SystemExit("Expected given-name extraction expression exactly once")
html = html.replace(old_given, new_given, 1)

old_lang = "ocrWorker=await Tesseract.createWorker(['fra','eng'],1,{logger:m=>{"
new_lang = "ocrWorker=await Tesseract.createWorker(['ara','fra','eng'],1,{logger:m=>{"
if html.count(old_lang) != 1:
    raise SystemExit("Expected Tesseract language initialization exactly once")
html = html.replace(old_lang, new_lang, 1)
html = html.replace(
    "تحميل محرك القراءة واللغات العربية والفرنسية والإنجليزية لأول مرة…",
    "تحميل محرك القراءة العربي والفرنسي والإنجليزي عند الحاجة…",
    1,
)

old_preload = """   if(!window.Tesseract)throw new Error('محرك OCR غير محمّل. تحقق من الإنترنت ثم أعد المحاولة.');
   /* Load and initialize OCR before opening the camera: no need to hold the phone while languages download. */
   $('nw-ocr-status').textContent='جارٍ تجهيز الماسح…';
   const worker=await ensureCardOcrWorker();
   if(!scanLoopActive)return;
"""
new_preload = """   /* Open camera first. The local PP-OCRv5 engine runs immediately after capture;
      Tesseract is initialized lazily only if the local models miss required fields. */
   $('nw-ocr-status').textContent='فتح الكاميرا… وجّه البطاقة داخل الإطار.';
   if(!scanLoopActive)return;
"""
if html.count(old_preload) != 1:
    raise SystemExit("Expected camera preloading block exactly once")
html = html.replace(old_preload, new_preload, 1)

start = html.find("  const results=[];\n   const nuqtaText=await sarpiRunNuqtaCardOcr(full);")
end_anchor = "   const needFallback=!merged.givenNames||!merged.surname||!merged.nationalId||!merged.cardNumber;"
end = html.find(end_anchor, start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate OCR engine sequence safely")
end += len(end_anchor)
new_engine_block = r'''  const results=[];
  let merged={givenNames:'',surname:'',nationalId:'',cardNumber:''};
  $('nw-ocr-status').textContent='قراءة البطاقة بالمحرك المحلي السريع…';
  const paddleText=await sarpiRunPaddleCardOcr(full);
  if(paddleText)results.push({raw:paddleText,confidence:98,engine:'PP-OCRv5 Arabic Mobile'});
  merged=consensus(results);
  if(!merged.givenNames||!merged.surname){
   $('nw-ocr-status').textContent='استكمال قراءة الاسم واللقب بالمحرك العربي المتقدم…';
   const nuqtaText=await sarpiRunNuqtaCardOcr(full);
   if(nuqtaText)results.push({raw:nuqtaText,confidence:99,engine:'Nuqta Arabic OCR local'});
   merged=consensus(results);
  }
  if(!merged.givenNames||!merged.surname){
   const focusedNuqtaText=await sarpiRunNuqtaCardOcr(textRegion);
   if(focusedNuqtaText)results.push({raw:focusedNuqtaText,confidence:99,engine:'Nuqta focused name crop'});
   merged=consensus(results);
  }
  if(!merged.givenNames||!merged.surname){
   const focusedPaddleText=await sarpiRunPaddleCardOcr(textRegion);
   if(focusedPaddleText)results.push({raw:focusedPaddleText,confidence:98,engine:'PP-OCRv5 focused name crop'});
   merged=consensus(results);
  }
  if(!merged.nationalId||!merged.cardNumber){
   const nativeText=await sarpiRunNativeCardOcr(card);
   if(nativeText)results.push({raw:nativeText,confidence:96,engine:'ML Kit fallback'});
   merged=consensus(results);
  }
  const needFallback=!merged.givenNames||!merged.surname;'''
html = html[:start] + new_engine_block + html[end:]

old_assign_guard = """  const name=$('nw-name').value.trim();
  if(!name){$('nw-message').textContent='اكتب اسم العامل أولاً.';$('nw-name').focus();return}
"""
new_assign_guard = """  const firstName=$('nw-first-name').value.trim(),surname=$('nw-surname').value.trim();
  syncWorkerName();
  const name=$('nw-name').value.trim();
  if(!firstName||!surname){$('nw-message').textContent='أكمل الاسم واللقب في الخانتين قبل متابعة تسجيل العامل.';(!firstName?$('nw-first-name'):$('nw-surname')).focus();return}
"""
if html.count(old_assign_guard) != 1:
    raise SystemExit("Worker bed-search validation anchor changed")
html = html.replace(old_assign_guard, new_assign_guard, 1)

old_commit_guard = """  const name=$('nw-name').value.trim();
  const selected=candidate;
  const target=selected.room,bedIndex=selected.bedIndex;
  if(!name||selected.name!==name||selected.residence!==residence){
"""
new_commit_guard = """  const firstName=$('nw-first-name').value.trim(),surname=$('nw-surname').value.trim();
  syncWorkerName();
  const name=$('nw-name').value.trim();
  const selected=candidate;
  const target=selected.room,bedIndex=selected.bedIndex;
  if(!firstName||!surname||!name||selected.name!==name||selected.residence!==residence){
"""
if html.count(old_commit_guard) != 1:
    raise SystemExit("Worker commit validation anchor changed")
html = html.replace(old_commit_guard, new_commit_guard, 1)
html = html.replace(
    "'تغير الاسم أو الإقامة. اعرض السرير من جديد.'",
    "'أكمل الاسم واللقب الصحيحين أو أعد اختيار السرير.'",
    1,
)

marker_anchor = "/* SARPI-NUQTA-PREINSTALLED-OFFLINE-V25 */"
if html.count(marker_anchor) != 1:
    raise SystemExit("Nuqta V25 marker anchor changed")
html = html.replace(marker_anchor, marker_anchor + "\n/* " + MARKER + " */", 1)

checks = {
    "Unicode OCR tokens": r"const word=/[\p{L}\p{M}]{2,}",
    "Arabic fallback language": "createWorker(['ara','fra','eng']",
    "fast camera start": "Open camera first.",
    "fast PP OCR first": "const paddleText=await sarpiRunPaddleCardOcr(full);",
    "Nuqta conditional fallback": "if(!merged.givenNames||!merged.surname){",
    "strict first/surname validation": "if(!firstName||!surname){",
    "strict commit validation": "if(!firstName||!surname||!name||selected.name!==name||selected.residence!==residence){",
    "V26 marker": MARKER,
}
for label, needle in checks.items():
    if needle not in html:
        raise SystemExit("V26 validation failed: " + label)

gradle = GRADLE.read_text(encoding="utf-8")
code_match = re.search(r"\bversionCode\s+(\d+)", gradle)
name_match = re.search(r"\bversionName\s+['\"]([^'\"]+)['\"]", gradle)
if not code_match or not name_match:
    raise SystemExit("Could not read Android version metadata")
next_code = int(code_match.group(1)) + 1
gradle = gradle[:code_match.start(1)] + str(next_code) + gradle[code_match.end(1):]
name_match = re.search(r"\bversionName\s+['\"]([^'\"]+)['\"]", gradle)
gradle = gradle[:name_match.start(1)] + "4.9.1" + gradle[name_match.end(1):]

HTML.write_text(html, encoding="utf-8")
GRADLE.write_text(gradle, encoding="utf-8")
print("PASS: Unicode extraction keeps Arabic and other Unicode-script names.")
print("PASS: camera opens without waiting for Tesseract language downloads.")
print("PASS: PP-OCRv5 fast local pass is first; Nuqta is invoked only if names are missing.")
print("PASS: Arabic/French/English Tesseract fallback is lazy.")
print("PASS: worker registration requires both first name and surname.")
print("RELEASE_VERSION=4.9.1")
print("VERSION_CODE=" + str(next_code))
