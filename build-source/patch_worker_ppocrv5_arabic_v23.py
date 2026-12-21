from pathlib import Path
import hashlib
import re
import shutil
import subprocess

ROOT = Path(".")
HTML = ROOT / "app/src/main/assets/index.html"
BRIDGE = ROOT / "app/src/main/java/com/sarpi/roomcare/PaddleCardOcrBridge.kt"
GRADLE = ROOT / "app/build.gradle"
MODEL_ROOT = ROOT / "app/src/main/assets/models"
V5_ROOT = MODEL_ROOT / "ppocrv5"
OLD_ROOT = MODEL_ROOT / "ppocrv6"
MARKER = "SARPI-WORKER-PPOCRV5-ARABIC-MOBILE-V23"

html = HTML.read_text(encoding="utf-8")
if MARKER in html:
    raise SystemExit("PP-OCRv5 V23 is already applied.")
if "SARPI-WORKER-PADDLE-OCR-V6-SMALL-V18" not in html:
    raise SystemExit("Expected V18 OCR base marker is missing.")
if not BRIDGE.is_file():
    raise SystemExit("PaddleCardOcrBridge.kt is missing.")

def fetch(url, destination, minimum, expected_sha256=None):
    destination.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        "curl", "-fL", "--retry", "5", "--retry-delay", "2",
        "--connect-timeout", "30", "--max-time", "600",
        url, "-o", str(destination)
    ], check=True)
    if not destination.is_file() or destination.stat().st_size < minimum:
        raise SystemExit("Downloaded OCR model is incomplete: " + str(destination))
    digest = hashlib.sha256(destination.read_bytes()).hexdigest()
    if expected_sha256 and digest.lower() != expected_sha256.lower():
        raise SystemExit("OCR model SHA256 mismatch: " + str(destination))
    print("MODEL " + str(destination) + " bytes=" + str(destination.stat().st_size) + " sha256=" + digest)

# Official PaddlePaddle PP-OCRv5 mobile detector and Arabic recognizer ONNX exports.
# The Arabic recognizer dictionary includes Arabic, Latin letters, and French diacritics.
# No second Latin recognition model is loaded, keeping runtime memory and inference lean.
det = V5_ROOT / "det/inference.onnx"
rec = V5_ROOT / "rec/inference.onnx"
rec_config = V5_ROOT / "rec/inference.yml"

fetch(
    "https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_det_onnx/resolve/main/inference.onnx",
    det, 4_000_000,
    "a431985659dc921974177a95adcfbb90fd9e51989a5e04d70d0b75f597b6e61d",
)
fetch(
    "https://huggingface.co/PaddlePaddle/arabic_PP-OCRv5_mobile_rec_onnx/resolve/14aaedcd75825982689ecf5cd64ab33ee083215a/inference.onnx",
    rec, 7_000_000,
)
fetch(
    "https://huggingface.co/PaddlePaddle/arabic_PP-OCRv5_mobile_rec_onnx/resolve/14aaedcd75825982689ecf5cd64ab33ee083215a/inference.yml",
    rec_config, 5_000,
)
config_text = rec_config.read_text(encoding="utf-8")
if "PostProcess:" not in config_text or "character_dict:" not in config_text or "arabic_PP-OCRv5_mobile_rec" not in config_text:
    raise SystemExit("PP-OCRv5 Arabic recognizer configuration is invalid.")

# Reuse the existing native Android ONNX Runtime/PaddleOCR bridge; only swap the models.
bridge_text = BRIDGE.read_text(encoding="utf-8")
old_paths = [
    'detModelAssetPath = "models/ppocrv6/det/inference.onnx"',
    'recModelAssetPath = "models/ppocrv6/rec/inference.onnx"',
    'recConfigAssetPath = "models/ppocrv6/rec/inference.yml"',
]
new_paths = [
    'detModelAssetPath = "models/ppocrv5/det/inference.onnx"',
    'recModelAssetPath = "models/ppocrv5/rec/inference.onnx"',
    'recConfigAssetPath = "models/ppocrv5/rec/inference.yml"',
]
for old, new in zip(old_paths, new_paths):
    if bridge_text.count(old) != 1:
        raise SystemExit("Expected V18 model path not found exactly once: " + old)
    bridge_text = bridge_text.replace(old, new, 1)

