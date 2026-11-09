"""
Script helper untuk mencari dan mengunduh bobot model YOLOv8 APD/PPE publik
dari Hugging Face Hub yang WAJIB memiliki kelas Helm (Hardhat/Helmet)
DAN Rompi (Vest/Safety Vest).
Menyimpan model final ke models/best.pt.
"""

from pathlib import Path
import shutil
import sys
import tempfile


def download_ppe_model(force: bool = True) -> bool:
    models_dir = Path(__file__).resolve().parent / "models"
    models_dir.mkdir(parents=True, exist_ok=True)
    target_path = models_dir / "best.pt"

    print("[INFO] Memulai pencarian model YOLOv8 APD dengan kelas Helm DAN Rompi...")

    # Daftar kandidat repo prioritas (AmirT sebagai model terbaik, akurat membedakan topi vs helm)
    priority_repos = [
        "AmirT/ppe-detection-yolov8",
        "Hansung-Cho/yolov8-ppe-detection",
        "tanishq77/ppe-detection-yolov8",
        "snehilsanyal/construction-site-safety-yolov8",
        "rahulbhalley/yolov8n-ppe",
        "wntrsldr/yolov8n-ppe-detection-6classes",
        "Nexus3/yolov8n-ppe-detection-6classes",
        "Tanishjain9/yolov8n-ppe-detection-6classes",
        "itsadityabaniya/yolov8n-ppe-detection-6classes",
    ]

    try:
        from huggingface_hub import HfApi, hf_hub_download
        from ultralytics import YOLO

        api = HfApi()

        # Kumpulkan kandidat dari prioritas + pencarian dinamis
        candidate_repos = list(priority_repos)
        dynamic_queries = ["ppe yolov8", "construction safety yolov8", "safety vest yolov8"]
        for q in dynamic_queries:
            try:
                models = api.list_models(search=q, limit=10)
                for m in models:
                    if m.id not in candidate_repos:
                        candidate_repos.append(m.id)
            except Exception:
                pass

        print(f"[INFO] Ditemukan {len(candidate_repos)} kandidat repository untuk dievaluasi.")

        for repo_id in candidate_repos:
            try:
                print(f"\n[INFO] Memeriksa repository: {repo_id}")
                repo_files = api.list_repo_files(repo_id=repo_id)
                pt_files = [f for f in repo_files if f.endswith(".pt")]
                if not pt_files:
                    print(f"  -> Tidak ditemukan file .pt di {repo_id}")
                    continue

                # Prioritaskan 'best.pt' atau file .pt pertama
                selected_pt = next((f for f in pt_files if "best" in f.lower()), pt_files[0])
                print(f"  -> Mengunduh kandidat: {selected_pt}...")

                downloaded_file = hf_hub_download(repo_id=repo_id, filename=selected_pt)
                file_size_mb = Path(downloaded_file).stat().st_size / (1024 * 1024)

                # Prioritaskan varian ringan di bawah 30 MB
                if file_size_mb > 35.0:
                    print(f"  -> Dilewati: Ukuran file terlalu besar ({file_size_mb:.1f} MB > 35 MB)")
                    continue

                # Muat model dengan Ultralytics dan periksa model.names
                yolo_model = YOLO(downloaded_file)
                raw_names = yolo_model.names or {}
                norm_names = [
                    str(v).lower().replace("-", " ").replace("_", " ").strip()
                    for v in raw_names.values()
                ]

                has_helmet = any(
                    any(h in name for h in ["hardhat", "helmet"])
                    for name in norm_names
                )
                has_vest = any(
                    any(v in name for v in ["vest"])
                    for name in norm_names
                )

                print(f"  -> Ukuran: {file_size_mb:.2f} MB")
                print(f"  -> model.names: {raw_names}")
                print(f"  -> Deteksi Helm: {has_helmet} | Deteksi Rompi: {has_vest}")

                # Validasi WAJIB memiliki Helm DAN Rompi
                if has_helmet and has_vest:
                    print(f"[SUKSES] Model valid ditemukan pada {repo_id}!")
                    shutil.copy2(downloaded_file, target_path)
                    print(f"[INFO] Berhasil menyimpan model final ke: {target_path}")
                    print(f"[INFO] Daftar Kelas: {raw_names}")
                    return True
                else:
                    print(f"  -> Dilewati: Model belum memenuhi syarat Helm DAN Rompi.")

            except Exception as e:
                print(f"  -> Gagal mengevaluasi repo {repo_id}: {e}")
                continue

        print("\n[WARNING] Tidak ada kandidat model yang memenuhi seluruh kriteria.")
        print("[INFO] Mempertahankan model fallback yolov8n.pt.")
        return False

    except ImportError as ie:
        print(f"[WARNING] Dependensi belum lengkap: {ie}")
        return False
    except Exception as exc:
        print(f"[WARNING] Terjadi kesalahan tak terduga: {exc}")
        return False


if __name__ == "__main__":
    download_ppe_model()
