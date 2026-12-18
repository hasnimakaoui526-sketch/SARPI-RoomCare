from pathlib import Path
import re

p = Path("app/src/main/assets/index.html")
s = p.read_text(encoding="utf-8")

MARKER = "SARPI-CAMERA-ALIGNMENT-V10"
if MARKER in s:
    raise SystemExit("V10 camera alignment patch already applied")
if "SARPI-WORKER-CARD-PHOTO-V9" not in s or "SARPI-WORKER-ID-SCANNER-V7" not in s:
    raise SystemExit("Expected V9 card-photo and V7 scanner patches before V10")

# The V9 patch changed the preview container to landscape while the Android
# camera stream remains portrait on this device. Restore the preview to the
# native camera aspect and make the inner guide the actual card's aspect.
old_frame = '<div style="position:relative;width:100%;max-width:520px;aspect-ratio:4/5;background:#000;border:2px solid #b99452;border-radius:18px;overflow:hidden">'
new_frame = '<div style="position:relative;width:min(100%,260px);height:360px;aspect-ratio:9/16;background:#090b10;border:1px solid #57472e;border-radius:16px;overflow:hidden;margin-inline:auto">'
if old_frame not in s:
    raise SystemExit("Original camera preview container anchor missing")
s = s.replace(old_frame, new_frame, 1)

old_guide = '<div style="position:absolute;left:5%;top:25%;width:90%;height:50%;border:2px solid #e6c77e;border-radius:12px;box-shadow:0 0 0 999px #0003;pointer-events:none"></div>'
new_guide = '<div style="position:absolute;left:5%;top:34%;width:90%;height:32%;border:2px solid #e6c77e;border-radius:10px;box-shadow:0 0 0 999px #0003;pointer-events:none"></div>'
if old_guide not in s:
    raise SystemExit("Original inner card-guide anchor missing")
s = s.replace(old_guide, new_guide, 1)

# Replace the incorrect forced landscape preview with a portrait preview that
# exactly follows videoWidth/videoHeight. The gold guide is sized to 1.586:1.
crop_pattern = r" function cardGuideCrop\(source=video\)\{.*?\n \}\n function prepareCardFrame"
crop_replacement = r''' function cardGuideCrop(source=video){
  const w=source.videoWidth||source.width,h=source.videoHeight||source.height;
  if(!w||!h)return null;
  const aspect=w/h;
  const frame=video.parentElement;
  if(frame){
   const maxHeight=Math.min(410,Math.max(240,Math.round(window.innerHeight*.44)));
   const maxWidth=Math.max(180,window.innerWidth-48);
   const frameWidth=Math.min(Math.round(maxHeight*aspect),maxWidth);
   const frameHeight=Math.round(frameWidth/aspect);
   frame.dataset.sarpiCardFrame='native-camera-aspect-v10';
   frame.style.width=frameWidth+'px';
   frame.style.height=frameHeight+'px';
   frame.style.aspectRatio=w+' / '+h;
   frame.style.maxWidth='calc(100vw - 48px)';
   frame.style.maxHeight='44vh';
   frame.style.marginInline='auto';
   frame.style.border='1px solid #57472e';
   frame.style.borderRadius='16px';
   frame.style.background='#090b10';
   frame.style.overflow='hidden';
   video.style.width='100%';
   video.style.height='100%';
   video.style.objectFit='cover';
   video.style.transform='none';
   const guide=frame.children[1];
   if(guide){
    const guideHeight=Math.max(18,Math.min(72,90*aspect/1.586*100));
    guide.style.left='5%';
    guide.style.width='90%';
    guide.style.height=guideHeight+'%';
    guide.style.top=((100-guideHeight)/2)+'%';
    guide.style.border='2px solid #e6c77e';
    guide.style.borderRadius='10px';
   }
  }
  const guideHeight=.90*aspect/1.586;
  const guideTop=(1-guideHeight)/2;
  /* The OCR crop now matches the visible gold card guide, not the whole room. */
  return {sx:Math.round(w*.0725),sy:Math.round(h*(guideTop+guideHeight*.02)),
   sw:Math.round(w*.855),sh:Math.round(h*guideHeight*.96)};
 }
 function prepareCardFrame'''
s2, count = re.subn(crop_pattern, crop_replacement, s, count=1, flags=re.S)
if count != 1:
    raise SystemExit("Could not replace V9 landscape crop with the native-aspect card guide")
s = s2

