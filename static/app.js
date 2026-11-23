/**
 * Logika Kontrol Antarmuka Ruang Kontrol K3 Pemantauan APD
 * Murni Vanilla JavaScript tanpa dependensi eksternal.
 * Kepatuhan penuh UI_SPEC.md: Nol Emoji, Nol CDN eksternal.
 */

document.addEventListener("DOMContentLoaded", () => {
  // ==========================================================================
  // State Sesi Pengguna & Autentikasi
  // ==========================================================================
  let currentUser = null;
  let cachedViolationItems = [];
  let lastLogSignature = "";
  let isSubmittingConfirm = false;

  // Elemen Login
  const loginOverlay = document.getElementById("loginOverlay");
  const formLogin = document.getElementById("formLogin");
  const loginUsername = document.getElementById("loginUsername");
  const loginPassword = document.getElementById("loginPassword");
  const loginError = document.getElementById("loginError");
  const btnSubmitLogin = document.getElementById("btnSubmitLogin");

  // Elemen Header & Akun
  const headerUserRole = document.getElementById("headerUserRole");
  const headerUserName = document.getElementById("headerUserName");
  const btnLogout = document.getElementById("btnLogout");
  const roleContextBanner = document.getElementById("roleContextBanner");
  const bannerBadge = document.getElementById("bannerBadge");
  const bannerDesc = document.getElementById("bannerDesc");

  const cameraStatusDot = document.getElementById("cameraStatusDot");
  const cameraStatusText = document.getElementById("cameraStatusText");
  const modelInfoText = document.getElementById("modelInfoText");
  const fpsText = document.getElementById("fpsText");

  // Elemen Metrik
  const metricSource = document.getElementById("metricSource");
  const metricTotal = document.getElementById("metricTotal");
  const metricHelmet = document.getElementById("metricHelmet");
  const metricVest = document.getElementById("metricVest");
  const metricPending = document.getElementById("metricPending");

  // Elemen Kontrol Video & Panel Kiri
  const adminVideoControls = document.getElementById("adminVideoControls");
  const staffVideoInfo = document.getElementById("staffVideoInfo");
  const videoFileInput = document.getElementById("videoFileInput");
  const btnUpload = document.getElementById("btnUpload");
  const btnSample = document.getElementById("btnSample");
  const btnWebcam = document.getElementById("btnWebcam");
  const btnStop = document.getElementById("btnStop");
  const controlError = document.getElementById("controlError");
  const streamResolutionInfo = document.getElementById("streamResolutionInfo");

  // Elemen Tabel Riwayat & Filter
  const filterStatus = document.getElementById("filterStatus");
  const filterWorker = document.getElementById("filterWorker");
  const logsTableBody = document.getElementById("logsTableBody");
  const btnClearLogs = document.getElementById("btnClearLogs");

  // Elemen Modal Forensik Bukti & Form Berita Acara K3
  const evidenceModal = document.getElementById("evidenceModal");
  const modalIncidentId = document.getElementById("modalIncidentId");
  const modalStatusHeaderBadge = document.getElementById("modalStatusHeaderBadge");
  const btnModalClose = document.getElementById("btnModalClose");
  const btnModalCloseFooter = document.getElementById("btnModalCloseFooter");
  const modalImage = document.getElementById("modalImage");
  const modalHudSource = document.getElementById("modalHudSource");
  const modalHudConf = document.getElementById("modalHudConf");
  const modalHudTime = document.getElementById("modalHudTime");
  const btnOpenFullImage = document.getElementById("btnOpenFullImage");

  const checkCardHelmet = document.getElementById("checkCardHelmet");
  const checkValHelmet = document.getElementById("checkValHelmet");
  const checkCardVest = document.getElementById("checkCardVest");
  const checkValVest = document.getElementById("checkValVest");

  const modalMetaTime = document.getElementById("modalMetaTime");
  const modalMetaSource = document.getElementById("modalMetaSource");
  const modalMetaWorker = document.getElementById("modalMetaWorker");

  const formConfirmViolation = document.getElementById("formConfirmViolation");
  const formViolationId = document.getElementById("formViolationId");
  const formWorkerName = document.getElementById("formWorkerName");
  const formConfirmStatus = document.getElementById("formConfirmStatus");
  const formClarification = document.getElementById("formClarification");
  const formStatusNotice = document.getElementById("formStatusNotice");
  const btnSubmitConfirm = document.getElementById("btnSubmitConfirm");

  const confirmedSummaryBox = document.getElementById("confirmedSummaryBox");
  const summaryStatusBadge = document.getElementById("summaryStatusBadge");
  const summaryConfirmedAt = document.getElementById("summaryConfirmedAt");
  const summaryClarificationText = document.getElementById("summaryClarificationText");

  const toastContainer = document.getElementById("toastContainer");

  // Helper Notifikasi Toast Ringan (Nol Emoji)
  function showToast(message, type = "info") {
    if (!toastContainer) return;
    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    toastContainer.appendChild(toast);

    requestAnimationFrame(() => {
      toast.classList.add("show");
    });

    setTimeout(() => {
      toast.classList.remove("show");
      setTimeout(() => {
        toast.remove();
      }, 300);
    }, 3500);
  }

  function showError(msg) {
    if (msg) {
      controlError.textContent = msg;
      controlError.style.display = "block";
    } else {
      controlError.textContent = "";
      controlError.style.display = "none";
    }
  }

  // ==========================================================================
  // Alur Autentikasi Pengguna & Role
  // ==========================================================================
  function applyUserPermissions() {
    if (!currentUser) return;

    const isAdmin = currentUser.role === "admin";

    // Update Header
    headerUserRole.textContent = isAdmin ? "ADMIN" : "STAFF";
    headerUserRole.className = `user-role-tag ${isAdmin ? "user-role-admin" : "user-role-staff"}`;
    headerUserName.textContent = currentUser.name;

    // Update Context Banner
    if (isAdmin) {
      roleContextBanner.className = "role-context-banner role-admin";
      bannerBadge.textContent = "MODE ADMIN K3";
      bannerDesc.textContent =
        "Anda memiliki kendali penuh atas umpan kamera CCTV, pengawasan waktu nyata, peninjauan konfirmasi pekerja, penghapusan riwayat (satuan/keseluruhan), dan ekspor laporan insiden.";

      adminVideoControls.style.display = "flex";
      staffVideoInfo.style.display = "none";
      btnClearLogs.style.display = "inline-flex";
    } else {
      roleContextBanner.className = "role-context-banner role-staff";
      bannerBadge.textContent = "MODE STAFF (PIHAK TERLANGGAR)";
      bannerDesc.textContent =
        `Selamat datang, ${currentUser.name}. Anda dapat meninjau insiden terkait Anda, memberikan klarifikasi/sanggahan, dan mengekspor rekap laporan.`;

      adminVideoControls.style.display = "none";
      staffVideoInfo.style.display = "block";
      btnClearLogs.style.display = "none";
    }

    renderLogsTable();
  }

  async function handleLogin(uname, passwd) {
    loginError.style.display = "none";
    btnSubmitLogin.disabled = true;
    btnSubmitLogin.textContent = "Memverifikasi Kredensial...";

    try {
      const res = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: uname, password: passwd }),
      });

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || "Nama pengguna atau kata sandi salah.");
      }

      const data = await res.json();
      currentUser = data.user;
      sessionStorage.setItem("apd_user", JSON.stringify(currentUser));

      loginOverlay.classList.remove("show");
      loginOverlay.setAttribute("aria-hidden", "true");

      applyUserPermissions();
      showToast(`Berhasil masuk sebagai ${currentUser.name}`, "success");
    } catch (err) {
      loginError.textContent = err.message;
      loginError.style.display = "block";
    } finally {
      btnSubmitLogin.disabled = false;
      btnSubmitLogin.textContent = "Masuk ke Ruang Kontrol";
    }
  }

  formLogin.addEventListener("submit", (e) => {
    e.preventDefault();
    const uname = loginUsername.value.trim();
    const passwd = loginPassword.value.trim();
    if (uname && passwd) {
      handleLogin(uname, passwd);
    }
  });

  // Logout
  btnLogout.addEventListener("click", () => {
    currentUser = null;
    sessionStorage.removeItem("apd_user");
    loginUsername.value = "";
    loginPassword.value = "";
    loginError.style.display = "none";
    loginOverlay.classList.add("show");
    loginOverlay.setAttribute("aria-hidden", "false");
    showToast("Anda telah keluar dari sesi ruang kontrol", "info");
  });

  // Periksa apakah sesi sebelumnya tersimpan
  const savedUserJson = sessionStorage.getItem("apd_user");
  if (savedUserJson) {
    try {
      currentUser = JSON.parse(savedUserJson);
      loginOverlay.classList.remove("show");
      loginOverlay.setAttribute("aria-hidden", "true");
      applyUserPermissions();
    } catch {
      sessionStorage.removeItem("apd_user");
    }
  }

  // ==========================================================================
  // Polling Status Sistem (/api/status)
  // ==========================================================================
  async function fetchStatus() {
    try {
      const res = await fetch("/api/status");
      if (!res.ok) return;
      const data = await res.json();

      // Indikator Kamera
      if (data.stream_active) {
        cameraStatusDot.className = "status-dot dot-active";
        cameraStatusText.textContent = "AKTIF";
        streamResolutionInfo.textContent = "Status: Siaran Berjalan";
      } else {
        cameraStatusDot.className = "status-dot dot-inactive";
        cameraStatusText.textContent = "SIAGA";
        streamResolutionInfo.textContent = "Status: Kamera Siaga";
      }

      // Model Info
      if (data.detection_mode === "FALLBACK_DEMO") {
        modelInfoText.textContent = `Model: ${data.model_name} [Fallback]`;
      } else {
        modelInfoText.textContent = `Model: ${data.model_name}`;
      }

      // FPS
      fpsText.textContent = `FPS: ${Number(data.fps || 0).toFixed(1)}`;

      // Update Metrik
      metricSource.textContent = data.source_name || "Belum Dipilih";
      if (data.stats) {
        metricTotal.textContent = data.stats.total || 0;
        metricHelmet.textContent = data.stats.no_helmet || 0;
        metricVest.textContent = data.stats.no_vest || 0;
        metricPending.textContent = data.stats.pending_conf || 0;
      }
    } catch {
      // Penanganan jaringan tanpa crash
    }
  }

  // ==========================================================================
  // Helper Format Rincian Pelanggaran Spesifik
  // ==========================================================================
  function formatViolationDetail(type) {
    if (type.includes("Helm") && type.includes("Rompi")) {
      return {
        badgeHtml: `<span class="status-badge badge-danger">Tanpa Helm &amp; Rompi</span>`,
        title: "Tidak Menggunakan Helm &amp; Rompi Proyek",
        subtext: "Helm: Tidak Terdeteksi | Rompi: Tidak Terdeteksi",
        hasNoHelmet: true,
        hasNoVest: true,
      };
    }
    if (type.includes("Helm")) {
      return {
        badgeHtml: `<span class="status-badge badge-danger">Tanpa Helm</span>`,
        title: "Tidak Menggunakan Helm Proyek (Hardhat)",
        subtext: "Helm: Tidak Terdeteksi | Rompi: Terdeteksi Patuh",
        hasNoHelmet: true,
        hasNoVest: false,
      };
    }
    return {
      badgeHtml: `<span class="status-badge badge-warning">Tanpa Rompi</span>`,
      title: "Tidak Menggunakan Rompi Keselamatan (Safety Vest)",
      subtext: "Helm: Terdeteksi Patuh | Rompi: Tidak Terdeteksi",
      hasNoHelmet: false,
      hasNoVest: true,
    };
  }

  function getStatusBadge(status) {
    if (!status || status === "Menunggu Konfirmasi") {
      return `<span class="status-badge badge-pending">Menunggu Konfirmasi</span>`;
    }
    if (status.includes("Mengakui") || status.includes("Valid")) {
      return `<span class="status-badge badge-confirmed">Dikonfirmasi (Mengakui)</span>`;
    }
    if (status.includes("Bantahan") || status.includes("Klarifikasi")) {
      return `<span class="status-badge badge-clarification">Bantahan / Klarifikasi</span>`;
    }
    return `<span class="status-badge badge-dismissed">Dibatalkan Admin</span>`;
  }

  // ==========================================================================
  // Polling & Render Riwayat Pelanggaran (/api/logs)
  // ==========================================================================
  async function fetchLogs() {
    try {
      const statusVal = filterStatus.value;
      const workerVal = filterWorker.value;

      const params = new URLSearchParams({ limit: "50" });
      if (statusVal && statusVal !== "Semua") params.append("status", statusVal);
      if (workerVal) params.append("worker_name", workerVal);

      const res = await fetch(`/api/logs?${params.toString()}`);
      if (!res.ok) return;
      const data = await res.json();
      const items = data.items || [];

      // Signature diffing
      const newSignature = `${items.length}-${items.length > 0 ? items[0].id : 0}-${items.map(i => i.confirmation_status).join(",")}`;
      if (newSignature !== lastLogSignature) {
        lastLogSignature = newSignature;
        cachedViolationItems = items;
        renderLogsTable();
      }
    } catch {
      // Abaikan kegagalan jaringan sementara
    }
  }

  function renderLogsTable() {
    if (!cachedViolationItems || cachedViolationItems.length === 0) {
      logsTableBody.innerHTML = `
        <tr>
          <td colspan="5" class="empty-table-msg">Belum ada catatan pelanggaran yang sesuai filter.</td>
        </tr>
      `;
      return;
    }

    const fragment = document.createDocumentFragment();
    const isAdmin = currentUser && currentUser.role === "admin";

    cachedViolationItems.forEach((item) => {
      const tr = document.createElement("tr");

      const timeStr = item.created_at ? item.created_at.split(" ")[1] || item.created_at : "-";
      const workerDisplay = item.worker_name || "Pekerja Lapangan";
      const vDetail = formatViolationDetail(item.violation_type);

      tr.innerHTML = `
        <td class="mono-text" title="${escapeHtml(item.created_at)}">${escapeHtml(timeStr)}</td>
        <td><strong>${escapeHtml(workerDisplay)}</strong></td>
        <td>
          <div class="violation-detail-cell">
            <span class="violation-title">${vDetail.title}</span>
            <span class="violation-subtext mono-text">${vDetail.subtext}</span>
          </div>
        </td>
        <td>${getStatusBadge(item.confirmation_status)}</td>
        <td>
          <div class="row-actions">
            <button type="button" class="btn btn-sm btn-action-view" data-id="${item.id}" title="Buka Berita Acara &amp; Bukti Foto">
              Detail &amp; Konfirmasi
            </button>
            ${isAdmin
          ? `<button type="button" class="btn btn-sm btn-action-delete" data-id="${item.id}" title="Hapus rekaman ini">
                    Hapus
                  </button>`
          : ""
        }
          </div>
        </td>
      `;

      fragment.appendChild(tr);
    });

    logsTableBody.innerHTML = "";
    logsTableBody.appendChild(fragment);

    // Event listener tombol Detail
    logsTableBody.querySelectorAll(".btn-action-view").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = parseInt(btn.dataset.id, 10);
        const item = cachedViolationItems.find((i) => i.id === id);
        if (item) openEvidenceModal(item);
      });
    });

    // Event listener tombol Hapus Satuan (Hanya Admin)
    logsTableBody.querySelectorAll(".btn-action-delete").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = parseInt(btn.dataset.id, 10);
        handleDeleteSingleViolation(id);
      });
    });
  }

  // Hapus 1 Catatan Pelanggaran
  async function handleDeleteSingleViolation(id) {
    const ok = confirm(`Hapus catatan pelanggaran #${id} beserta foto tangkapan layarnya?`);
    if (!ok) return;

    try {
      const res = await fetch(`/api/logs/${id}`, { method: "DELETE" });
      if (!res.ok) throw new Error("Gagal menghapus catatan pelanggaran.");

      cachedViolationItems = cachedViolationItems.filter((i) => i.id !== id);
      lastLogSignature = "";
      renderLogsTable();
      fetchStatus();
      showToast(`Pelanggaran #${id} berhasil dihapus`, "success");
    } catch (err) {
      showToast(err.message, "danger");
    }
  }

  // Filter change handlers
  filterStatus.addEventListener("change", () => {
    lastLogSignature = "";
    fetchLogs();
  });

  filterWorker.addEventListener("change", () => {
    lastLogSignature = "";
    fetchLogs();
  });

  // ==========================================================================
  // Modal Forensik Bukti Foto & Berita Acara Konfirmasi K3
  // ==========================================================================
  function openEvidenceModal(item) {
    const vDetail = formatViolationDetail(item.violation_type);
    const regCode = `REG: K3-APD-${String(item.id).padStart(4, "0")}`;

    modalIncidentId.textContent = regCode;
    modalStatusHeaderBadge.outerHTML = getStatusBadge(item.confirmation_status);

    modalImage.src = item.image_url;
    modalHudSource.textContent = item.source_name || "CAM-01 CCTV";
    modalHudConf.textContent = `CONF: ${Math.round(item.confidence * 100)}%`;
    modalHudTime.textContent = item.created_at || "-";

    btnOpenFullImage.href = item.image_url;

    // Evaluasi Komponen APD
    if (vDetail.hasNoHelmet) {
      checkCardHelmet.className = "check-card check-failed";
      checkValHelmet.textContent = "Tidak Terdeteksi";
    } else {
      checkCardHelmet.className = "check-card check-passed";
      checkValHelmet.textContent = "Terdeteksi Patuh";
    }

    if (vDetail.hasNoVest) {
      checkCardVest.className = "check-card check-failed";
      checkValVest.textContent = "Tidak Terdeteksi";
    } else {
      checkCardVest.className = "check-card check-passed";
      checkValVest.textContent = "Terdeteksi Patuh";
    }

    modalMetaTime.textContent = item.created_at;
    modalMetaSource.textContent = item.source_name;
    modalMetaWorker.textContent = item.worker_name || "Pekerja Lapangan";

    // Isi Form
    formViolationId.value = item.id;

    // Jika staff login membuka modal dan nama sebelumnya masih generic, isi otomatis
    if (currentUser && currentUser.role === "staff" && (!item.worker_name || item.worker_name === "Pekerja Lapangan")) {
      formWorkerName.value = currentUser.name;
    } else {
      formWorkerName.value = item.worker_name || "Pekerja Lapangan";
    }

    formConfirmStatus.value = item.confirmation_status || "Menunggu Konfirmasi";
    formClarification.value = item.clarification || "";
    formStatusNotice.style.display = "none";

    // Summary Box Audit Trail
    if (item.confirmed_at && item.confirmed_at !== "-") {
      confirmedSummaryBox.style.display = "flex";
      summaryStatusBadge.outerHTML = getStatusBadge(item.confirmation_status);
      summaryConfirmedAt.textContent = item.confirmed_at;
      summaryClarificationText.textContent = item.clarification || "(Tidak ada catatan khusus)";
    } else {
      confirmedSummaryBox.style.display = "none";
    }

    evidenceModal.classList.add("show");
    evidenceModal.setAttribute("aria-hidden", "false");
  }

  function closeEvidenceModal() {
    evidenceModal.classList.remove("show");
    evidenceModal.setAttribute("aria-hidden", "true");
    modalImage.src = "";
  }

  btnModalClose.addEventListener("click", closeEvidenceModal);
  btnModalCloseFooter.addEventListener("click", closeEvidenceModal);

  evidenceModal.addEventListener("click", (e) => {
    if (e.target === evidenceModal) closeEvidenceModal();
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && evidenceModal.classList.contains("show")) {
      closeEvidenceModal();
    }
  });

  // Submit Konfirmasi Pihak Terlanggar
  formConfirmViolation.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (isSubmittingConfirm) return;

    const violationId = formViolationId.value;
    const workerName = formWorkerName.value.trim();
    const status = formConfirmStatus.value;
    const clarification = formClarification.value.trim();

    if (!violationId) return;

    isSubmittingConfirm = true;
    btnSubmitConfirm.disabled = true;
    btnSubmitConfirm.textContent = "Menyimpan Berita Acara...";
    formStatusNotice.style.display = "none";

    try {
      const res = await fetch(`/api/violations/${violationId}/confirm`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          status: status,
          clarification: clarification,
          worker_name: workerName,
        }),
      });

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || "Gagal menyimpan konfirmasi.");
      }

      const data = await res.json();
      formStatusNotice.className = "form-notice success";
      formStatusNotice.textContent = "Berita acara konfirmasi berhasil disimpan!";
      formStatusNotice.style.display = "block";

      showToast(`Berita Acara #${violationId} berhasil diverifikasi`, "success");

      // Update cache
      const itemIndex = cachedViolationItems.findIndex((i) => i.id === parseInt(violationId, 10));
      if (itemIndex !== -1 && data.item) {
        cachedViolationItems[itemIndex] = data.item;
        renderLogsTable();
      }

      lastLogSignature = "";
      setTimeout(() => {
        closeEvidenceModal();
      }, 700);
    } catch (err) {
      formStatusNotice.className = "form-notice error";
      formStatusNotice.textContent = err.message;
      formStatusNotice.style.display = "block";
      showToast(err.message, "danger");
    } finally {
      isSubmittingConfirm = false;
      btnSubmitConfirm.disabled = false;
      btnSubmitConfirm.textContent = "Simpan Berita Acara";
    }
  });

  // ==========================================================================
  // Kontrol Video (Unggah MP4, Sampel, Webcam, Hentikan)
  // ==========================================================================
  btnUpload.addEventListener("click", () => {
    videoFileInput.click();
  });

  videoFileInput.addEventListener("change", async () => {
    const file = videoFileInput.files[0];
    if (!file) return;

    showError("");
    const originalText = btnUpload.textContent;
    btnUpload.textContent = "Memuat Video...";
    btnUpload.disabled = true;

    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch("/api/stream/upload", {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data.detail || "Gagal mengunggah video.");
      }

      showToast(`Rekaman ${file.name} berhasil diputar`, "success");
      fetchStatus();
    } catch (err) {
      showError(err.message);
      showToast(err.message, "danger");
    } finally {
      btnUpload.textContent = originalText;
      btnUpload.disabled = false;
      videoFileInput.value = "";
    }
  });

  btnSample.addEventListener("click", async () => {
    showError("");
    btnSample.disabled = true;
    try {
      const res = await fetch("/api/stream/sample", { method: "POST" });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data.detail || "Gagal memutar video sampel.");
      }
      showToast("Video sampel konstruksi diputar", "success");
      fetchStatus();
    } catch (err) {
      showError(err.message);
      showToast(err.message, "danger");
    } finally {
      btnSample.disabled = false;
    }
  });

  btnWebcam.addEventListener("click", async () => {
    showError("");
    btnWebcam.disabled = true;
    try {
      const res = await fetch("/api/stream/webcam", { method: "POST" });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data.detail || "Kamera lokal gagal dibuka.");
      }
      showToast("Webcam lokal aktif", "success");
      fetchStatus();
    } catch (err) {
      showError(err.message);
      showToast(err.message, "danger");
    } finally {
      btnWebcam.disabled = false;
    }
  });

  btnStop.addEventListener("click", async () => {
    showError("");
    btnStop.disabled = true;
    try {
      await fetch("/api/stream/stop", { method: "POST" });
      showToast("Streaming dihentikan", "info");
      fetchStatus();
    } catch {
      // Abaikan
    } finally {
      btnStop.disabled = false;
    }
  });

  // Hapus Semua Riwayat Sekaligus (Admin Only)
  btnClearLogs.addEventListener("click", async () => {
    const confirmed = confirm(
      "Apakah Anda yakin ingin menghapus SELURUH riwayat pelanggaran dan seluruh file foto bukti tangkapan layar?"
    );
    if (!confirmed) return;

    try {
      const res = await fetch("/api/logs", { method: "DELETE" });
      if (res.ok) {
        cachedViolationItems = [];
        lastLogSignature = "";
        renderLogsTable();
        fetchStatus();
        showToast("Seluruh riwayat berhasil dibersihkan", "success");
      }
    } catch {
      showToast("Gagal membersihkan riwayat", "danger");
    }
  });

  // Utility Escaping HTML
  function escapeHtml(str) {
    if (!str) return "";
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  // Inisialisasi Pertama Kali & Interval Polling
  fetchStatus();
  fetchLogs();

  setInterval(fetchStatus, 1500);
  setInterval(fetchLogs, 1500);
});
