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
VIOLATION_COOLDOWN_SECONDS = 15.0  # Cooldown webcam live (file video otomatis dedup 1x per pemutaran)
MIN_CONSECUTIVE_VIOLATION_FRAMES = 3  # Wajib konsisten 3 frame inferensi berturut-turut sebelum dicatat

# Nilai Ambang Batas Confidence (Dikalibrasi berdasarkan distribusi aktual best.pt)
CONF_THRESHOLD_HELMET_POSITIVE = 0.55  # Helm keselamatan asli berada di rentang 0.63-0.85
CONF_THRESHOLD_VEST_POSITIVE = 0.48    # Kepatuhan rompi keselamatan
CONF_THRESHOLD_POSITIVE = 0.50         # Nilai default kepatuhan umum
CONF_THRESHOLD_NO_HELMET = 0.32        # Pelanggaran tanpa helm (CCTV & webcam berada di 0.32-0.65)
CONF_THRESHOLD_NO_VEST = 0.55          # Pelanggaran tanpa rompi (dilengkapi Torso Visibility Guard)
CONF_THRESHOLD_NEGATIVE = 0.40         # Fallback threshold negatif umum
CONF_THRESHOLD_PERSON = 0.50
CONF_THRESHOLD_ITEM = 0.45

# Resolusi konflik overlap (IoU) antara kelas positif vs negatif
CONFLICT_IOU_THRESHOLD = 0.30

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