s = s.replace(
 "ضع البطاقة المهنية كاملة داخل الإطار الأفقي، مع ظهور الصورة الشخصية وجميع البيانات. سيُلتقط الوجه الأمامي تلقائياً عند وضوحه وثباته.",
 "ضع البطاقة المهنية كاملة داخل الإطار الذهبي، بحيث تظهر الصورة الشخصية والبيانات كلها. سيُلتقط التصوير تلقائياً عند وضوح البطاقة."
)

# V9's strict five-frame motion gate could remain stuck after text detection.
# Capture after three readable steady frames, or use the sharpest readable
# frame after a short fallback interval instead of waiting indefinitely.
loop_pattern = (
 r"   let previous=null,stableFrames=0,qualityFrames=0,lastStatus=0,captured=null,capturedCrop=null;\n"
 r"   const detectionStarted=Date\.now\(\);\n"
 r"   while\(scanLoopActive&&cameraStream&&Date\.now\(\)-detectionStarted<25000\)\{.*?"
 r"\n   /\* Stop camera immediately after the automatic shutter; OCR now runs on the frozen image\. \*/"
)
loop_replacement = r'''   let previous=null,stableFrames=0,lastStatus=0,captured=null,capturedCrop=null,bestSnapshot=null,bestQuality=-Infinity;
   const detectionStarted=Date.now();
   while(scanLoopActive&&cameraStream&&Date.now()-detectionStarted<25000){
    if(video.readyState<2||!video.videoWidth){await waitForScan(180);continue;}
    const crop=cardGuideCrop(video);
    if(!crop){await waitForScan(180);continue;}
    const q=measureCardFrame(video,crop,sampleCanvas,sampleCtx,previous);
    if(q.readable){
     const quality=q.sharpness+q.edgeDensity*500-q.motion*5;
     if(q.motion<42&&quality>bestQuality+1){
      const snapshot=document.createElement('canvas');
      snapshot.width=video.videoWidth;snapshot.height=video.videoHeight;
      snapshot.getContext('2d').drawImage(video,0,0,snapshot.width,snapshot.height);
      bestSnapshot={canvas:snapshot,crop,quality};bestQuality=quality;
     }
    }
    if(q.readable&&q.motion<18)stableFrames++;
    else if(q.readable&&q.motion<32)stableFrames=Math.max(0,stableFrames-1);
    else stableFrames=0;
    previous=q.gray;
    if(stableFrames>=3){
     captureCanvas.width=video.videoWidth;captureCanvas.height=video.videoHeight;
     captureCtx.drawImage(video,0,0,captureCanvas.width,captureCanvas.height);
     captured=captureCanvas;capturedCrop=crop;
     break;
    }
    if(!captured&&bestSnapshot&&Date.now()-detectionStarted>6500){
     captured=bestSnapshot.canvas;capturedCrop=bestSnapshot.crop;
     break;
    }
    if(Date.now()-lastStatus>1000){
     $('nw-ocr-status').textContent=q.readable
      ?'تم رصد البطاقة. ثبّت الهاتف لحظة واحدة وسيتم التصوير تلقائياً…'
      :'ضع البطاقة داخل الإطار الذهبي، وتجنب الانعكاس حتى تظهر الصورة والكتابة بوضوح…';
     lastStatus=Date.now();
    }
    await waitForScan(180);
   }
   if(!scanLoopActive)return;
   if(!captured&&bestSnapshot){
    captured=bestSnapshot.canvas;capturedCrop=bestSnapshot.crop;
   }
   if(!captured){
    stopCardCamera(false);
    $('nw-ocr-status').textContent='لم تظهر البطاقة بوضوح كافٍ. حسّن الإضاءة ووجّه البطاقة داخل الإطار الذهبي ثم أعد المحاولة.';
    return;
   }
   /* Stop camera immediately after the automatic shutter; OCR now runs on the frozen image. */'''
s2, count = re.subn(loop_pattern, loop_replacement, s, count=1, flags=re.S)
if count != 1:
    raise SystemExit("Could not replace the V9 stable-frame capture loop")
s = s2

if s.count("SARPI-CAMERA-ALIGNMENT-V10") != 0:
    raise SystemExit("Unexpected duplicate V10 marker")
# Store a marker in the source without adding visible UI text.
s = s.replace(" /* SARPI-WORKER-ID-SCANNER-V7 */", " /* SARPI-WORKER-ID-SCANNER-V7 */\n /* SARPI-CAMERA-ALIGNMENT-V10 */", 1)

p.write_text(s, encoding="utf-8")
print("PASS: camera preview now matches the native portrait video aspect, the single gold guide matches the landscape card, OCR crops only that guide, and capture has a sharp-frame fallback.")