# Use PP-OCRv5's recommended detector thresholds while retaining 4 CPU threads
# and the same asynchronous, on-device inference bridge.
bridge_text = bridge_text.replace("detThresh = 0.28f", "detThresh = 0.30f", 1)
bridge_text = bridge_text.replace("detBoxThresh = 0.55f", "detBoxThresh = 0.60f", 1)
if "PaddleOCR.create(" not in bridge_text or "EngineConfig(numThreads = 4)" not in bridge_text:
    raise SystemExit("The existing on-device OCR bridge changed unexpectedly.")
BRIDGE.write_text(bridge_text, encoding="utf-8")

# Update the engine label without changing the card-field parser or UI workflow.
replacements = {
    "PaddleOCR PP-OCRv6 small focused crop": "PaddleOCR PP-OCRv5 Arabic Mobile focused crop",
    "PaddleOCR PP-OCRv6 small": "PaddleOCR PP-OCRv5 Arabic Mobile",
    "PaddleOCR PP-OCRv6 focused crop": "PaddleOCR PP-OCRv5 Arabic Mobile focused crop",
    "PaddleOCR PP-OCRv6 name crop": "PaddleOCR PP-OCRv5 Arabic Mobile name crop",
    "SARPI-WORKER-PADDLE-OCR-V6-SMALL-V18": MARKER,
}
for old, new in replacements.items():
    html = html.replace(old, new)

if "PaddleOCR PP-OCRv5 Arabic Mobile" not in html:
    raise SystemExit("The OCR engine label was not updated.")
HTML.write_text(html, encoding="utf-8")

# Ensure the retired V6 models are not packaged alongside V5.
if OLD_ROOT.exists():
    shutil.rmtree(OLD_ROOT)

# Pin a compatible Android release number while preserving the existing app ID/signing setup.
g = GRADLE.read_text(encoding="utf-8")
code_match = re.search(r"\bversionCode\s+(\d+)", g)
if not code_match:
    raise SystemExit("Could not find Android versionCode.")
g = g[:code_match.start(1)] + "4015" + g[code_match.end(1):]
name_match = re.search(r"\bversionName\s+['\"]([^'\"]+)['\"]", g)
if not name_match:
    raise SystemExit("Could not find Android versionName.")
g = g[:name_match.start(1)] + "4.8.7" + g[name_match.end(1):]
GRADLE.write_text(g, encoding="utf-8")

# Final source assertions before Gradle is allowed to start.
verify = [
    ("V5 detector is bundled", det.is_file() and det.stat().st_size > 4_000_000),
    ("V5 Arabic/Latin recognizer is bundled", rec.is_file() and rec.stat().st_size > 7_000_000),
    ("Arabic recognizer config is bundled", rec_config.is_file()),
    ("Bridge points only to V5 models", "models/ppocrv5/" in bridge_text and "models/ppocrv6/" not in bridge_text),
    ("V6 model folder removed", not OLD_ROOT.exists()),
    ("V23 marker present", MARKER in HTML.read_text(encoding="utf-8")),
    ("Release version is 4.8.7", "versionName '4.8.7'" in GRADLE.read_text(encoding="utf-8")),
]
for label, okay in verify:
    print(("PASS" if okay else "FAIL") + ": " + label)
    if not okay:
        raise SystemExit("PP-OCRv5 integration validation failed: " + label)

print("PASS: PP-OCRv5 Arabic Mobile is bundled for local Android OCR.")
print("MODEL_TOTAL_BYTES=" + str(det.stat().st_size + rec.stat().st_size))
print("RELEASE_VERSION=4.8.7")
