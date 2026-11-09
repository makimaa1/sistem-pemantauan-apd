"""
Konfigurasi sistem, path absolut berbasis pathlib, dan parameter deteksi APD.
"""

from pathlib import Path

# Direktori Utama
BASE_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BASE_DIR / "models"
STATIC_DIR = BASE_DIR / "static"
CAPTURES_DIR = STATIC_DIR / "captures"
UPLOADS_DIR = STATIC_DIR / "uploads"
TEMPLATES_DIR = BASE_DIR / "templates"
DB_PATH = BASE_DIR / "apd_monitor.db"

# Pastikan folder esensial otomatis dibuat saat inisialisasi
MODELS_DIR.mkdir(parents=True, exist_ok=True)
CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

# Path Model YOLOv8
BEST_MODEL_PATH = MODELS_DIR / "best.pt"
FALLBACK_MODEL_PATH = "yolov8n.pt"

# Parameter Deteksi & Video
MAX_FRAME_WIDTH = 960
INFERENCE_STRIDE = 2
VIOLATION_COOLDOWN_SECONDS = 5.0

# Nilai Ambang Batas Confidence
CONF_THRESHOLD_HELMET_POSITIVE = 0.65  # Kepatuhan Helm minimal 65% agar topi kain/topi rimba tidak lolos
CONF_THRESHOLD_VEST_POSITIVE = 0.45    # Kepatuhan Rompi 45%
CONF_THRESHOLD_POSITIVE = 0.45         # Nilai default kepatuhan umum
CONF_THRESHOLD_NEGATIVE = 0.35         # Pelanggaran (Tanpa Helm/Rompi) sensitif di 35% agar responsif di CCTV dan webcam
CONF_THRESHOLD_PERSON = 0.45
CONF_THRESHOLD_ITEM = 0.45

# Mode Deteksi
MODE_DIRECT_CLASSES = "DIRECT_CLASSES"
MODE_BODY_ESTIMATION = "BODY_ESTIMATION"
MODE_FALLBACK_DEMO = "FALLBACK_DEMO"

# Kata Kunci Kelas Normalisasi
EXPLICIT_NEGATIVE_KEYWORDS = [
    "no hardhat", "no helmet", "without helmet",
    "no safety vest", "no vest", "without vest"
]
HELMET_POSITIVE_KEYWORDS = ["hardhat", "helmet"]
VEST_POSITIVE_KEYWORDS = ["safety vest", "vest"]

