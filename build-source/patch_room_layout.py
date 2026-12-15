from pathlib import Path
import re

html = Path("app/src/main/assets/index.html")
s = html.read_text(encoding="utf-8")
if "SARPI-IN-APP-ROOM-LAYOUT-V1" in s:
    raise SystemExit("Room layout feature already present; refusing duplicate insertion.")

feature = r"""
<style id="sarpi-room-layout-style">
#sarpi-layout-launch{position:fixed;z-index:9998;right:14px;bottom:84px;border:1px solid #b18a3b;border-radius:14px;background:linear-gradient(145deg,#332817,#151515);color:#f1d58f;padding:12px 15px;font-weight:800;box-shadow:0 8px 24px #0008}
#sarpi-layout-overlay{position:fixed;inset:0;z-index:99999;background:#090909;color:#f5f0e4;display:none;overflow:auto;padding:12px;font-family:inherit}
#sarpi-layout-overlay.open{display:block}
#sarpi-layout-overlay .sl-head{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:12px}
#sarpi-layout-overlay .sl-title{color:#e0bd69;font-weight:900;font-size:19px}
#sarpi-layout-overlay .sl-btn{border:1px solid #80652c;background:#191919;color:#f2dfb1;border-radius:10px;padding:9px 11px;font-size:12px}
#sarpi-layout-overlay .sl-tools{display:flex;flex-wrap:wrap;gap:7px;margin:10px 0}
#sarpi-layout-overlay .sl-hint{font-size:12px;color:#b9b1a0;margin:8px 0}
#sarpi-layout-overlay svg{width:100%;height:auto;background:#101010;border:1px solid #80652c;border-radius:12px;touch-action:pan-y}
#sarpi-layout-overlay .sl-cell{fill:#171717;stroke:#66552f;stroke-width:.65}
#sarpi-layout-overlay .sl-room{cursor:grab;touch-action:none}
#sarpi-layout-overlay .sl-room rect{fill:#bd9847;stroke:#f0d58c;stroke-width:1.2;rx:2}
#sarpi-layout-overlay .sl-room text{fill:#17130b;font-size:11px;font-weight:800;text-anchor:middle;dominant-baseline:central;pointer-events:none}
#sarpi-layout-overlay .sl-room.saved{cursor:pointer}
#sarpi-layout-overlay .sl-room.saved rect{fill:#d3ad60;stroke:#ffe7ad;stroke-width:1.8;rx:7;filter:drop-shadow(0 2px 3px #0009)}
#sarpi-layout-overlay .sl-room.saved text{fill:#211707;font-size:8.5px;font-weight:900}
#sarpi-layout-overlay .sl-info-shade{position:fixed;inset:0;z-index:100002;display:flex;align-items:center;justify-content:center;padding:18px;background:#050505d9;backdrop-filter:blur(8px)}
#sarpi-layout-overlay .sl-info-card{position:relative;width:min(100%,390px);max-height:82vh;overflow:auto;border:1px solid #b18a3b;border-radius:20px;padding:20px;background:linear-gradient(150deg,#242017,#101010 62%);box-shadow:0 20px 55px #000b;color:#f5ebd4}
#sarpi-layout-overlay .sl-info-card h3{margin:0 0 5px;color:#f1d58f;font-size:19px}
#sarpi-layout-overlay .sl-info-sub{color:#b9b1a0;font-size:12px;margin-bottom:15px}
#sarpi-layout-overlay .sl-info-close{position:absolute;left:14px;top:13px;border:1px solid #80652c;border-radius:9px;background:#191919;color:#f2dfb1;padding:6px 10px}
#sarpi-layout-overlay .sl-info-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:12px 0}
#sarpi-layout-overlay .sl-info-item{border:1px solid #5f4d2d;border-radius:11px;background:#171614;padding:10px}
#sarpi-layout-overlay .sl-info-item small{display:block;color:#b9a578;font-size:10px;margin-bottom:5px}
#sarpi-layout-overlay .sl-info-item b{font-size:13px;color:#f5e5c0}
#sarpi-layout-overlay .sl-info-people{border:1px solid #5f4d2d;border-radius:11px;padding:11px;margin:10px 0;color:#eee1c6;font-size:13px;line-height:1.9}
#sarpi-layout-overlay .sl-info-open{width:100%;margin-top:12px;border:1px solid #dfbd72;border-radius:12px;padding:12px;background:linear-gradient(100deg,#b38b48,#e4c47e);color:#17130c;font-weight:900}
#sarpi-layout-overlay .sl-info-empty{padding:16px;border:1px dashed #80652c;border-radius:12px;color:#d6c59e;font-size:13px;line-height:1.8}
#sarpi-layout-overlay .sl-stats{display:flex;justify-content:space-between;color:#c9b77f;font-size:12px;margin:8px 0}
</style>
<button id="sarpi-layout-launch" type="button">▦ مخطط الإقامة</button>
<section id="sarpi-layout-overlay" aria-label="مخطط الإقامة الذكي">
 <div class="sl-head"><div><div class="sl-title">مخطط الإقامة الذكي</div><div class="sl-hint">تعديل مباشر داخل تطبيق SARPI</div></div><button class="sl-btn" id="sl-close">إغلاق ✕</button></div>
 <div class="sl-tools">
  <button class="sl-btn" id="sl-add">＋ إضافة غرفة</button><button class="sl-btn" id="sl-delete">⌫ حذف غرفة</button><button class="sl-btn" id="sl-undo">↶ تراجع</button><button class="sl-btn" id="sl-reset">إعادة ضبط</button><button class="sl-btn" id="sl-save-plan">حفظ المخطط</button><button class="sl-btn" id="sl-png">حفظ صورة PNG</button>
 </div>
 <div class="sl-hint" id="sl-hint">أضف غرفة بالضغط على خانة فارغة، أو المس غرفة واسحبها مباشرة. تُحفظ التعديلات في بيانات التطبيق.</div>
 <svg id="sl-svg" viewBox="0 0 600 360" xmlns="http://www.w3.org/2000/svg" aria-label="شبكة الإقامة 20 في 12">
  <rect x="8" y="8" width="584" height="344" fill="none" stroke="#b18a3b" stroke-width="2"/>
  <g id="sl-grid"></g><g id="sl-rooms"></g>
  <g><rect x="578" y="267" width="14" height="48" fill="#101010" stroke="#d0aa56" stroke-width="1.5"/><path d="M580 267 L560 267 A20 20 0 0 0 580 287" fill="none" stroke="#d0aa56" stroke-width="1.2"/><text x="551" y="300" fill="#d0aa56" font-size="9" text-anchor="middle">المدخل</text></g>
 </svg>
 <div id="sl-room-info" style="display:none"></div>
 <div class="sl-stats"><span>الغرف: <b id="sl-count">0</b></span><span>الخانات الفارغة: <b id="sl-empty">240</b></span></div>
</section>
<script>
/* SARPI-IN-APP-ROOM-LAYOUT-V1 */
(()=>{
 const launch=document.getElementById('sarpi-layout-launch'),panel=document.getElementById('sarpi-layout-overlay');
 if(!launch||!panel||launch.dataset.ready)return;launch.dataset.ready='1';
 const svg=document.getElementById('sl-svg'),grid=document.getElementById('sl-grid'),layer=document.getElementById('sl-rooms');
 const NS='http://www.w3.org/2000/svg',X=20,Y=20,CW=28,CH=28,COLS=20,ROWS=12;
 let rooms=[],nextId=1,history=[],drag=null,addMode=false,deleteMode=false;
 const hint=t=>document.getElementById('sl-hint').textContent=t;
 const state=()=>({rooms:JSON.parse(JSON.stringify(rooms)),nextId,saved:isSaved});
 async function persist(){try{if(typeof db==='undefined')throw Error('app state unavailable');db.roomLayout=state();if(typeof save==='function')await save();hint('تم حفظ المخطط داخل بيانات التطبيق.');return true}catch(e){console.error(e);hint('تعذر حفظ المخطط في بيانات التطبيق.');return false}}
 function load(){try{if(typeof db!=='undefined'&&db.roomLayout&&Array.isArray(db.roomLayout.rooms)){rooms=db.roomLayout.rooms;nextId=Math.max(Number(db.roomLayout.nextId)||1,...rooms.map(x=>Number(x.id)+1));isSaved=db.roomLayout.saved===true}else{rooms=[];nextId=1;isSaved=false}}catch(e){console.warn(e)}}
 const snapshot=()=>history.push(state());
 const center=(c,r)=>[X+(c+.5)*CW,Y+(r+.5)*CH];
 const occupied=(c,r,except)=>rooms.some(o=>o.id!==except&&o.c===c&&o.r===r);
 function build(){grid.innerHTML='';for(let r=0;r<ROWS;r++)for(let c=0;c<COLS;c++){let q=document.createElementNS(NS,'rect');q.setAttribute('x',X+c*CW);q.setAttribute('y',Y+r*CH);q.setAttribute('width',CW);q.setAttribute('height',CH);q.setAttribute('class','sl-cell');q.dataset.c=c;q.dataset.r=r;grid.appendChild(q)}}
 function syncMode(){['sl-add','sl-delete','sl-undo','sl-reset'].forEach(id=>{const b=document.getElementById(id);if(b)b.disabled=isSaved});const b=document.getElementById('sl-save-plan');if(b)b.textContent=isSaved?'✎ تعديل المخطط':'✓ حفظ المخطط';panel.classList.toggle('saved-mode',isSaved)}
 function render(){layer.innerHTML='';rooms.forEach(o=>{const [x,y]=center(o.c,o.r),g=document.createElementNS(NS,'g');g.setAttribute('class','sl-room'+(isSaved?' saved':''));g.dataset.id=o.id;g.setAttribute('transform','translate('+x+','+y+')');let r=document.createElementNS(NS,'rect');r.setAttribute('x',-10);r.setAttribute('y',-10);r.setAttribute('width',20);r.setAttribute('height',20);let t=document.createElementNS(NS,'text');t.textContent=o.id;g.append(r,t);layer.appendChild(g)});document.getElementById('sl-count').textContent=rooms.length;document.getElementById('sl-empty').textContent=240-rooms.length;syncMode()}
 function showRoomInfo(o){const root=document.getElementById('sl-room-info');const row=typeof db!=='undefined'&&Array.isArray(db.rooms)?db.rooms.find(r=>r.residenceId===layoutResidence&&String(r.number)===String(o.id)):null;const safe=v=>String(v==null?'':v).replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));if(!row){root.innerHTML='<div class="sl-info-shade"><section class="sl-info-card"><button class="sl-info-close" id="sl-info-close">إغلاق ✕</button><h3>الغرفة '+safe(o.id)+'</h3><div class="sl-info-empty">لا يوجد ملف مسجل لهذه الغرفة في '+(layoutResidence==='res2'?'الإقامة الثانية':'الإقامة الأولى')+'. أضف بياناتها من قسم الغرف أولاً.</div></section></div>';root.style.display='block';root.querySelector('#sl-info-close').onclick=()=>root.style.display='none';return}const people=(row.people||[]).map(x=>String(x||'').trim()).filter(Boolean),expected=row.kind==='responsible'?1:2,notes=(db.notes||[]).filter(n=>n.roomId===row.id).length,dist=(db.distributions||[]).filter(d=>d.roomId===row.id).length,checks=Object.values(db.cleaningChecks||{}).reduce((sum,m)=>sum+Object.keys(m&&m[row.id]||{}).length,0),bags=Object.values(db.bagDistribution||{}).reduce((sum,days)=>sum+Object.values(days||{}).filter(slot=>slot&&Object.prototype.hasOwnProperty.call(slot,row.id)).length,0);root.innerHTML='<div class="sl-info-shade"><section class="sl-info-card"><button class="sl-info-close" id="sl-info-close">إغلاق ✕</button><h3>'+safe(row.residenceName||'الإقامة')+' · الغرفة '+safe(row.number)+'</h3><div class="sl-info-sub">ملف الغرفة المرتبط بالمخطط المحفوظ</div><div class="sl-info-grid"><div class="sl-info-item"><small>حالة التشغيل</small><b>'+(row.status==='open'?'مفتوحة':'مغلقة')+'</b></div><div class="sl-info-item"><small>الإشغال</small><b>'+(people.length===0?'فارغة':people.length>=expected?'ممتلئة':'مشغولة جزئياً')+'</b></div><div class="sl-info-item"><small>نوع الغرفة</small><b>'+(row.kind==='responsible'?'عامل واحد':'عاملان')+'</b></div><div class="sl-info-item"><small>التقارير</small><b>'+notes+'</b></div><div class="sl-info-item"><small>التوزيعات</small><b>'+(dist+bags)+'</b></div><div class="sl-info-item"><small>سجلات الاستلام</small><b>'+checks+'</b></div></div><div class="sl-info-people"><b>أسماء المقيمين</b><br>'+(people.length?people.map(safe).join('، '):'لا يوجد مقيم مسجل حالياً')+'</div><button class="sl-info-open" id="sl-info-open">فتح ملف الغرفة بالكامل</button></section></div>';root.style.display='block';root.querySelector('#sl-info-close').onclick=()=>root.style.display='none';root.querySelector('.sl-info-shade').addEventListener('click',e=>{if(e.target.classList.contains('sl-info-shade'))root.style.display='none'});root.querySelector('#sl-info-open').onclick=()=>{root.style.display='none';panel.classList.remove('open');if(typeof selectedRoom!=='undefined')selectedRoom=row.id;if(typeof selectedResidence!=='undefined')selectedResidence=layoutResidence;if(typeof tab!=='undefined')tab='rooms';if(typeof search!=='undefined')search='';if(typeof render==='function')render()}}
 function point(e){const p=svg.createSVGPoint();p.x=e.clientX;p.y=e.clientY;const m=svg.getScreenCTM();const q=p.matrixTransform(m.inverse());return{x:q.x,y:q.y}}
 function add(c,r){if(c<0||c>=COLS||r<0||r>=ROWS||occupied(c,r))return false;snapshot();rooms.push({id:nextId++,c,r});render();persist();return true}
 function nearest(x,y,id){let best=null,dist=Infinity;for(let r=0;r<ROWS;r++)for(let c=0;c<COLS;c++)if(!occupied(c,r,id)){const [cx,cy]=center(c,r),d=(cx-x)**2+(cy-y)**2;if(d<dist){dist=d;best={c,r}}}return best}
 launch.addEventListener('click',()=>{load();render();panel.classList.add('open')});
 document.getElementById('sl-close').onclick=()=>panel.classList.remove('open');
 grid.addEventListener('click',e=>{if(!addMode)return;const c=Number(e.target.dataset.c),r=Number(e.target.dataset.r);if(!Number.isInteger(c)||!Number.isInteger(r))return;if(add(c,r)){addMode=false;document.getElementById('sl-add').textContent='＋ إضافة غرفة'}else hint('الخانة مشغولة؛ اختر خانة أخرى.')});
 layer.addEventListener('click',e=>{if(!isSaved)return;const g=e.target.closest('.sl-room');if(!g)return;const o=rooms.find(x=>x.id===Number(g.dataset.id));if(o)showRoomInfo(o)});
 layer.addEventListener('pointerdown',e=>{if(isSaved)return;const g=e.target.closest('.sl-room');if(!g)return;e.preventDefault();const id=Number(g.dataset.id),o=rooms.find(x=>x.id===id);if(!o)return;if(deleteMode){snapshot();rooms=rooms.filter(x=>x.id!==id);deleteMode=false;render();persist();hint('حُذفت الغرفة وحُفظ التعديل.');return}if(addMode)return;snapshot();const p=point(e),c=center(o.c,o.r);drag={id,oldC:o.c,oldR:o.r,dx:p.x-c[0],dy:p.y-c[1]};try{svg.setPointerCapture(e.pointerId)}catch(_){}});
 svg.addEventListener('pointermove',e=>{if(!drag)return;const p=point(e),g=layer.querySelector('[data-id="'+drag.id+'"]');if(g)g.setAttribute('transform',`translate(${p.x-drag.dx},${p.y-drag.dy})`)});
 function finish(e){if(!drag)return;const p=point(e),spot=nearest(p.x-drag.dx,p.y-drag.dy,drag.id),o=rooms.find(x=>x.id===drag.id);if(o&&spot){o.c=spot.c;o.r=spot.r;render();persist();hint('تم تحريك الغرفة وحفظ موقعها.')}else{if(o){o.c=drag.oldC;o.r=drag.oldR}render();hint('لا توجد خانة فارغة مناسبة.')}drag=null}
 svg.addEventListener('pointerup',finish);svg.addEventListener('pointercancel',finish);
 document.getElementById('sl-save-plan').onclick=async()=>{if(isSaved){isSaved=false;await persist();render();hint('تم فتح وضع تعديل المخطط.');return}if(!rooms.length){hint('أضف الغرف إلى المخطط أولاً ثم اضغط حفظ المخطط.');return}isSaved=true;const ok=await persist();if(!ok)isSaved=false;render();if(ok)hint('تم حفظ المخطط. اضغط على أيقونة أي غرفة لعرض معلوماتها.')};
 document.getElementById('sl-add').onclick=()=>{deleteMode=false;addMode=!addMode;document.getElementById('sl-add').textContent=addMode?'إلغاء الإضافة':'＋ إضافة غرفة';hint(addMode?'اختر خانة فارغة لإضافة غرفة.':'تم إلغاء الإضافة.')};
 document.getElementById('sl-delete').onclick=()=>{addMode=false;deleteMode=!deleteMode;hint(deleteMode?'المس الغرفة التي تريد حذفها.':'تم إلغاء الحذف.')};
 document.getElementById('sl-undo').onclick=()=>{const s=history.pop();if(!s){hint('لا توجد خطوة للتراجع.');return}rooms=s.rooms;nextId=s.nextId;render();persist()};
 document.getElementById('sl-reset').onclick=()=>{if(!confirm('هل تريد حذف جميع الغرف من المخطط؟'))return;snapshot();rooms=[];nextId=1;render();persist()};
 document.getElementById('sl-png').onclick=()=>{const copy=svg.cloneNode(true);copy.setAttribute('width','1200');copy.setAttribute('height','720');const blob=new Blob([new XMLSerializer().serializeToString(copy)],{type:'image/svg+xml'}),url=URL.createObjectURL(blob),img=new Image();img.onload=()=>{const c=document.createElement('canvas');c.width=1200;c.height=720;const ctx=c.getContext('2d');ctx.fillStyle='#101010';ctx.fillRect(0,0,1200,720);ctx.drawImage(img,0,0);URL.revokeObjectURL(url);c.toBlob(b=>{if(!b){hint('تعذر إنشاء الصورة.');return}const a=document.createElement('a'),u=URL.createObjectURL(b);a.href=u;a.download='SARPI-residence-plan.png';a.click();setTimeout(()=>URL.revokeObjectURL(u),2500);hint('تم تجهيز صورة PNG.')},'image/png')};img.onerror=()=>{URL.revokeObjectURL(url);hint('تعذر إنشاء الصورة في هذا الجهاز.')};img.src=url};
 build();load();render();
})();
</script>
"""
suffix="</script></body></html>"
trailing = s[len(s.rstrip()):]
s = s.rstrip()
if not s.endswith(suffix):
    raise SystemExit("Expected final HTML script/body closure was not found; refusing unsafe insertion.")
s=s[:-len(suffix)] + "</script>" + feature + "\n</body></html>" + trailing
html.write_text(s,encoding="utf-8")
print("PASS: in-app editable residence planner installed; data stored in db.roomLayout via app save().")
g=Path("app/build.gradle")
b=g.read_text(encoding="utf-8")
m=re.search(r"versionCode\s+(\d+)",b)
if not m: raise SystemExit("APK versionCode not found")
b=b[:m.start(1)]+str(int(m.group(1))+1)+b[m.end(1):]
vm=re.search(r"versionName\s+['\"]([^'\"]+)['\"]",b)
if not vm: raise SystemExit("APK versionName not found")
parts=vm.group(1).split(".")
try: parts[-1]=str(int(parts[-1])+1)
except: parts.append("1")
b=b[:vm.start(1)]+ ".".join(parts)+b[vm.end(1):]
g.write_text(b,encoding="utf-8")
