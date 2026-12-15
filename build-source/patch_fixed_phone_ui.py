from pathlib import Path
import re

p = Path("app/src/main/assets/index.html")
s = p.read_text(encoding="utf-8")

# Keep the WebView fitted to a phone-sized viewport and prevent page zoom.
meta = '<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover">'
if meta not in s:
    raise SystemExit("Expected fixed mobile viewport declaration was not found.")

css = r"""
/* SARPI RoomCare 2.9 — fixed phone canvas and compact luxury room tiles */
html, body {
  width: 100%;
  max-width: 100%;
  overflow-x: hidden;
  touch-action: pan-y;
  -webkit-text-size-adjust: 100%;
  text-size-adjust: 100%;
}
.app {
  width: 100%;
  max-width: 430px;
  min-height: 100vh;
  min-height: 100dvh;
  margin-left: auto;
  margin-right: auto;
  overflow-x: clip;
}
.rooms {
  grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
  gap: 8px !important;
}
.room {
  min-width: 0;
  padding: 10px !important;
  border-radius: 14px !important;
}
.room .roomicon {
  width: 29px !important;
  height: 29px !important;
  min-width: 29px;
  border-radius: 9px !important;
  border: 1px solid rgba(211,177,105,.42) !important;
  background: linear-gradient(145deg,#302817,#171d26) !important;
  color: #e3c27c !important;
  box-shadow: inset 0 1px rgba(255,255,255,.12), 0 3px 9px rgba(0,0,0,.22) !important;
}
.room .roomicon .icon {
  width: 16px !important;
  height: 16px !important;
}
.room h3 {
  font-size: 13px !important;
  margin: 8px 0 4px !important;
}
.room p {
  font-size: 10px !important;
  line-height: 1.55 !important;
}
.roomfoot {
  margin-top: 8px !important;
  padding-top: 7px !important;
  font-size: 9px !important;
}
@media (min-width: 600px) {
  .app { max-width: 430px !important; }
  .rooms { grid-template-columns: repeat(2,minmax(0,1fr)) !important; }
}
"""
if "SARPI RoomCare 2.9 — fixed phone canvas" not in s:
    if "</style>" not in s:
        raise SystemExit("CSS insertion point not found.")
    s = s.replace("</style>", css + "\n</style>", 1)

p.write_text(s, encoding="utf-8")

# Release metadata: this is an in-place update over version 2.8.
g = Path("app/build.gradle")
build = g.read_text(encoding="utf-8")
if "versionName '2.8'" not in build:
    raise SystemExit("Expected version 2.8 anchor missing; refusing to alter release metadata.")
build = build.replace("versionName '2.8'", "versionName '2.9'", 1)
m = re.search(r"versionCode\s+\d+", build)
if not m:
    raise SystemExit("APK versionCode not found.")
build = build[:m.start()] + "versionCode 2900" + build[m.end():]
g.write_text(build, encoding="utf-8")

print("PASS: phone viewport remains fixed at 1x with zoom disabled")
print("PASS: app canvas constrained to 430px phone width")
print("PASS: room tiles retain a two-column phone layout")
print("PASS: compact 29px luxury room icons installed")
print("PASS: release metadata set to 2.9 / 2900")
