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
#sarpi-layout-overlay .sl-stats{display:flex;justify-content:space-between;color:#c9b77f;font-size:12px;margin:8px 0}
</style>
<button id="sarpi-layout-launch" type="button">▦ مخطط الإقامة</button>
<section id="sarpi-layout-overlay" aria-label="مخطط الإقامة الذكي">
 <div class="sl-head"><div><div class="sl-title">مخطط الإقامة الذكي</div><div class="sl-hint">تعديل مباشر داخل تطبيق SARPI</div></div><button class="sl-btn" id="sl-close">إغلاق ✕</button></div>
 <div class="sl-tools">
  <button class="sl-btn" id="sl-add">＋ إضافة غرفة</button><button class="sl-btn" id="sl-delete">⌫ حذف غرفة</button><button class="sl-btn" id="sl-undo">↶ تراجع</button><button class="sl-btn" id="sl-reset">إعادة ضبط</button><button class="sl-btn" id="sl-png">حفظ صورة PNG</button>
 </div>
 <div class="sl-hint" id="sl-hint">أضف غرفة بالضغط على خانة فارغة، أو المس غرفة واسحبها مباشرة. تُحفظ التعديلات في بيانات التطبيق.</div>
 <svg id="sl-svg" viewBox="0 0 600 360" xmlns="http://www.w3.org/2000/svg" aria-label="شبكة الإقامة 20 في 12">
  <rect x="8" y="8" width="584" height="344" fill="none" stroke="#b18a3b" stroke-width="2"/>
  <g id="sl-grid"></g><g id="sl-rooms"></g>
  <g><rect x="578" y="267" width="14" height="48" fill="#101010" stroke="#d0aa56" stroke-width="1.5"/><path d="M580 267 L560 267 A20 20 0 0 0 580 287" fill="none" stroke="#d0aa56" stroke-width="1.2"/><text x="551" y="300" fill="#d0aa56" font-size="9" text-anchor="middle">المدخل</text></g>
 </svg>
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
 const state=()=>({rooms:JSON.parse(JSON.stringify(rooms)),nextId});
 async function persist(){try{if(typeof db==='undefined')throw Error('app state unavailable');db.roomLayout=state();if(typeof save==='function')await save();hint('تم حفظ المخطط داخل بيانات التطبيق.')}catch(e){console.error(e);hint('تعذر حفظ المخطط في بيانات التطبيق.');}}
 function load(){try{if(typeof db!=='undefined'&&db.roomLayout&&Array.isArray(db.roomLayout.rooms)){rooms=db.roomLayout.rooms;nextId=Math.max(Number(db.roomLayout.nextId)||1,...rooms.map(x=>Number(x.id)+1));}}catch(e){console.warn(e)}}
 const snapshot=()=>history.push(state());
 const center=(c,r)=>[X+(c+.5)*CW,Y+(r+.5)*CH];
 const occupied=(c,r,except)=>rooms.some(o=>o.id!==except&&o.c===c&&o.r===r);
 function build(){grid.innerHTML='';for(let r=0;r<ROWS;r++)for(let c=0;c<COLS;c++){let q=document.createElementNS(NS,'rect');q.setAttribute('x',X+c*CW);q.setAttribute('y',Y+r*CH);q.setAttribute('width',CW);q.setAttribute('height',CH);q.setAttribute('class','sl-cell');q.dataset.c=c;q.dataset.r=r;grid.appendChild(q)}}
 function render(){layer.innerHTML='';rooms.forEach(o=>{const [x,y]=center(o.c,o.r),g=document.createElementNS(NS,'g');g.setAttribute('class','sl-room');g.dataset.id=o.id;g.setAttribute('transform',`translate(${x},${y})`);let r=document.createElementNS(NS,'rect');r.setAttribute('x',-10);r.setAttribute('y',-10);r.setAttribute('width',20);r.setAttribute('height',20);let t=document.createElementNS(NS,'text');t.textContent=o.id;g.append(r,t);layer.appendChild(g)});document.getElementById('sl-count').textContent=rooms.length;document.getElementById('sl-empty').textContent=240-rooms.length}
 function point(e){const p=svg.createSVGPoint();p.x=e.clientX;p.y=e.clientY;const m=svg.getScreenCTM();const q=p.matrixTransform(m.inverse());return{x:q.x,y:q.y}}
 function add(c,r){if(c<0||c>=COLS||r<0||r>=ROWS||occupied(c,r))return false;snapshot();rooms.push({id:nextId++,c,r});render();persist();return true}
 function nearest(x,y,id){let best=null,dist=Infinity;for(let r=0;r<ROWS;r++)for(let c=0;c<COLS;c++)if(!occupied(c,r,id)){const [cx,cy]=center(c,r),d=(cx-x)**2+(cy-y)**2;if(d<dist){dist=d;best={c,r}}}return best}
 launch.addEventListener('click',()=>{load();render();panel.classList.add('open')});
 document.getElementById('sl-close').onclick=()=>panel.classList.remove('open');
 grid.addEventListener('click',e=>{if(!addMode)return;const c=Number(e.target.dataset.c),r=Number(e.target.dataset.r);if(!Number.isInteger(c)||!Number.isInteger(r))return;if(add(c,r)){addMode=false;document.getElementById('sl-add').textContent='＋ إضافة غرفة'}else hint('الخانة مشغولة؛ اختر خانة أخرى.')});
 layer.addEventListener('pointerdown',e=>{const g=e.target.closest('.sl-room');if(!g)return;e.preventDefault();const id=Number(g.dataset.id),o=rooms.find(x=>x.id===id);if(!o)return;if(deleteMode){snapshot();rooms=rooms.filter(x=>x.id!==id);deleteMode=false;render();persist();hint('حُذفت الغرفة وحُفظ التعديل.');return}if(addMode)return;snapshot();const p=point(e),c=center(o.c,o.r);drag={id,oldC:o.c,oldR:o.r,dx:p.x-c[0],dy:p.y-c[1]};try{svg.setPointerCapture(e.pointerId)}catch(_){}});
 svg.addEventListener('pointermove',e=>{if(!drag)return;const p=point(e),g=layer.querySelector('[data-id="'+drag.id+'"]');if(g)g.setAttribute('transform',`translate(${p.x-drag.dx},${p.y-drag.dy})`)});
 function finish(e){if(!drag)return;const p=point(e),spot=nearest(p.x-drag.dx,p.y-drag.dy,drag.id),o=rooms.find(x=>x.id===drag.id);if(o&&spot){o.c=spot.c;o.r=spot.r;render();persist();hint('تم تحريك الغرفة وحفظ موقعها.')}else{if(o){o.c=drag.oldC;o.r=drag.oldR}render();hint('لا توجد خانة فارغة مناسبة.')}drag=null}
 svg.addEventListener('pointerup',finish);svg.addEventListener('pointercancel',finish);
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
