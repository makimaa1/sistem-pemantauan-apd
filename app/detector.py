"""
Modul Video Engine dan Detektor YOLOv8 APD Adaptif.
Berjalan pada background thread non-blocking dengan buffer JPEG thread-safe,
anti-flicker cached detection, pacing frame video, dan auto-loop.
"""

from datetime import datetime
from pathlib import Path
import threading
import time
from typing import Any, Dict, List, Optional, Tuple, Union

import cv2
import numpy as np
from ultralytics import YOLO

from app.config import (
    BEST_MODEL_PATH,
    CAPTURES_DIR,
    CONF_THRESHOLD_HELMET_POSITIVE,
    CONF_THRESHOLD_ITEM,
    CONF_THRESHOLD_NEGATIVE,
    CONF_THRESHOLD_NO_HELMET,
    CONF_THRESHOLD_NO_VEST,
    CONF_THRESHOLD_PERSON,
    CONF_THRESHOLD_POSITIVE,
    CONF_THRESHOLD_VEST_POSITIVE,
    CONFLICT_IOU_THRESHOLD,
    EXPLICIT_NEGATIVE_KEYWORDS,
    FALLBACK_MODEL_PATH,
    HELMET_POSITIVE_KEYWORDS,
    INFERENCE_STRIDE,
    MAX_FRAME_WIDTH,
    MIN_CONSECUTIVE_VIOLATION_FRAMES,
    MODE_BODY_ESTIMATION,
    MODE_DIRECT_CLASSES,
    MODE_FALLBACK_DEMO,
    VEST_POSITIVE_KEYWORDS,
    VIOLATION_COOLDOWN_SECONDS,
)
from app.database import get_violation_stats, insert_violation

# Warna BGR Eksak (sesuai spesifikasi hex)
COLOR_GREEN = (74, 163, 22)    # #16A34A (Kepatuhan / Normal)
COLOR_RED = (38, 38, 220)      # #DC2626 (Pelanggaran APD)
COLOR_YELLOW = (6, 119, 217)   # #D97706 (Mode Fallback)


