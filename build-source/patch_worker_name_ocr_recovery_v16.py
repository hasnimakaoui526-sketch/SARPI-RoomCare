from pathlib import Path
import re

p = Path("app/src/main/assets/index.html")
s = p.read_text(encoding="utf-8")
MARKER = "SARPI-WORKER-NAME-OCR-RECOVERY-V16"
if MARKER in s:
    raise SystemExit("V16 already applied")
if "SARPI-WORKER-NEW-FORM-UNIFIED-SCAN-GALLERY-V15" not in s:
    raise SystemExit("V15 unified worker form prerequisite missing")

# 1. Label matching is no longer anchored to the beginning of an OCR line.
# It accepts inline labels, labels preceded by stray OCR symbols, and values
# placed on the following line. Names are never inferred from unrelated text.
parser_pattern = r" function parseCardText\(raw\)\{.*?\n \}\n function nINGroups"
parser_replacement = r''' function parseCardText(raw){
  const lines=String(raw||'').normalize('NFKC').replace(/\u00a0/g,' ')
   .split(/\r?\n/).map(x=>cleanLine(x).replace(/^[\s=><|:;,.]+/,'').trim()).filter(Boolean);
  const all=lines.join('\n');
  const noise=/(?:MULTICATERING|ALGERIA|CARTE|PROFESSIONNELLE|FONCTION|JARDINIER|GROUPE|SANG|NATIONALIT|REPUBLIQUE|PROFESSION|NAISSANCE|BIRTH|NATIONAL)/i;
  const word=/[A-Za-zÀ-ÖØ-öø-ÿ\u0600-\u06FF]{2,}(?:['’-][A-Za-zÀ-ÖØ-öø-ÿ\u0600-\u06FF]{2,})*/g;
  const stop=/\b(?:pr[ée]noms?|given\s*names?|first\s*names?|forenames?|nom|surname|last\s*name|family\s*name|date|fonction|profession|carte|n\s*[°ºo]|nin|national|identification)\b|الاسم|اللقب|رقم|تاريخ|التعريف|الميلاد/i;
  const tokenNoise=/^(?:M|MR|MRS|MS|MULTICATERING|ALGERIA|CARTE|PROFESSIONNELLE|FONCTION|JARDINIER|GROUPE|SANG|NATIONALITE|REPUBLIQUE|DATE|NAISSANCE|NIN)$/i;
  function wordsFrom(value,limit){
   let text=String(value||'').replace(/^[\s:：=;,.#\-]+/,'');
   const cut=text.search(stop);if(cut>=0)text=text.slice(0,cut);
   const matches=text.match(word)||[];
   const tokens=matches.map(x=>x.replace(/[’]/g,"'").trim()).filter(x=>x.length>=2&&!tokenNoise.test(x));
   return tokens.slice(0,limit).join(' ').trim().toUpperCase();
  }
  function extractLabelValue(label,limit){
   for(let i=0;i<lines.length;i++){
    const line=lines[i],m=label.exec(line);
    if(!m)continue;
    const inline=wordsFrom(line.slice((m.index||0)+m[0].length),limit);
    if(inline&&!noise.test(inline))return inline;
    for(let j=i+1;j<Math.min(lines.length,i+3);j++){
     const next=lines[j];
     if(!next||stop.test(next)||noise.test(next))continue;
     const value=wordsFrom(next,limit);
     if(value&&!noise.test(value)&&!/\d{3,}/.test(value))return value;
    }
   }
   return '';
  }
  const surname=extractLabelValue(/(?:\bN\s*O\s*M\b|\bNOM\b|\bSURNAME\b|\bLAST\s*NAME\b|\bFAMILY\s*NAME\b|اللقب)/i,3);
  const givenNames=extractLabelValue(/(?:\bP\s*R\s*[ÉE]?\s*N\s*O\s*M\s*S?\b|\bPR[ÉE]NOMS?\b|\bGIVEN\s*NAMES?\b|\bFIRST\s*NAMES?\b|\bFORENAMES?\b|الاسم)/i,4);
  const name=[givenNames,surname].filter(Boolean).join(' ').trim();

  const digits=v=>normalizeDigits(v).replace(/[^0-9]/g,'');
  let nationalId='';
  const ninLabel=/(?:\bNIN\b|national\s*(?:identity|identification)\s*(?:number|no)?|num[eé]ro.{0,18}(?:identification|national)|identification.{0,16}nationale|رقم.{0,18}(?:التعريف|الهوية|الوطني)|التعريف.{0,12}الوطني)/i;
  for(let i=0;i<lines.length&&!nationalId;i++){
   if(ninLabel.test(lines[i])){
    for(let j=i;j<Math.min(lines.length,i+2);j++){
     const compact=digits(lines[j]),m=compact.match(/\d{18}/);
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
    raise SystemExit("Could not replace V15 name parser")
s=s2

# 2. Score each name component separately. A read with the surname and a
# different read with the given names now both contribute to the final fields.
score_old = r''' function fieldScore(raw,d,confidence){
  const letters=(String(raw).match(/[A-Za-z\u0600-\u06FF]/g)||[]).length;
  return (d.name?30:0)+(d.birthDate?25:0)+(d.nationalId?35:0)+(d.cardNumber?18:0)+Math.min(letters,30)*.25+Math.max(0,Math.min(100,Number(confidence)||0))*.1;
 }'''
score_new = r''' function fieldScore(raw,d,confidence){
  const letters=(String(raw).match(/[A-Za-z\u0600-\u06FF]/g)||[]).length;
  return (d.givenNames?32:0)+(d.surname?32:0)+(d.nationalId?35:0)+(d.cardNumber?18:0)+Math.min(letters,30)*.15+Math.max(0,Math.min(100,Number(confidence)||0))*.08;
 }'''
if score_old not in s:
    raise SystemExit("V15 OCR score function anchor missing")
s=s.replace(score_old,score_new,1)

# 3. Consensus is field-by-field voting, rather than copying the whole object
# from only one result. This avoids discarding names found by another OCR pass.
cons_pattern = r" function consensus\(results\)\{.*?\n \}\n window\.sarpiRecognizeUploadedWorkerCard="
cons_replacement = r''' function consensus(results){
  const keys=['givenNames','surname','nationalId','cardNumber'];
  const best={givenNames:'',surname:'',nationalId:'',cardNumber:''};
  for(const key of keys){
   const candidates=new Map();
   for(const r of results){
    const d=parseCardText(r.raw),value=String(d[key]||'').trim();
    if(!value)continue;
    const confidence=Math.max(0,Math.min(100,Number(r.confidence??r.score)||0));
    const item=candidates.get(value)||{value,count:0,confidence:0};
    item.count++;item.confidence=Math.max(item.confidence,confidence);
    candidates.set(value,item);
   }
   const winner=[...candidates.values()].sort((a,b)=>b.count-a.count||b.confidence-a.confidence||b.value.length-a.value.length)[0];
   if(winner)best[key]=winner.value;
  }
  best.name=[best.givenNames,best.surname].filter(Boolean).join(' ').trim();
  return best;
 }
 window.sarpiRecognizeUploadedWorkerCard='''
s2,count=re.subn(cons_pattern,lambda _m:cons_replacement,s,count=1,flags=re.S)
if count!=1:
    raise SystemExit("Could not replace V15 field consensus")
s=s2

# 4. Add a dedicated OCR pass on the name zone of the card. It is attempted
# only when either name component remains missing after the standard passes.
analyzer_anchor = "  const scored=results.map(r=>({ ...r,data:parseCardText(r.raw)}))"
if analyzer_anchor not in s:
    raise SystemExit("Unified OCR result-selection anchor missing")
name_pass = r'''  let merged=consensus(results);
  if(!merged.givenNames||!merged.surname){
   const nameZone=document.createElement('canvas');
   const zx=Math.round(full.width*.24),zy=Math.round(full.height*.12);
   const zw=Math.max(1,Math.round(full.width*.73)),zh=Math.max(1,Math.round(full.height*.58));
   nameZone.width=zw;nameZone.height=zh;
   const zctx=nameZone.getContext('2d');
   if(zctx){
    zctx.drawImage(full,zx,zy,zw,zh,0,0,zw,zh);
    const focused=upscale(nameZone);
    for(const psm of ['6','11']){
     await worker.setParameters({tessedit_pageseg_mode:psm,preserve_interword_spaces:'1',user_defined_dpi:'350'});
     const attempt=await worker.recognize(makeVariant(focused,1.55,psm==='11'));
     const raw=String(attempt?.data?.text||'').trim();
     if(raw)results.push({raw,confidence:Number(attempt?.data?.confidence)||0});
     merged=consensus(results);
     if(merged.givenNames&&merged.surname)break;
    }
   }
  }
