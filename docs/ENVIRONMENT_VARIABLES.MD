# KAMUS VARIABEL LINGKUNGAN DAN KONFIGURASI SISTEM

Sistem tidak memakai variabel lingkungan atau kredensial. Seluruh konfigurasi berada di `app/config.py`:

| Variabel | Tipe Data | Nilai Default | Deskripsi Fungsional |
| :--- | :--- | :--- | :--- |
| `MAX_FRAME_WIDTH` | Integer | `960` | Lebar maksimal frame |
| `INFERENCE_STRIDE` | Integer | `2` | Inferensi setiap frame ke-n |
| `VIOLATION_COOLDOWN_SECONDS` | Float | `60.0` | Jeda pencatatan per orang dan per komponen APD |
| `CONF_THRESHOLD_POSITIVE` | Float | `0.45` | Ambang helm dan rompi |
| `CONF_THRESHOLD_NEGATIVE` | Float | `0.45` | Ambang kelas pelanggaran |
| `CONF_THRESHOLD_PERSON` | Float | `0.50` | Ambang orang |
| `CONFIRM_WINDOW` | Integer | `8` | Jumlah inferensi yang dinilai |
| `CONFIRM_HITS` | Integer | `5` | Jumlah kemunculan untuk konfirmasi |
| `TRACK_MATCH_IOU` | Float | `0.25` | IoU minimum untuk orang yang sama |
| `TRACK_MAX_AGE_SECONDS` | Float | `2.0` | Batas waktu orang hilang dari pelacakan |
| `PERSON_DEDUPE_IOU` | Float | `0.70` | IoU penggabungan kotak orang ganda |
| `MIN_PERSON_HEIGHT_PX` | Integer | `80` | Tinggi minimum untuk penilaian ketiadaan APD (Mode B) |
| `CAMERA_FAILURE_SECONDS` | Float | `3.0` | Batas sumber tidak memberi frame |
| `MAX_CONSECUTIVE_FRAME_ERRORS` | Integer | `30` | Batas kegagalan frame berturut-turut |
| `MAX_UPLOAD_BYTES` | Integer | `524288000` | Batas ukuran unggahan (500 MB) |
| `ALLOWED_HOSTS` | List | `127.0.0.1, localhost` | Host HTTP yang diterima |
| `MAX_LOG_LIMIT` | Integer | `500` | Batas parameter `limit` riwayat |
| `BEST_MODEL_PATH` | Path | `models/best.pt` | Bobot model APD |
| `FALLBACK_MODEL_PATH` | String | `yolov8n.pt` | Model cadangan |
| `DB_PATH` | Path | `apd_monitor.db` | Berkas SQLite |