class VideoStreamManager:
    """Manajer pemrosesan video background thread dan inferensi YOLOv8."""

    def __init__(self):
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.thread: Optional[threading.Thread] = None
        self.cap: Optional[cv2.VideoCapture] = None

        self.source: Optional[Union[str, int, Path]] = None
        self.source_name: str = "Belum Dipilih"
        self.is_active: bool = False
        self.fps: float = 0.0
        self.latest_frame: Optional[bytes] = None

        self.last_violation_time: Dict[str, float] = {}
        self.violation_streak: Dict[str, int] = {}
        self.is_video_file: bool = False
        self.recorded_types_in_session: set = set()
        self.cached_detections: List[Dict[str, Any]] = []

        # Muat Model YOLOv8 dan tentukan mode deteksi adaptif
        self._load_model()
        self.standby_frame = self._generate_standby_frame()

    def _load_model(self) -> None:
        """Memuat model YOLOv8 (best.pt atau fallback) dan menentukan mode analisis."""
        if BEST_MODEL_PATH.exists() and BEST_MODEL_PATH.stat().st_size > 100_000:
            try:
                self.model = YOLO(str(BEST_MODEL_PATH))
                self.model_name = "best.pt"
            except Exception as e:
                print(f"[WARN] Gagal memuat best.pt ({e}), beralih ke fallback.")
                self.model = YOLO(FALLBACK_MODEL_PATH)
                self.model_name = "yolov8n.pt"
        else:
            self.model = YOLO(FALLBACK_MODEL_PATH)
            self.model_name = "yolov8n.pt"

        # Analisis model.names dengan normalisasi teks
        raw_names = self.model.names or {}
        self.norm_names: Dict[int, str] = {
            int(k): str(v).lower().replace("-", " ").replace("_", " ").strip()
            for k, v in raw_names.items()
        }

        # Cek Mode A: Model memiliki kelas pelanggaran eksplisit
        has_negative = any(
            any(neg in name for neg in EXPLICIT_NEGATIVE_KEYWORDS)
            for name in self.norm_names.values()
        )

        has_helmet = any(
            any(kw in name for kw in HELMET_POSITIVE_KEYWORDS)
            for name in self.norm_names.values()
        )
        has_vest = any(
            any(kw in name for kw in VEST_POSITIVE_KEYWORDS)
            for name in self.norm_names.values()
        )
        has_person = any("person" in name for name in self.norm_names.values())

        if has_negative:
            self.detection_mode = MODE_DIRECT_CLASSES
        elif has_person and (has_helmet or has_vest):
            self.detection_mode = MODE_BODY_ESTIMATION
        else:
            self.detection_mode = MODE_FALLBACK_DEMO

    def _generate_standby_frame(self) -> bytes:
        """Membuat kanvas statis saat stream belum aktif agar <img> tidak rusak."""
        canvas = np.zeros((540, 960, 3), dtype=np.uint8)
        canvas[:] = (15, 23, 42)  # #0F172A

        # Kotak pembatas estetis
        cv2.rectangle(canvas, (20, 20), (940, 520), (51, 65, 85), 1)

        text_title = "TIDAK ADA SINYAL VIDEO AKTIF"
        text_sub = "Pilih 'Unggah Rekaman MP4' atau 'Gunakan Webcam' untuk memulai pemantauan."

        font = cv2.FONT_HERSHEY_SIMPLEX
        t_size = cv2.getTextSize(text_title, font, 0.9, 2)[0]
        s_size = cv2.getTextSize(text_sub, font, 0.55, 1)[0]

        cv2.putText(
            canvas,
            text_title,
            ((960 - t_size[0]) // 2, 255),
            font,
            0.9,
            (248, 250, 252),
            2,
            cv2.LINE_AA,
        )
        cv2.putText(
            canvas,
            text_sub,
            ((960 - s_size[0]) // 2, 295),
            font,
            0.55,
            (148, 163, 184),
            1,
            cv2.LINE_AA,
        )

        _, buf = cv2.imencode(".jpg", canvas, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
        return buf.tobytes()

    def start_stream(self, source: Union[str, int, Path], source_name: str) -> bool:
        """Memulai streaming video dari file MP4 atau webcam lokal."""
        self.stop()

        # Buka VideoCapture dengan backend yang tepat dan aman
        if isinstance(source, int):
            cap = cv2.VideoCapture(source, cv2.CAP_DSHOW)
            if not cap.isOpened():
                cap = cv2.VideoCapture(source)
        else:
            # Gunakan CAP_FFMPEG untuk file agar terhindar dari deadlock MSMF pada file audio/rusak
            cap = cv2.VideoCapture(str(source), cv2.CAP_FFMPEG)
            if not cap.isOpened():
                cap = cv2.VideoCapture(str(source))

        if not cap.isOpened():
            try:
                cap.release()
            except Exception:
                pass
            return False

        # Verifikasi dimensi frame (menolak file audio atau file kosong tanpa video track)
        width = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
        height = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
        if width <= 0 or height <= 0:
            try:
                cap.release()
            except Exception:
                pass
            return False

        # Tes baca 1 frame awal
        ret, frame = cap.read()
        if not ret or frame is None:
            try:
                cap.release()
            except Exception:
                pass
            return False

        # Kembalikan posisi frame ke awal untuk file video agar frame pertama tidak terlewat
        if not isinstance(source, int):
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

        self.cap = cap
        self.source = source
        self.source_name = source_name
        self.is_video_file = not isinstance(source, int)
        self.recorded_types_in_session.clear()
        self.last_violation_time.clear()
        self.is_active = True
        self.stop_event.clear()

        self.thread = threading.Thread(target=self._worker_loop, daemon=True)
        self.thread.start()
        return True

    def stop(self) -> bool:
        """Menghentikan streaming dan melepaskan resource kamera/video."""
        self.stop_event.set()
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2.0)
            self.thread = None

        if self.cap:
            try:
                self.cap.release()
            except Exception:
                pass
            self.cap = None

        self.is_active = False
        self.is_video_file = False
        self.source_name = "Belum Dipilih"
        self.fps = 0.0
        self.cached_detections = []
        self.violation_streak.clear()
        self.recorded_types_in_session.clear()
        with self.lock:
            self.latest_frame = None
        return True

    def get_jpeg_frame(self) -> bytes:
        """Mengambil byte JPEG frame terakhir atau frame siaga jika tidak aktif."""
        with self.lock:
            if self.is_active and self.latest_frame is not None:
                return self.latest_frame
        return self.standby_frame

    def get_status(self) -> Dict[str, Any]:
        """Mengembalikan data status operasional dan statistik pelanggaran."""
        return {
            "stream_active": self.is_active,
            "source_name": self.source_name,
            "model_name": self.model_name,
            "detection_mode": self.detection_mode,
            "fps": round(self.fps, 1),
            "stats": get_violation_stats(),
        }

    def _worker_loop(self) -> None:
        """Loop latar belakang non-blocking untuk pembacaan dan analisis video."""
        is_file = not isinstance(self.source, int)
        video_fps = 25.0
        if self.cap:
            prop_fps = self.cap.get(cv2.CAP_PROP_FPS)
            if prop_fps and not np.isnan(prop_fps) and 5.0 <= prop_fps <= 120.0:
                video_fps = float(prop_fps)

        target_frame_time = 1.0 / video_fps
        frame_idx = 0

        while not self.stop_event.is_set():
            t_start = time.time()

            if not self.cap or not self.cap.isOpened():
                break

            ret, frame = self.cap.read()
            if not ret or frame is None:
                if is_file:
                    # Auto-loop video file MP4
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ret, frame = self.cap.read()
                    if not ret or frame is None:
                        self.stop_event.wait(timeout=0.05)
                        continue
                else:
                    self.stop_event.wait(timeout=0.05)
                    continue

            # Resize proporsional jika lebar > 960px
            h, w = frame.shape[:2]
            if w > MAX_FRAME_WIDTH:
                scale = MAX_FRAME_WIDTH / float(w)
                frame = cv2.resize(frame, (MAX_FRAME_WIDTH, int(h * scale)), interpolation=cv2.INTER_AREA)

            # Inferensi adaptif setiap INFERENCE_STRIDE frame sekali
            if frame_idx % INFERENCE_STRIDE == 0:
                detections, violations = self._process_inference(frame)
                self.cached_detections = detections
                self._update_and_record_violations(frame, violations)
            else:
                detections = self.cached_detections

            # Gambar kotak deteksi pada frame (anti-flicker)
            annotated_frame = self._render_detections(frame.copy(), detections)

            # Encode frame ke JPEG (quality=80) dan simpan ke buffer
            _, jpeg_buf = cv2.imencode(".jpg", annotated_frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
            with self.lock:
                self.latest_frame = jpeg_buf.tobytes()

            frame_idx += 1
            t_elapsed = time.time() - t_start

            # Update FPS kalkulasi halus
            if t_elapsed > 0:
                instant_fps = 1.0 / t_elapsed
                self.fps = 0.8 * self.fps + 0.2 * instant_fps if self.fps > 0 else instant_fps

            # Frame pacing untuk file video
            if is_file and t_elapsed < target_frame_time:
                self.stop_event.wait(timeout=max(0.0, target_frame_time - t_elapsed))

    def _process_inference(self, frame: np.ndarray) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Menjalankan inferensi YOLOv8 dan menginterpretasikan hasil sesuai mode aktif."""
        detections: List[Dict[str, Any]] = []
        violations: List[Dict[str, Any]] = []

        try:
            results = self.model.predict(frame, imgsz=640, conf=0.25, verbose=False)[0]
        except Exception:
            return detections, violations

        boxes = results.boxes
        if boxes is None or len(boxes) == 0:
            return detections, violations

        raw_boxes = []
        for box in boxes:
            cls_id = int(box.cls[0].item())
            conf = float(box.conf[0].item())
            xyxy = [int(v) for v in box.xyxy[0].tolist()]
            norm_name = self.norm_names.get(cls_id, "")
            raw_boxes.append({"cls_id": cls_id, "name": norm_name, "conf": conf, "xyxy": xyxy})

        frame_h, frame_w = frame.shape[:2]

        # Mode A: Model dengan kelas pelanggaran eksplisit (dilengkapi IoU conflict & torso guard)
        if self.detection_mode == MODE_DIRECT_CLASSES:
            candidates: List[Dict[str, Any]] = []
            for item in raw_boxes:
                name, conf, xyxy = item["name"], item["conf"], item["xyxy"]
                is_neg = any(neg in name for neg in EXPLICIT_NEGATIVE_KEYWORDS)
                is_pos = any(pos in name for pos in HELMET_POSITIVE_KEYWORDS + VEST_POSITIVE_KEYWORDS) and not is_neg

                if is_neg:
                    is_helm_neg = any(h in name for h in HELMET_POSITIVE_KEYWORDS)
                    is_vest_neg = any(v in name for v in VEST_POSITIVE_KEYWORDS)

                    if is_helm_neg:
                        if conf < CONF_THRESHOLD_NO_HELMET:
                            continue
                        v_type = "Tanpa Helm"
                        group = "helmet"
                    elif is_vest_neg:
                        if conf < CONF_THRESHOLD_NO_VEST:
                            continue
                        # Torso Visibility Guard: abaikan no-vest jika hanya close-up wajah/bahu terpotong
                        if not self._is_valid_torso_box(xyxy, frame_h, frame_w):
                            continue
                        v_type = "Tanpa Rompi"
                        group = "vest"
                    else:
                        if conf < CONF_THRESHOLD_NEGATIVE:
                            continue
                        v_type = f"Pelanggaran: {name.title()}"
                        group = "other"

                    candidates.append({
                        "box": xyxy,
                        "conf": conf,
                        "group": group,
                        "is_violation": True,
                        "type": v_type,
                        "label": f"{v_type} {int(conf * 100)}%",
                        "color": COLOR_RED,
                    })
                elif is_pos:
                    is_helm = any(h in name for h in HELMET_POSITIVE_KEYWORDS)
                    req_conf = CONF_THRESHOLD_HELMET_POSITIVE if is_helm else CONF_THRESHOLD_VEST_POSITIVE
                    if conf >= req_conf:
                        display_label = "Helm" if is_helm else "Rompi"
                        candidates.append({
                            "box": xyxy,
                            "conf": conf,
                            "group": "helmet" if is_helm else "vest",
                            "is_violation": False,
                            "type": display_label,
                            "label": f"{display_label} {int(conf * 100)}%",
                            "color": COLOR_GREEN,
                        })

            # Resolusi konflik IoU: jika positif & negatif tumpang tindih pada objek sama, ambil confidence tertinggi
            candidates.sort(key=lambda c: c["conf"], reverse=True)
            resolved: List[Dict[str, Any]] = []
            for cand in candidates:
                conflict = False
                for kept in resolved:
                    if (
                        cand["group"] == kept["group"]
                        and cand["group"] in ("helmet", "vest")
                        and self._compute_iou(cand["box"], kept["box"]) >= CONFLICT_IOU_THRESHOLD
                    ):
                        conflict = True
                        break
                if not conflict:
                    resolved.append(cand)

            # Fallback Kepala Berbasis Person (terutama untuk webcam close-up):
            # Jika person terdeteksi jelas namun area kepalanya tidak memiliki box helmet maupun no-helmet,
            # tandai area kepala sebagai "Tanpa Helm" agar kepala polos tidak pernah lolos.
            helmet_group_boxes = [r["box"] for r in resolved if r["group"] == "helmet"]
            persons = [b for b in raw_boxes if "person" in b["name"] and b["conf"] >= CONF_THRESHOLD_PERSON]
            for p in persons:
                px1, py1, px2, py2 = p["xyxy"]
                pw = max(1, px2 - px1)
                ph = max(1, py2 - py1)
                # Pastikan bagian atas kepala tidak terpotong di tepi atas frame
                if py1 < 2 or pw < 40 or ph < 60:
                    continue
                head_zone = [
                    px1 + int(pw * 0.15),
                    py1,
                    px2 - int(pw * 0.15),
                    py1 + int(ph * 0.35),
                ]
                head_x1, head_x2 = px1 - 0.1 * pw, px2 + 0.1 * pw
                head_y1, head_y2 = py1 - 0.15 * ph, py1 + 0.38 * ph
                has_head_label = any(
                    head_x1 <= (hb[0] + hb[2]) / 2 <= head_x2 and head_y1 <= (hb[1] + hb[3]) / 2 <= head_y2
                    for hb in helmet_group_boxes
                )
                if not has_head_label:
                    resolved.append({
                        "box": head_zone,
                        "conf": p["conf"],
                        "group": "helmet",
                        "is_violation": True,
                        "type": "Tanpa Helm",
                        "label": f"Tanpa Helm {int(p['conf'] * 100)}%",
                        "color": COLOR_RED,
                    })
                    helmet_group_boxes.append(head_zone)

            for item in resolved:
                detections.append({
                    "box": item["box"],
                    "label": item["label"],
                    "color": item["color"],
                })
                if item["is_violation"]:
                    violations.append({
                        "type": item["type"],
                        "conf": item["conf"],
                    })

        # Mode B: Model person + APD positif
        elif self.detection_mode == MODE_BODY_ESTIMATION:
            persons = [b for b in raw_boxes if "person" in b["name"] and b["conf"] >= CONF_THRESHOLD_PERSON]
            helmets = [
                b for b in raw_boxes
                if any(h in b["name"] for h in HELMET_POSITIVE_KEYWORDS) and b["conf"] >= CONF_THRESHOLD_HELMET_POSITIVE
            ]
            vests = [
                b for b in raw_boxes
                if any(v in b["name"] for v in VEST_POSITIVE_KEYWORDS) and b["conf"] >= CONF_THRESHOLD_VEST_POSITIVE
            ]

            # Render item APD yang terdeteksi
            for h in helmets:
                detections.append({
                    "box": h["xyxy"],
                    "label": f"Helm {int(h['conf'] * 100)}%",
                    "color": COLOR_GREEN,
                })
            for v in vests:
                detections.append({
                    "box": v["xyxy"],
                    "label": f"Rompi {int(v['conf'] * 100)}%",
                    "color": COLOR_GREEN,
                })

            has_helmet_cls = any(any(k in n for k in HELMET_POSITIVE_KEYWORDS) for n in self.norm_names.values())
            has_vest_cls = any(any(k in n for k in VEST_POSITIVE_KEYWORDS) for n in self.norm_names.values())

            for p in persons:
                px1, py1, px2, py2 = p["xyxy"]
                pw = px2 - px1
                ph = py2 - py1

                # Rentang area kepala & badan
                head_x1, head_x2 = px1 - 0.1 * pw, px2 + 0.1 * pw
                head_y1, head_y2 = py1 - 0.15 * ph, py1 + 0.35 * ph

                body_x1, body_x2 = px1, px2
                body_y1, body_y2 = py1 + 0.20 * ph, py1 + 0.75 * ph

                has_h = not has_helmet_cls or any(
                    head_x1 <= (bx[0] + bx[2]) / 2 <= head_x2 and head_y1 <= (bx[1] + bx[3]) / 2 <= head_y2
                    for bx in [h["xyxy"] for h in helmets]
                )

                has_v = not has_vest_cls or any(
                    body_x1 <= (bx[0] + bx[2]) / 2 <= body_x2 and body_y1 <= (bx[1] + bx[3]) / 2 <= body_y2
                    for bx in [v["xyxy"] for v in vests]
                )

                if not has_h and not has_v:
                    v_type = "Tanpa Helm & Rompi"
                    detections.append({
                        "box": p["xyxy"],
                        "label": f"{v_type} {int(p['conf'] * 100)}%",
                        "color": COLOR_RED,
                    })
                    violations.append({"type": v_type, "conf": p["conf"]})
                elif not has_h:
                    v_type = "Tanpa Helm"
                    detections.append({
                        "box": p["xyxy"],
                        "label": f"{v_type} {int(p['conf'] * 100)}%",
                        "color": COLOR_RED,
                    })
                    violations.append({"type": v_type, "conf": p["conf"]})
                elif not has_v:
                    v_type = "Tanpa Rompi"
                    detections.append({
                        "box": p["xyxy"],
                        "label": f"{v_type} {int(p['conf'] * 100)}%",
                        "color": COLOR_RED,
                    })
                    violations.append({"type": v_type, "conf": p["conf"]})
                else:
                    detections.append({
                        "box": p["xyxy"],
                        "label": f"APD Lengkap {int(p['conf'] * 100)}%",
                        "color": COLOR_GREEN,
                    })

        # Mode C: Fallback COCO
        else:
            for item in raw_boxes:
                if "person" in item["name"] and item["conf"] >= CONF_THRESHOLD_PERSON:
                    detections.append({
                        "box": item["xyxy"],
                        "label": f"Person (Mode Fallback) {int(item['conf'] * 100)}%",
                        "color": COLOR_YELLOW,
                    })

        return detections, violations

    def _render_detections(self, frame: np.ndarray, detections: List[Dict[str, Any]]) -> np.ndarray:
        """Menggambar kotak pembatas dan label informasi pada frame."""
        for det in detections:
            x1, y1, x2, y2 = det["box"]
            color = det["color"]
            label = det["label"]

            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

            # Background label teks
            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = 0.45
            thickness = 1
            text_size = cv2.getTextSize(label, font, font_scale, thickness)[0]
            label_y1 = max(y1 - text_size[1] - 8, 0)
            label_y2 = label_y1 + text_size[1] + 6
            label_x2 = x1 + text_size[0] + 8

            cv2.rectangle(frame, (x1, label_y1), (label_x2, label_y2), color, -1)
            cv2.putText(
                frame,
                label,
                (x1 + 4, label_y2 - 4),
                font,
                font_scale,
                (255, 255, 255),
                thickness,
                cv2.LINE_AA,
            )
        return frame

    @staticmethod
    def _compute_iou(box_a: List[int], box_b: List[int]) -> float:
        """Menghitung Intersection over Union (IoU) antara dua bounding box [x1, y1, x2, y2]."""
        x1 = max(box_a[0], box_b[0])
        y1 = max(box_a[1], box_b[1])
        x2 = min(box_a[2], box_b[2])
        y2 = min(box_a[3], box_b[3])

        inter_w = max(0, x2 - x1)
        inter_h = max(0, y2 - y1)
        inter_area = inter_w * inter_h
        if inter_area <= 0:
            return 0.0

        area_a = max(0, box_a[2] - box_a[0]) * max(0, box_a[3] - box_a[1])
        area_b = max(0, box_b[2] - box_b[0]) * max(0, box_b[3] - box_b[1])
        union = area_a + area_b - inter_area
        return float(inter_area / union) if union > 0 else 0.0

    @staticmethod
    def _is_valid_torso_box(xyxy: List[int], frame_h: int, frame_w: int) -> bool:
        """
        Torso Visibility Guard:
        Menolak deteksi 'Tanpa Rompi' palsu pada close-up kepala/bahu di webcam
        (kotak terlalu kecil atau terpotong pendek di tepi bawah frame).
        """
        x1, y1, x2, y2 = xyxy
        bw = max(0, x2 - x1)
        bh = max(0, y2 - y1)

        if bw < frame_w * 0.03 or bh < frame_h * 0.05:
            return False

        # Jika menempel tepi bawah frame dan tingginya terlalu pendek dibanding lebarnya (hanya bahu/kerah)
        touches_bottom = y2 >= frame_h * 0.97
        if touches_bottom and bh < frame_h * 0.28 and (bh / max(bw, 1)) < 0.65:
            return False

        return True

    def _update_and_record_violations(self, frame: np.ndarray, violations: List[Dict[str, Any]]) -> None:
        """
        Multi-Frame Confirmation:
        Hanya mencatat pelanggaran jika konsisten terdeteksi minimal MIN_CONSECUTIVE_VIOLATION_FRAMES
        frame inferensi berturut-turut untuk memangkas false positive sesaat.
        """
        present_types = {v["type"] for v in violations}

        # Reset streak untuk tipe pelanggaran yang sudah tidak muncul di frame ini
        for existing_type in list(self.violation_streak.keys()):
            if existing_type not in present_types:
                self.violation_streak[existing_type] = 0

        # Tambah streak untuk tipe pelanggaran yang muncul
        confirmed_violations: List[Dict[str, Any]] = []
        best_by_type: Dict[str, Dict[str, Any]] = {}
        for v in violations:
            vt = v["type"]
            if vt not in best_by_type or v["conf"] > best_by_type[vt]["conf"]:
                best_by_type[vt] = v

        for vt, best_v in best_by_type.items():
            streak = self.violation_streak.get(vt, 0) + 1
            self.violation_streak[vt] = streak
            if streak >= MIN_CONSECUTIVE_VIOLATION_FRAMES:
                confirmed_violations.append(best_v)

        if confirmed_violations:
            self._record_violations(frame, confirmed_violations)

    def _record_violations(self, frame: np.ndarray, violations: List[Dict[str, Any]]) -> None:
        """
        Menyimpan gambar bukti & entri database:
        - File video (sampel/upload): maksimal 1x per jenis pelanggaran per pemutaran agar tidak spam saat loop.
        - Webcam live: menggunakan cooldown VIOLATION_COOLDOWN_SECONDS (15 detik).
        """
        now = time.time()
        now_dt = datetime.now()
        for idx, v in enumerate(violations):
            v_type = v["type"]
            conf = v["conf"]

            if self.is_video_file and v_type in self.recorded_types_in_session:
                continue

            last_time = self.last_violation_time.get(v_type, 0.0)
            if (now - last_time) >= VIOLATION_COOLDOWN_SECONDS:
                self.last_violation_time[v_type] = now
                self.recorded_types_in_session.add(v_type)

                # Anotasi frame untuk bukti tangkapan layar
                annotated = self._render_detections(frame.copy(), self.cached_detections)
                ms = (now_dt.microsecond // 1000 + idx) % 1000
                filename = f"violation_{now_dt.strftime('%Y%m%d_%H%M%S')}_{ms:03d}.jpg"
                file_path = CAPTURES_DIR / filename

                cv2.imwrite(str(file_path), annotated)

                # Simpan ke SQLite dengan path URL bergaris miring maju
                image_url = f"/static/captures/{filename}"
                insert_violation(
                    violation_type=v_type,
                    confidence=conf,
                    source_name=self.source_name,
                    image_url=image_url,
                )