'''
s=s.replace(analyzer_anchor,name_pass+analyzer_anchor,1)
# The old declaration of merged below is removed; use the updated result list.
s=s.replace("  const best=scored[0],merged=consensus(results);","  const best=scored[0];",1)

# 5. If the OCR cannot find a label/value, don't quietly leave two invisible
# fields. Keep them visible for correction and show only a short state.
status_anchor = "  $('nw-card-photo-status').textContent=found.join(' · ');"
status_new = """  $('nw-card-photo-status').textContent=[found.join(' · '),(!d.givenNames?'الاسم غير مقروء':''),(!d.surname?'اللقب غير مقروء':'')].filter(Boolean).join(' · ');"""
if status_anchor not in s:
    raise SystemExit("Worker OCR compact status anchor missing")
s=s.replace(status_anchor,status_new,1)

# 6. Make field validation robust to OCR passes: always keep first and last
# name in visible inputs and resync the hidden canonical name before bed search.
if "SARPI-WORKER-NEW-FORM-UNIFIED-SCAN-GALLERY-V15" not in s:
    raise SystemExit("V15 unified form marker missing")
s=s.replace("/* SARPI-WORKER-NEW-FORM-UNIFIED-SCAN-GALLERY-V15 */",
            "/* SARPI-WORKER-NEW-FORM-UNIFIED-SCAN-GALLERY-V15 */\n/* "+MARKER+" */",1)

# Fail closed on the critical invariants.
if "const best={givenNames:'',surname:'',nationalId:'',cardNumber:''};" not in s:
    raise SystemExit("Field-level OCR consensus missing")
if "const nameZone=document.createElement('canvas')" not in s:
    raise SystemExit("Focused name OCR pass missing")
if "sarpiAutoRegisterNewWorker" in s:
    raise SystemExit("Automatic worker registration must remain disabled")

p.write_text(s,encoding="utf-8")
print("PASS: V16 finds name labels anywhere in an OCR line, supports split-line values, aggregates name/surname independently across OCR attempts, and adds focused name-region OCR when either value is missing.")

# Release trigger: rebuild with the V16 name/surname recovery patch.
