/**
 * Logika Kontrol Antarmuka Ruang Kontrol K3 Pemantauan APD
 * Murni Vanilla JavaScript tanpa dependensi eksternal.
 */

document.addEventListener("DOMContentLoaded", () => {
  // Elemen Header & Status
  const cameraStatusDot = document.getElementById("cameraStatusDot");
  const cameraStatusText = document.getElementById("cameraStatusText");
  const modelInfoText = document.getElementById("modelInfoText");
  const fpsText = document.getElementById("fpsText");

  // Elemen Metrik
  const metricSource = document.getElementById("metricSource");
  const metricTotal = document.getElementById("metricTotal");
  const metricHelmet = document.getElementById("metricHelmet");
  const metricVest = document.getElementById("metricVest");

  // Elemen Kontrol Video
  const videoFileInput = document.getElementById("videoFileInput");
  const btnUpload = document.getElementById("btnUpload");
  const btnSample = document.getElementById("btnSample");
  const btnWebcam = document.getElementById("btnWebcam");
  const btnStop = document.getElementById("btnStop");
  const controlError = document.getElementById("controlError");

  // Elemen Tabel Riwayat
  const logsTableBody = document.getElementById("logsTableBody");
  const btnClearLogs = document.getElementById("btnClearLogs");

  // Elemen Modal Bukti
  const evidenceModal = document.getElementById("evidenceModal");
  const btnModalClose = document.getElementById("btnModalClose");
  const btnModalCloseFooter = document.getElementById("btnModalCloseFooter");
  const modalImage = document.getElementById("modalImage");
  const modalMetaTime = document.getElementById("modalMetaTime");
  const modalMetaSource = document.getElementById("modalMetaSource");
  const modalMetaType = document.getElementById("modalMetaType");
  const modalMetaConf = document.getElementById("modalMetaConf");

  // State Pelacak untuk Optimasi Render DOM
  let lastLogSignature = "";

  function showError(msg) {
    if (msg) {
      controlError.textContent = msg;
      controlError.style.display = "block";
    } else {
      controlError.textContent = "";
      controlError.style.display = "none";
    }
  }

  // Polling Status Sistem
  async function fetchStatus() {
    try {
      const res = await fetch("/api/status");
      if (!res.ok) return;
      const data = await res.json();

      // Update Indikator Kamera
      if (data.stream_active) {
        cameraStatusDot.className = "status-dot dot-active";
        cameraStatusText.textContent = "AKTIF";
      } else {
        cameraStatusDot.className = "status-dot dot-inactive";
        cameraStatusText.textContent = "SIAGA";
      }

      // Update Model Info
      if (data.detection_mode === "FALLBACK_DEMO") {
        modelInfoText.textContent = `Model: ${data.model_name} [Fallback]`;
      } else {
        modelInfoText.textContent = `Model: ${data.model_name}`;
      }

      // Update FPS
      fpsText.textContent = `FPS: ${Number(data.fps).toFixed(1)}`;

      // Update Kartu Metrik
      metricSource.textContent = data.source_name || "Belum Dipilih";
      if (data.stats) {
        metricTotal.textContent = data.stats.total;
        metricHelmet.textContent = data.stats.no_helmet;
        metricVest.textContent = data.stats.no_vest;
      }
    } catch {
      // Abaikan kegagalan jaringan sementara
    }
  }

  // Polling Riwayat Pelanggaran dengan Diffing Sederhana
  async function fetchLogs() {
    try {
      const res = await fetch("/api/logs?limit=50");
      if (!res.ok) return;
      const data = await res.json();
      const items = data.items || [];

      // Generate signature (ID pertama + total item) untuk mencegah re-render tabel yang merusak scroll
      const firstId = items.length > 0 ? items[0].id : 0;
      const signature = `${firstId}_${items.length}`;
      if (signature === lastLogSignature) {
        return;
      }
      lastLogSignature = signature;

      if (items.length === 0) {
        logsTableBody.innerHTML = `
          <tr>
            <td colspan="4" class="empty-table-msg">Belum ada catatan pelanggaran.</td>
          </tr>
        `;
        return;
      }

      const rowsHtml = items.map((item) => {
        const confPercent = `${Math.round(item.confidence * 100)}%`;
        const badgeClass = item.violation_type.includes("Rompi") && !item.violation_type.includes("Helm")
          ? "badge-warning"
          : "badge-danger";

        return `
          <tr>
            <td class="mono-text">${item.created_at}</td>
            <td><span class="badge ${badgeClass}">${item.violation_type}</span></td>
            <td class="mono-text">${confPercent}</td>
            <td>
              <button
                type="button"
                class="btn btn-sm btn-outline btn-view-evidence"
                data-img="${item.image_url}"
                data-time="${item.created_at}"
                data-source="${item.source_name}"
                data-type="${item.violation_type}"
                data-conf="${confPercent}"
              >
                Bukti
              </button>
            </td>
          </tr>
        `;
      }).join("");

      logsTableBody.innerHTML = rowsHtml;
    } catch {
      // Abaikan kegagalan polling
    }
  }

  // Event Handler Unggah Video MP4
  btnUpload.addEventListener("click", () => {
    videoFileInput.click();
  });

  // Event Handler Putar Video Sampel
  if (btnSample) {
    btnSample.addEventListener("click", async () => {
      showError("");
      btnSample.disabled = true;
      try {
        const res = await fetch("/api/stream/sample", { method: "POST" });
        if (!res.ok) {
          const err = await res.json();
          showError(err.detail || "Gagal memutar video sampel.");
        } else {
          await fetchStatus();
        }
      } catch {
        showError("Gagal menghubungi server untuk memutar video sampel.");
      } finally {
        btnSample.disabled = false;
      }
    });
  }

  videoFileInput.addEventListener("change", async () => {
    const file = videoFileInput.files[0];
    if (!file) return;

    showError("");
    btnUpload.disabled = true;
    const originalText = btnUpload.textContent;
    btnUpload.textContent = "Memuat Video...";

    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch("/api/stream/upload", {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        const err = await res.json();
        showError(err.detail || "Gagal mengunggah file video.");
      } else {
        await fetchStatus();
      }
    } catch {
      showError("Terjadi kegagalan jaringan saat mengunggah video.");
    } finally {
      btnUpload.disabled = false;
      btnUpload.textContent = originalText;
      videoFileInput.value = "";
    }
  });

  // Event Handler Aktifkan Webcam
  btnWebcam.addEventListener("click", async () => {
    showError("");
    btnWebcam.disabled = true;

    try {
      const res = await fetch("/api/stream/webcam", { method: "POST" });
      if (!res.ok) {
        const err = await res.json();
        showError(err.detail || "Kamera lokal tidak terdeteksi atau sedang dipakai aplikasi lain.");
      } else {
        await fetchStatus();
      }
    } catch {
      showError("Kamera lokal tidak terdeteksi atau sedang dipakai aplikasi lain.");
    } finally {
      btnWebcam.disabled = false;
    }
  });

  // Event Handler Hentikan Stream
  btnStop.addEventListener("click", async () => {
    showError("");
    try {
      await fetch("/api/stream/stop", { method: "POST" });
      await fetchStatus();
    } catch {
      // Abaikan
    }
  });

  // Event Handler Bersihkan Riwayat
  btnClearLogs.addEventListener("click", async () => {
    const ok = confirm("Apakah Anda yakin ingin menghapus seluruh riwayat pelanggaran dan bukti tangkapan layar?");
    if (!ok) return;

    try {
      const res = await fetch("/api/logs", { method: "DELETE" });
      if (res.ok) {
        lastLogSignature = "";
        await fetchLogs();
        await fetchStatus();
      }
    } catch {
      showError("Gagal membersihkan riwayat.");
    }
  });

  // Delegasi Event untuk Tombol "Bukti"
  logsTableBody.addEventListener("click", (e) => {
    const target = e.target.closest(".btn-view-evidence");
    if (!target) return;

    const imgUrl = target.getAttribute("data-img");
    const time = target.getAttribute("data-time");
    const source = target.getAttribute("data-source");
    const type = target.getAttribute("data-type");
    const conf = target.getAttribute("data-conf");

    modalImage.src = imgUrl;
    modalMetaTime.textContent = time;
    modalMetaSource.textContent = source;
    modalMetaType.textContent = type;
    modalMetaConf.textContent = conf;

    evidenceModal.classList.add("active");
    evidenceModal.setAttribute("aria-hidden", "false");
  });

  // Menutup Modal
  function closeModal() {
    evidenceModal.classList.remove("active");
    evidenceModal.setAttribute("aria-hidden", "true");
    modalImage.src = "";
  }

  btnModalClose.addEventListener("click", closeModal);
  btnModalCloseFooter.addEventListener("click", closeModal);

  evidenceModal.addEventListener("click", (e) => {
    if (e.target === evidenceModal) {
      closeModal();
    }
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && evidenceModal.classList.contains("active")) {
      closeModal();
    }
  });

  // Polling Awal & Rutin (1500ms)
  fetchStatus();
  fetchLogs();
  setInterval(() => {
    fetchStatus();
    fetchLogs();
  }, 1500);
});

