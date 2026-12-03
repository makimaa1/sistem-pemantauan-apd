/**
 * Logika Kontrol Antarmuka Ruang Kontrol K3 Pemantauan APD
 * Murni Vanilla JavaScript tanpa dependensi eksternal (100% offline-safe).
 * Mendukung RBAC Token, Alur Konfirmasi Pekerja -> Keputusan & Sanksi Kantor,
 * Rekap Kepatuhan Pekerja, Pemilihan Video Sampel, dan Cetak Berita Acara / SP.
 */

document.addEventListener("DOMContentLoaded", () => {
  // ==========================================================================
  // State Sesi Pengguna & Autentikasi
  // ==========================================================================
  let currentUser = null;
  let authToken = sessionStorage.getItem("apd_token") || "";
  let cachedViolationItems = [];
  let lastLogSignature = null;
  let staffScope = "mine";
  let isSubmittingConfirm = false;
  let isSubmittingSanction = false;

  // Elemen Login
  const loginOverlay = document.getElementById("loginOverlay");
  const formLogin = document.getElementById("formLogin");
  const loginUsername = document.getElementById("loginUsername");
  const loginPassword = document.getElementById("loginPassword");
  const loginError = document.getElementById("loginError");
  const btnSubmitLogin = document.getElementById("btnSubmitLogin");

  // Elemen Header & Akun
  const headerUserAvatar = document.getElementById("headerUserAvatar");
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

  // Elemen Metrik & Visualisasi
  const metricSource = document.getElementById("metricSource");
  const metricTotal = document.getElementById("metricTotal");
  const metricHelmet = document.getElementById("metricHelmet");
  const metricVest = document.getElementById("metricVest");
  const metricPending = document.getElementById("metricPending");
  const ratioBarHelmet = document.getElementById("ratioBarHelmet");
  const ratioBarVest = document.getElementById("ratioBarVest");
  const metricVerifyPct = document.getElementById("metricVerifyPct");
  const metricVerifySub = document.getElementById("metricVerifySub");
  const verifyBarFill = document.getElementById("verifyBarFill");
  const verifyRingProgress = document.getElementById("verifyRingProgress");
  const videoStageBox = document.getElementById("videoStageBox");
  const stageLiveDot = document.getElementById("stageLiveDot");
  const stageSourceLabel = document.getElementById("stageSourceLabel");
  const feedCountPill = document.getElementById("feedCountPill");

  // Elemen Staff Personal Callout & Command Palette
  const staffFocusCard = document.getElementById("staffFocusCard");
  const staffFocusTitle = document.getElementById("staffFocusTitle");
  const staffFocusDesc = document.getElementById("staffFocusDesc");
  const btnStaffJumpIncidents = document.getElementById("btnStaffJumpIncidents");
  const btnOpenCmd = document.getElementById("btnOpenCmd");
  const cmdPaletteOverlay = document.getElementById("cmdPaletteOverlay");
  const cmdInput = document.getElementById("cmdInput");
  const cmdList = document.getElementById("cmdList");

  // Elemen Kontrol Video
  const adminVideoControls = document.getElementById("adminVideoControls");
  const staffVideoInfo = document.getElementById("staffVideoInfo");
  const videoFileInput = document.getElementById("videoFileInput");
  const sampleVideoSelect = document.getElementById("sampleVideoSelect");
  const btnUpload = document.getElementById("btnUpload");
  const btnSample = document.getElementById("btnSample");
  const btnWebcam = document.getElementById("btnWebcam");
  const btnStop = document.getElementById("btnStop");
  const controlError = document.getElementById("controlError");
  const streamResolutionInfo = document.getElementById("streamResolutionInfo");

  // Elemen Tabel Riwayat, Filter, Search, Views, Galeri & Rekap Pekerja
  const staffScopePills = document.getElementById("staffScopePills");
  const filterStatus = document.getElementById("filterStatus");
  const filterWorker = document.getElementById("filterWorker");
  const searchInput = document.getElementById("searchInput");
  const recentTableBody = document.getElementById("recentTableBody");
  const logsTableBody = document.getElementById("logsTableBody");
  const galleryGrid = document.getElementById("galleryGrid");
  const workersTableBody = document.getElementById("workersTableBody");
  const navBadgePending = document.getElementById("navBadgePending");
  const btnViewAllIncidents = document.getElementById("btnViewAllIncidents");
  const btnClearLogs = document.getElementById("btnClearLogs");

  // Elemen Tahap 01: Operator CCTV (Identifikasi & Usulan Sanksi)
  const adminAssignBox = document.getElementById("adminAssignBox");
  const assignWorkerSelect = document.getElementById("assignWorkerSelect");
  const assignProposedSanction = document.getElementById("assignProposedSanction");
  const assignOperatorNotes = document.getElementById("assignOperatorNotes");
  const operatorLockNotice = document.getElementById("operatorLockNotice");
  const btnAssignWorker = document.getElementById("btnAssignWorker");

  const operatorReportReadonly = document.getElementById("operatorReportReadonly");
  const readonlyAssignedAt = document.getElementById("readonlyAssignedAt");
  const readonlyAssignedBy = document.getElementById("readonlyAssignedBy");
  const readonlyProposedSanction = document.getElementById("readonlyProposedSanction");
  const readonlyOperatorNotes = document.getElementById("readonlyOperatorNotes");

  // Elemen Modal Berita Acara & Sanksi Kantor
  const evidenceModal = document.getElementById("evidenceModal");
  const modalIncidentId = document.getElementById("modalIncidentId");
  const modalStatusHeaderBadge = document.getElementById("modalStatusHeaderBadge");
  const btnModalClose = document.getElementById("btnModalClose");
  const btnModalCloseFooter = document.getElementById("btnModalCloseFooter");
  const btnPrintReport = document.getElementById("btnPrintReport");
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

  // Tahap 1: Konfirmasi Pekerja
  const staffOwnershipNotice = document.getElementById("staffOwnershipNotice");
  const formConfirmViolation = document.getElementById("formConfirmViolation");
  const formViolationId = document.getElementById("formViolationId");
  const formWorkerName = document.getElementById("formWorkerName");
  const formConfirmStatus = document.getElementById("formConfirmStatus");
  const formClarification = document.getElementById("formClarification");
  const formStatusNotice = document.getElementById("formStatusNotice");
  const btnSubmitConfirm = document.getElementById("btnSubmitConfirm");

  // Tahap 2: Keputusan & Sanksi Kantor
  const adminSanctionSection = document.getElementById("adminSanctionSection");
  const formOfficeSanction = document.getElementById("formOfficeSanction");
  const formOfficeDecision = document.getElementById("formOfficeDecision");
  const formSanctionLevel = document.getElementById("formSanctionLevel");
  const formOfficeNotes = document.getElementById("formOfficeNotes");
  const sanctionStatusNotice = document.getElementById("sanctionStatusNotice");
  const btnSubmitSanction = document.getElementById("btnSubmitSanction");

  const staffSanctionReadonly = document.getElementById("staffSanctionReadonly");
  const readonlyDecidedAt = document.getElementById("readonlyDecidedAt");
  const readonlyOfficeDecision = document.getElementById("readonlyOfficeDecision");
  const readonlySanctionLevel = document.getElementById("readonlySanctionLevel");
  const readonlyOfficeNotes = document.getElementById("readonlyOfficeNotes");

  const confirmedSummaryBox = document.getElementById("confirmedSummaryBox");
  const summaryStatusBadge = document.getElementById("summaryStatusBadge");
  const summaryConfirmedAt = document.getElementById("summaryConfirmedAt");
  const summaryClarificationText = document.getElementById("summaryClarificationText");

  const toastContainer = document.getElementById("toastContainer");

  // ==========================================================================
  // Helper Fetch dengan X-Auth-Token & Penanganan Sesi 401
  // ==========================================================================
  async function apiFetch(url, options = {}) {
    const headers = new Headers(options.headers || {});
    if (authToken) {
      headers.set("X-Auth-Token", authToken);
    }
    const res = await fetch(url, { ...options, headers });
    if (res.status === 401 && url !== "/api/auth/login") {
      clearLocalSession(true);
    }
    return res;
  }

  function showToast(message, type = "info") {
    if (!toastContainer) return;
    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    toastContainer.appendChild(toast);

    requestAnimationFrame(() => toast.classList.add("show"));

    setTimeout(() => {
      toast.classList.remove("show");
      setTimeout(() => toast.remove(), 300);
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
  // Alur Autentikasi Pengguna & RBAC
  // ==========================================================================
  function clearLocalSession(showExpiredMsg = false) {
    currentUser = null;
    authToken = "";
    cachedViolationItems = [];
    lastLogSignature = null;
    sessionStorage.removeItem("apd_user");
    sessionStorage.removeItem("apd_token");

    // Bersihkan seluruh DOM data sesi sebelumnya agar tidak bocor saat ganti akun
    if (recentTableBody) recentTableBody.innerHTML = "";
    if (logsTableBody) logsTableBody.innerHTML = "";
    if (galleryGrid) galleryGrid.innerHTML = "";
    if (workersTableBody) workersTableBody.innerHTML = "";
    if (staffFocusCard) staffFocusCard.style.display = "none";
    if (feedCountPill) feedCountPill.textContent = "0";

    loginUsername.value = "";
    loginPassword.value = "";
    loginError.style.display = showExpiredMsg ? "block" : "none";
    if (showExpiredMsg) {
      loginError.textContent = "Sesi telah berakhir. Silakan masuk kembali.";
    }
    loginOverlay.classList.add("show");
    loginOverlay.setAttribute("aria-hidden", "false");
  }

  function applyUserPermissions() {
    if (!currentUser) return;

    const role = currentUser.role;
    const isOperator = role === "operator";
    const isManager = role === "manager";
    const isStaff = role === "staff";

    if (isOperator) {
      headerUserRole.textContent = "OPERATOR";
      headerUserRole.className = "user-role-tag user-role-admin";
    } else if (isManager) {
      headerUserRole.textContent = "VALIDATOR";
      headerUserRole.className = "user-role-tag user-role-manager";
    } else {
      headerUserRole.textContent = "STAFF";
      headerUserRole.className = "user-role-tag user-role-staff";
    }

    headerUserName.textContent = currentUser.name;
    if (headerUserAvatar) {
      headerUserAvatar.textContent = (currentUser.name || "U").trim().charAt(0).toUpperCase();
    }

    if (isOperator) {
      adminVideoControls.style.display = "flex";
      staffVideoInfo.style.display = "none";
      btnClearLogs.style.display = "none";
      if (staffScopePills) staffScopePills.style.display = "none";
      if (filterWorker) filterWorker.style.display = "inline-block";
    } else if (isManager) {
      adminVideoControls.style.display = "none";
      staffVideoInfo.style.display = "block";
      staffVideoInfo.textContent =
        "Mode Manajer K3 (Validator Pihak Ketiga) — Anda berwenang memvalidasi bukti & mengesahkan sanksi SP. Kontrol kamera berada di bawah Operator CCTV.";
      btnClearLogs.style.display = "inline-flex";
      if (staffScopePills) staffScopePills.style.display = "none";
      if (filterWorker) filterWorker.style.display = "inline-block";
    } else if (isStaff) {
      adminVideoControls.style.display = "none";
      staffVideoInfo.style.display = "block";
      staffVideoInfo.textContent =
        "Mode Pekerja Lapangan — Anda dapat memantau feed dan mengisi konfirmasi/klarifikasi pada insiden atas nama Anda.";
      btnClearLogs.style.display = "none";
      staffScope = "mine";
      if (staffScopePills) {
        staffScopePills.style.display = "flex";
        staffScopePills.querySelectorAll(".pill-scope").forEach((p) => {
          p.classList.toggle("active", p.dataset.scope === "mine");
        });
      }
      if (filterWorker) filterWorker.style.display = "none";
    }

    // Privasi Ekspor CSV: hanya Operator & Manajer yang dapat mengunduh rekap seluruh pekerja
    document.querySelectorAll('a[href^="/api/reports/export-csv"]').forEach((link) => {
      if (isStaff) {
        link.style.display = "none";
      } else {
        link.style.display = "";
        link.href = `/api/reports/export-csv?token=${encodeURIComponent(authToken || "")}`;
      }
    });

    if (filterStatus) filterStatus.value = "Semua";
    if (filterWorker) filterWorker.value = "";
    if (searchInput) searchInput.value = "";

    cachedViolationItems = [];
    lastLogSignature = null;
    fetchLogs();
    fetchWorkersSummary();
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
      authToken = data.token || "";
      sessionStorage.setItem("apd_user", JSON.stringify(currentUser));
      sessionStorage.setItem("apd_token", authToken);

      loginOverlay.classList.remove("show");
      loginOverlay.setAttribute("aria-hidden", "true");

      applyUserPermissions();
      fetchSampleVideos();
      fetchWorkersSummary();
      showToast(`Berhasil masuk sebagai ${currentUser.name}`, "success");
    } catch (err) {
      loginError.textContent = err.message;
      loginError.style.display = "block";
    } finally {
      btnSubmitLogin.disabled = false;
      btnSubmitLogin.textContent = "Masuk";
    }
  }

  formLogin.addEventListener("submit", (e) => {
    e.preventDefault();
    const uname = loginUsername.value.trim();
    const passwd = loginPassword.value.trim();
    if (uname && passwd) handleLogin(uname, passwd);
  });

  document.querySelectorAll(".quick-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      const uname = chip.dataset.user || "";
      loginUsername.value = uname;
      loginPassword.value = "123";
      handleLogin(uname, "123");
    });
  });

  btnLogout.addEventListener("click", async () => {
    try {
      await apiFetch("/api/auth/logout", { method: "POST" });
    } catch {
      // Abaikan error logout
    }
    clearLocalSession(false);
    showToast("Anda telah keluar dari sesi ruang kontrol", "info");
  });

  // Validasi sesi tersimpan terhadap backend agar token tidak basi setelah server restart
  async function restoreSession() {
    const savedUserJson = sessionStorage.getItem("apd_user");
    const savedToken = sessionStorage.getItem("apd_token");
    if (!savedUserJson || !savedToken) return;

    try {
      authToken = savedToken;
      const res = await fetch("/api/auth/me", {
        headers: { "X-Auth-Token": savedToken },
      });
      if (!res.ok) {
        clearLocalSession(false);
        return;
      }
      const data = await res.json();
      currentUser = data.user;
      sessionStorage.setItem("apd_user", JSON.stringify(currentUser));
      loginOverlay.classList.remove("show");
      loginOverlay.setAttribute("aria-hidden", "true");
      applyUserPermissions();
    } catch {
      clearLocalSession(false);
    }
  }

  // ==========================================================================
  // Daftar Video Sampel (/api/stream/samples)
  // ==========================================================================
  async function fetchSampleVideos() {
    if (!sampleVideoSelect) return;
    try {
      const res = await fetch("/api/stream/samples");
      if (!res.ok) return;
      const data = await res.json();
      const items = data.items || [];
      if (items.length === 0) return;

      const prevVal = sampleVideoSelect.value;
      sampleVideoSelect.innerHTML = items
        .map((f) => {
          const displayLabel = f.label || f.filename;
          const shortName = displayLabel.length > 38 ? `${displayLabel.slice(0, 35)}...` : displayLabel;
          return `<option value="${escapeHtml(f.filename)}" title="${escapeHtml(displayLabel)}">${escapeHtml(shortName)}</option>`;
        })
        .join("");

      if (prevVal && items.some((f) => f.filename === prevVal)) {
        sampleVideoSelect.value = prevVal;
      }
    } catch {
      // Abaikan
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

      if (data.stream_active) {
        cameraStatusDot.className = "status-dot dot-active";
        cameraStatusText.textContent = "LIVE";
        streamResolutionInfo.textContent = "Siaran Aktif";
        if (videoStageBox) videoStageBox.classList.add("is-live");
        if (stageLiveDot) stageLiveDot.className = "status-dot dot-active";
        if (stageSourceLabel) stageSourceLabel.textContent = `LIVE · ${data.source_name || "KAMERA"}`;
      } else {
        cameraStatusDot.className = "status-dot dot-inactive";
        cameraStatusText.textContent = "SIAGA";
        streamResolutionInfo.textContent = "Kamera Siaga";
        if (videoStageBox) videoStageBox.classList.remove("is-live");
        if (stageLiveDot) stageLiveDot.className = "status-dot dot-inactive";
        if (stageSourceLabel) stageSourceLabel.textContent = "STANDBY";
      }

      if (data.detection_mode === "FALLBACK_DEMO") {
        modelInfoText.textContent = `${data.model_name} [Fallback]`;
      } else {
        modelInfoText.textContent = data.model_name || "best.pt";
      }

      fpsText.textContent = `${Number(data.fps || 0).toFixed(1)} FPS`;
      metricSource.textContent = data.source_name || "Belum Dipilih";

      if (data.stats) {
        const total = Number(data.stats.total || 0);
        const noHelmet = Number(data.stats.no_helmet || 0);
        const noVest = Number(data.stats.no_vest || 0);
        const pending = Number(data.stats.pending_conf || 0);

        metricTotal.textContent = total;
        metricHelmet.textContent = noHelmet;
        metricVest.textContent = noVest;
        metricPending.textContent = pending;

        if (navBadgePending && (!currentUser || currentUser.role !== "staff")) {
          navBadgePending.textContent = pending;
          navBadgePending.style.display = pending > 0 ? "inline-block" : "none";
        }

        const sumSplit = noHelmet + noVest;
        if (ratioBarHelmet && ratioBarVest) {
          if (sumSplit === 0) {
            ratioBarHelmet.style.width = "50%";
            ratioBarVest.style.width = "50%";
          } else {
            const hPct = Math.round((noHelmet / sumSplit) * 100);
            ratioBarHelmet.style.width = `${hPct}%`;
            ratioBarVest.style.width = `${100 - hPct}%`;
          }
        }

        const verified = Math.max(0, total - pending);
        const pct = total === 0 ? 100 : Math.round((verified / total) * 100);
        if (metricVerifyPct) metricVerifyPct.textContent = `${pct}%`;
        if (metricVerifySub) {
          const sanctioned = Number(data.stats.sanctioned_count || 0);
          metricVerifySub.textContent =
            total === 0
              ? "Belum ada insiden"
              : `${verified}/${total} dikonfirmasi · ${sanctioned} diberi sanksi`;
        }
        if (verifyBarFill) {
          verifyBarFill.style.width = `${pct}%`;
        }
        if (verifyRingProgress) {
          const circumference = 201.06;
          const offset = circumference - (pct / 100) * circumference;
          verifyRingProgress.style.strokeDashoffset = offset.toFixed(1);
          verifyRingProgress.style.stroke = pct >= 70 ? "#0F766E" : pct >= 40 ? "#B45309" : "#C81E1E";
        }
      }
    } catch {
      // Penanganan jaringan tanpa crash
    }
  }

  // ==========================================================================
  // Helper Format Pelanggaran, Status Konfirmasi & Sanksi Kantor
  // ==========================================================================
  function formatViolationDetail(type) {
    if (type.includes("Helm") && type.includes("Rompi")) {
      return {
        hasNoHelmet: true,
        hasNoVest: true,
      };
    }
    if (type.includes("Helm")) {
      return {
        hasNoHelmet: true,
        hasNoVest: false,
      };
    }
    return {
      hasNoHelmet: false,
      hasNoVest: true,
    };
  }

  function getStatusBadge(status) {
    if (!status || status === "Menunggu Konfirmasi") {
      return `<span class="status-badge badge-pending">Menunggu Konfirmasi</span>`;
    }
    if (status.includes("Mengakui") || status.includes("Valid")) {
      return `<span class="status-badge badge-confirmed">Mengakui</span>`;
    }
    if (status.includes("Bantahan") || status.includes("Klarifikasi")) {
      return `<span class="status-badge badge-clarification">Klarifikasi</span>`;
    }
    return `<span class="status-badge badge-dismissed">Dibatalkan Admin</span>`;
  }

  function getSanctionBadge(item) {
    const dec = item.office_decision || "Menunggu Review";
    const lvl = item.sanction_level || "Belum Ditetapkan";
    const prop = item.proposed_sanction || "Belum Diusulkan";
    if (dec === "Terbukti Melanggar") {
      return `<span class="status-badge badge-danger">${escapeHtml(lvl)}</span>`;
    }
    if (dec === "Bantahan Diterima" || dec === "Dibatalkan (False Positive)") {
      return `<span class="status-badge badge-confirmed">Bebas Sanksi</span>`;
    }
    if (prop && prop !== "Belum Diusulkan") {
      return `<span class="status-badge badge-clarification">Usulan: ${escapeHtml(prop)}</span>`;
    }
    return `<span class="status-badge badge-dismissed">Menunggu Validator</span>`;
  }

  function applyStatusBadgeEl(el, status) {
    if (!el) return;
    if (!status || status === "Menunggu Konfirmasi") {
      el.className = "status-badge badge-pending";
      el.textContent = "Menunggu Konfirmasi";
    } else if (status.includes("Mengakui") || status.includes("Valid")) {
      el.className = "status-badge badge-confirmed";
      el.textContent = "Dikonfirmasi (Mengakui)";
    } else if (status.includes("Bantahan") || status.includes("Klarifikasi")) {
      el.className = "status-badge badge-clarification";
      el.textContent = "Bantahan / Klarifikasi";
    } else {
      el.className = "status-badge badge-dismissed";
      el.textContent = "Dibatalkan Admin";
    }
  }

  function applyOfficeDecisionEl(el, decision) {
    if (!el) return;
    if (decision === "Terbukti Melanggar") {
      el.className = "status-badge badge-danger";
      el.textContent = "Terbukti Melanggar (Disahkan)";
    } else if (decision === "Bantahan Diterima") {
      el.className = "status-badge badge-confirmed";
      el.textContent = "Bantahan Diterima (Bebas Sanksi)";
    } else if (decision === "Dibatalkan (False Positive)") {
      el.className = "status-badge badge-confirmed";
      el.textContent = "Dibatalkan (False Positive)";
    } else {
      el.className = "status-badge badge-pending";
      el.textContent = "Menunggu Validasi Atasan";
    }
  }

  // ==========================================================================
  // Navigasi Multi-View (Overview, Riwayat, Galeri, Rekap Pekerja)
  // ==========================================================================
  const navItems = document.querySelectorAll(".nav-item[data-view]");
  const viewSections = document.querySelectorAll(".view-section");

  function switchView(viewName) {
    navItems.forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.view === viewName);
    });
    viewSections.forEach((sec) => {
      sec.classList.toggle("active", sec.id === `view-${viewName}`);
    });
    if (viewName === "workers") {
      fetchWorkersSummary();
    }
  }

  navItems.forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });

  if (btnViewAllIncidents) {
    btnViewAllIncidents.addEventListener("click", () => switchView("incidents"));
  }

  if (btnStaffJumpIncidents) {
    btnStaffJumpIncidents.addEventListener("click", () => switchView("incidents"));
  }

  // ==========================================================================
  // Command Palette (Ctrl+K)
  // ==========================================================================
  function openCmdPalette() {
    if (!cmdPaletteOverlay) return;
    cmdPaletteOverlay.classList.add("show");
    cmdPaletteOverlay.setAttribute("aria-hidden", "false");
    if (cmdInput) {
      cmdInput.value = "";
      filterCmdItems("");
      setTimeout(() => cmdInput.focus(), 20);
    }
  }

  function closeCmdPalette() {
    if (!cmdPaletteOverlay) return;
    cmdPaletteOverlay.classList.remove("show");
    cmdPaletteOverlay.setAttribute("aria-hidden", "true");
  }

  function filterCmdItems(q) {
    if (!cmdList) return;
    const term = q.trim().toLowerCase();
    cmdList.querySelectorAll(".cmd-item").forEach((item) => {
      const txt = item.textContent.toLowerCase();
      item.style.display = !term || txt.includes(term) ? "flex" : "none";
    });
  }

  if (btnOpenCmd) btnOpenCmd.addEventListener("click", openCmdPalette);
  if (cmdInput) cmdInput.addEventListener("input", () => filterCmdItems(cmdInput.value));
  if (cmdPaletteOverlay) {
    cmdPaletteOverlay.addEventListener("click", (e) => {
      if (e.target === cmdPaletteOverlay) closeCmdPalette();
    });
  }

  if (cmdList) {
    cmdList.querySelectorAll(".cmd-item").forEach((btn) => {
      btn.addEventListener("click", () => {
        const cmd = btn.dataset.cmd || "";
        closeCmdPalette();
        if (cmd.startsWith("view:")) {
          switchView(cmd.replace("view:", ""));
        } else if (cmd === "action:export") {
          if (currentUser && currentUser.role === "staff") {
            showToast("Ekspor CSV seluruh pekerja hanya tersedia untuk Operator & Manajer K3.", "warning");
          } else {
            window.location.href = `/api/reports/export-csv?token=${encodeURIComponent(authToken || "")}`;
          }
        } else if (cmd === "action:logout") {
          btnLogout.click();
        }
      });
    });
  }

  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      if (cmdPaletteOverlay && cmdPaletteOverlay.classList.contains("show")) {
        closeCmdPalette();
      } else if (!loginOverlay.classList.contains("show")) {
        openCmdPalette();
      }
    } else if (e.key === "Escape" && cmdPaletteOverlay && cmdPaletteOverlay.classList.contains("show")) {
      closeCmdPalette();
    }
  });

  if (staffScopePills) {
    staffScopePills.querySelectorAll(".pill-scope").forEach((pill) => {
      pill.addEventListener("click", () => {
        staffScopePills.querySelectorAll(".pill-scope").forEach((p) => p.classList.remove("active"));
        pill.classList.add("active");
        staffScope = pill.dataset.scope || "mine";
        lastLogSignature = null;
        fetchLogs();
      });
    });
  }

  document.querySelectorAll("#statusPills .pill-btn").forEach((pill) => {
    pill.addEventListener("click", () => {
      document.querySelectorAll("#statusPills .pill-btn").forEach((p) => p.classList.remove("active"));
      pill.classList.add("active");
      filterStatus.value = pill.dataset.status || "Semua";
      lastLogSignature = null;
      fetchLogs();
    });
  });

  if (searchInput) {
    searchInput.addEventListener("input", () => renderLogsTable());
  }

  // ==========================================================================
  // Polling & Render Riwayat Pelanggaran (/api/logs)
  // ==========================================================================
  async function fetchLogs() {
    if (!currentUser || !authToken) return;
    try {
      const statusVal = filterStatus.value;
      let workerVal = filterWorker.value;

      // Mode Staff: isolasi otomatis agar hanya melihat insiden miliknya (atau belum diidentifikasi jika memilih Klaim)
      if (currentUser && currentUser.role === "staff") {
        workerVal = staffScope === "unassigned" ? "Pekerja Lapangan" : currentUser.name;
      }

      const params = new URLSearchParams({ limit: "100" });
      if (statusVal && statusVal !== "Semua") params.append("status", statusVal);
      if (workerVal) params.append("worker_name", workerVal);

      const res = await apiFetch(`/api/logs?${params.toString()}`);
      if (!res.ok) return;
      const data = await res.json();
      const items = data.items || [];

      // Signature diffing lengkap agar perubahan laporan operator/klarifikasi/sanksi langsung terdeteksi
      const newSignature = items
        .map(
          (i) =>
            `${i.id}:${i.worker_name}:${i.assigned_by}:${i.proposed_sanction}:${i.operator_notes}:${i.confirmation_status}:${i.office_decision}:${i.sanction_level}:${i.sanction_points}`
        )
        .join("|");

      if (newSignature !== lastLogSignature) {
        lastLogSignature = newSignature;
        cachedViolationItems = items;
        renderLogsTable();
      }
    } catch {
      // Abaikan kegagalan jaringan sementara
    }
  }

  function formatWorkerLabel(name) {
    if (!name || name === "Pekerja Lapangan") {
      return `<span class="worker-unassigned">Belum Diidentifikasi (CCTV)</span>`;
    }
    return `<span class="worker-cell">${escapeHtml(name)}</span>`;
  }

  function buildTableRow(item, isAdmin) {
    const tr = document.createElement("tr");
    const timeStr = item.created_at ? item.created_at.split(" ")[1] || item.created_at : "-";
    const vDetail = formatViolationDetail(item.violation_type);
    const confPct = Math.round(Number(item.confidence || 0) * 100);

    const tags = [];
    if (vDetail.hasNoHelmet) tags.push(`<span class="v-tag v-tag-red">Tanpa Helm</span>`);
    if (vDetail.hasNoVest) tags.push(`<span class="v-tag v-tag-amber">Tanpa Rompi</span>`);

    tr.innerHTML = `
      <td>
        <img class="table-thumb" src="${escapeHtml(item.image_url)}" alt="Bukti" loading="lazy" data-id="${item.id}">
      </td>
      <td class="mono-text" title="${escapeHtml(item.created_at)}">${escapeHtml(timeStr)}</td>
      <td>${formatWorkerLabel(item.worker_name)}</td>
      <td><div class="tag-list">${tags.join("")}</div></td>
      <td class="mono-text">${confPct}%</td>
      <td>
        <div class="status-stack">
          ${getStatusBadge(item.confirmation_status)}
          ${getSanctionBadge(item)}
        </div>
      </td>
      <td class="col-right">
        <div class="row-actions">
          <button type="button" class="btn-action-view" data-id="${item.id}">Tinjau</button>
          ${isAdmin ? `<button type="button" class="btn-action-delete" data-id="${item.id}">Hapus</button>` : ""}
        </div>
      </td>
    `;
    return tr;
  }

  function bindRowEvents(container) {
    if (!container) return;
    container.querySelectorAll(".btn-action-view, .table-thumb, .gallery-card").forEach((el) => {
      el.addEventListener("click", () => {
        const id = parseInt(el.dataset.id, 10);
        const item = cachedViolationItems.find((i) => i.id === id);
        if (item) openEvidenceModal(item);
      });
    });

    container.querySelectorAll(".btn-action-delete").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const id = parseInt(btn.dataset.id, 10);
        handleDeleteSingleViolation(id);
      });
    });
  }

  function renderLogsTable() {
    const allItems = cachedViolationItems || [];
    const query = searchInput ? searchInput.value.trim().toLowerCase() : "";
    const filteredItems = query
      ? allItems.filter((item) =>
          (item.worker_name || "").toLowerCase().includes(query) ||
          (item.violation_type || "").toLowerCase().includes(query) ||
          (item.source_name || "").toLowerCase().includes(query) ||
          (item.confirmation_status || "").toLowerCase().includes(query) ||
          (item.sanction_level || "").toLowerCase().includes(query)
        )
      : allItems;

    if (feedCountPill) feedCountPill.textContent = allItems.length;
    const canDelete = currentUser && currentUser.role === "manager";

    if (recentTableBody) {
      if (allItems.length === 0) {
        recentTableBody.innerHTML = `<tr><td colspan="7" class="empty-cell">Belum ada catatan pelanggaran.</td></tr>`;
      } else {
        const frag = document.createDocumentFragment();
        allItems.slice(0, 6).forEach((item) => frag.appendChild(buildTableRow(item, canDelete)));
        recentTableBody.innerHTML = "";
        recentTableBody.appendChild(frag);
        bindRowEvents(recentTableBody);
      }
    }

    if (logsTableBody) {
      if (filteredItems.length === 0) {
        logsTableBody.innerHTML = `<tr><td colspan="7" class="empty-cell">Tidak ada catatan pelanggaran yang sesuai filter.</td></tr>`;
      } else {
        const frag = document.createDocumentFragment();
        filteredItems.forEach((item) => frag.appendChild(buildTableRow(item, canDelete)));
        logsTableBody.innerHTML = "";
        logsTableBody.appendChild(frag);
        bindRowEvents(logsTableBody);
      }
    }

    if (galleryGrid) {
      if (allItems.length === 0) {
        galleryGrid.innerHTML = `<div class="empty-gallery">Belum ada foto bukti pelanggaran.</div>`;
      } else {
        const frag = document.createDocumentFragment();
        allItems.forEach((item) => {
          const card = document.createElement("div");
          card.className = "gallery-card";
          card.dataset.id = item.id;
          const timeStr = item.created_at ? item.created_at.split(" ")[1] || item.created_at : "-";
          const vDetail = formatViolationDetail(item.violation_type);
          const confPct = Math.round(Number(item.confidence || 0) * 100);
          const tags = [];
          if (vDetail.hasNoHelmet) tags.push(`<span class="v-tag v-tag-red">Tanpa Helm</span>`);
          if (vDetail.hasNoVest) tags.push(`<span class="v-tag v-tag-amber">Tanpa Rompi</span>`);

          card.innerHTML = `
            <div class="gallery-media">
              <img src="${escapeHtml(item.image_url)}" alt="Bukti" loading="lazy">
              <span class="gallery-conf mono-text">${confPct}%</span>
            </div>
            <div class="gallery-body">
              <div class="gallery-top">
                <span class="gallery-worker">${escapeHtml(item.worker_name || "Pekerja Lapangan")}</span>
                <span class="gallery-time mono-text">${escapeHtml(timeStr)}</span>
              </div>
              <div class="tag-list">${tags.join("")}</div>
              <div class="gallery-foot">
                ${getSanctionBadge(item)}
                <span class="btn-link">Tinjau &rarr;</span>
              </div>
            </div>
          `;
          frag.appendChild(card);
        });
        galleryGrid.innerHTML = "";
        galleryGrid.appendChild(frag);
        bindRowEvents(galleryGrid);
      }
    }
  }

  // ==========================================================================
  // Rekap Kepatuhan & Poin Penalti Pekerja (/api/workers/summary)
  // ==========================================================================
  async function fetchWorkersSummary() {
    if (!workersTableBody || !currentUser || !authToken) return;
    try {
      const res = await apiFetch("/api/workers/summary");
      if (!res.ok) return;
      const data = await res.json();
      const items = data.items || [];

      // Update Staff Personal Focus Callout jika login sebagai Staff
      if (staffFocusCard) {
        if (currentUser && currentUser.role === "staff") {
          const mySummary = items.find(
            (w) => w.worker_name.toLowerCase() === currentUser.name.toLowerCase()
          );
          const myPending = mySummary ? mySummary.pending_confirmation : 0;
          const myPoints = mySummary ? mySummary.total_points : 0;
          const myProven = mySummary ? mySummary.proven_violations : 0;
          staffFocusTitle.textContent = `Halo, ${currentUser.name}`;
          staffFocusDesc.textContent = `Status kepatuhan: ${mySummary ? mySummary.compliance_status : "Patuh"} · ${myPending} insiden menunggu konfirmasi · ${myProven} pelanggaran terbukti (${myPoints} poin penalti).`;
          staffFocusCard.style.display = "flex";
          if (navBadgePending) {
            navBadgePending.textContent = myPending;
            navBadgePending.style.display = myPending > 0 ? "inline-block" : "none";
          }
        } else {
          staffFocusCard.style.display = "none";
        }
      }

      if (items.length === 0) {
        workersTableBody.innerHTML = `<tr><td colspan="7" class="empty-cell">Belum ada data pekerja.</td></tr>`;
        return;
      }

      workersTableBody.innerHTML = items
        .map((w) => {
          let badgeClass = "badge-confirmed";
          if (w.compliance_status === "Pembinaan") badgeClass = "badge-clarification";
          else if (w.compliance_status === "Peringatan") badgeClass = "badge-pending";
          else if (w.compliance_status === "Peringatan Keras" || w.compliance_status === "Kritis") {
            badgeClass = "badge-danger";
          }

          return `
            <tr>
              <td>${formatWorkerLabel(w.worker_name)}</td>
              <td class="mono-text">${w.total_incidents}</td>
              <td class="mono-text">${w.pending_confirmation}</td>
              <td class="mono-text"><strong>${w.proven_violations}</strong></td>
              <td class="mono-text"><strong>${w.total_points} poin</strong></td>
              <td>${escapeHtml(w.recommended_sanction)}</td>
              <td><span class="status-badge ${badgeClass}">${escapeHtml(w.compliance_status)}</span></td>
            </tr>
          `;
        })
        .join("");
    } catch {
      // Abaikan
    }
  }

  async function handleDeleteSingleViolation(id) {
    const ok = confirm(`Hapus catatan pelanggaran #${id} beserta foto tangkapan layarnya?`);
    if (!ok) return;

    try {
      const res = await apiFetch(`/api/logs/${id}`, { method: "DELETE" });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || "Gagal menghapus catatan pelanggaran.");
      }

      cachedViolationItems = cachedViolationItems.filter((i) => i.id !== id);
      lastLogSignature = null;
      renderLogsTable();
      fetchStatus();
      fetchWorkersSummary();
      showToast(`Pelanggaran #${id} berhasil dihapus`, "success");
    } catch (err) {
      showToast(err.message, "danger");
    }
  }

  filterStatus.addEventListener("change", () => {
    lastLogSignature = null;
    fetchLogs();
  });

  filterWorker.addEventListener("change", () => {
    lastLogSignature = null;
    fetchLogs();
  });

  // ==========================================================================
  // Modal Berita Acara 2-Tahap (Konfirmasi Pekerja + Sanksi Kantor)
  // ==========================================================================
  function openEvidenceModal(item) {
    const vDetail = formatViolationDetail(item.violation_type);
    const regCode = `#K3-APD-${String(item.id).padStart(4, "0")}`;
    const role = currentUser ? currentUser.role : "";
    const isOperator = role === "operator";
    const isManager = role === "manager";
    const isStaff = role === "staff";

    modalIncidentId.textContent = regCode;
    applyStatusBadgeEl(modalStatusHeaderBadge, item.confirmation_status);

    modalImage.src = item.image_url;
    modalHudSource.textContent = item.source_name || "CAM-01 CCTV";
    modalHudConf.textContent = `CONF: ${Math.round(Number(item.confidence || 0) * 100)}%`;
    modalHudTime.textContent = item.created_at || "-";

    btnOpenFullImage.href = item.image_url;
    if (btnPrintReport) {
      btnPrintReport.href = `/api/violations/${item.id}/print?token=${encodeURIComponent(authToken || "")}`;
    }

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

    // Tahap 1: Isi Form Konfirmasi Pekerja
    formViolationId.value = item.id;
    formStatusNotice.style.display = "none";
    sanctionStatusNotice.style.display = "none";

    const unassigned = !item.worker_name || item.worker_name === "Pekerja Lapangan" || item.worker_name === "Staff Lapangan";
    const isOwnIncident = currentUser && (unassigned || item.worker_name.toLowerCase() === currentUser.name.toLowerCase());
    const isFinalDecided = (item.office_decision || "Menunggu Review") !== "Menunggu Review";
    const hasStaffConfirmed = (item.confirmation_status || "Menunggu Konfirmasi") !== "Menunggu Konfirmasi";

    // TAHAP 01: Laporan & Usulan Operator CCTV
    if (adminAssignBox && operatorReportReadonly) {
      if (isOperator) {
        adminAssignBox.style.display = "flex";
        operatorReportReadonly.style.display = "none";

        if (assignWorkerSelect && !unassigned) {
          const matchingOpt = Array.from(assignWorkerSelect.options).find(
            (o) => o.value.toLowerCase() === item.worker_name.toLowerCase()
          );
          if (matchingOpt) assignWorkerSelect.value = matchingOpt.value;
        }
        if (assignProposedSanction) {
          assignProposedSanction.value = item.proposed_sanction || "Belum Diusulkan";
        }
        if (assignOperatorNotes) {
          assignOperatorNotes.value = item.operator_notes || "";
        }

        if (isFinalDecided) {
          if (operatorLockNotice) {
            operatorLockNotice.textContent = `Insiden ini sudah disahkan oleh Manajer K3 (${item.office_decision}). Laporan Operator terkunci.`;
            operatorLockNotice.style.display = "block";
          }
          assignWorkerSelect.disabled = true;
          if (assignProposedSanction) assignProposedSanction.disabled = true;
          if (assignOperatorNotes) assignOperatorNotes.disabled = true;
          btnAssignWorker.disabled = true;
        } else if (hasStaffConfirmed && !unassigned) {
          if (operatorLockNotice) {
            operatorLockNotice.textContent = `Pekerja (${item.worker_name}) sudah mengirim konfirmasi. Nama terlapor terkunci demi integritas bukti; Anda masih dapat memperbarui usulan sanksi.`;
            operatorLockNotice.style.display = "block";
          }
          assignWorkerSelect.disabled = true;
          if (assignProposedSanction) assignProposedSanction.disabled = false;
          if (assignOperatorNotes) assignOperatorNotes.disabled = false;
          btnAssignWorker.disabled = false;
        } else {
          if (operatorLockNotice) operatorLockNotice.style.display = "none";
          assignWorkerSelect.disabled = false;
          if (assignProposedSanction) assignProposedSanction.disabled = false;
          if (assignOperatorNotes) assignOperatorNotes.disabled = false;
          btnAssignWorker.disabled = false;
        }
      } else {
        adminAssignBox.style.display = "none";
        operatorReportReadonly.style.display = "flex";
        if (readonlyAssignedAt) readonlyAssignedAt.textContent = item.assigned_at || "Deteksi Otomatis";
        if (readonlyAssignedBy) readonlyAssignedBy.textContent = item.assigned_by || "Sistem CCTV (Belum Ditugaskan Operator)";
        if (readonlyProposedSanction) readonlyProposedSanction.textContent = item.proposed_sanction || "Belum Diusulkan";
        if (readonlyOperatorNotes) {
          readonlyOperatorNotes.textContent =
            item.operator_notes || "Belum ada catatan lapangan tambahan dari Operator CCTV.";
        }
      }
    }

    // TAHAP 02: Konfirmasi & Klarifikasi Pekerja (HANYA editable oleh Staff terlapor!)
    formWorkerName.readOnly = true;
    if (isStaff) {
      formWorkerName.value = unassigned && currentUser ? currentUser.name : item.worker_name;

      if (!isOwnIncident) {
        staffOwnershipNotice.textContent = `Insiden ini tercatat atas nama ${item.worker_name}. Anda hanya dapat melihat detail tanpa mengubah konfirmasi milik pekerja lain.`;
        staffOwnershipNotice.style.display = "block";
        formConfirmStatus.disabled = true;
        formClarification.disabled = true;
        btnSubmitConfirm.disabled = true;
      } else if (isFinalDecided) {
        staffOwnershipNotice.textContent = `Berita acara ini sudah disahkan final oleh Manajer K3 (${item.office_decision}). Konfirmasi tidak dapat diubah lagi.`;
        staffOwnershipNotice.style.display = "block";
        formConfirmStatus.disabled = true;
        formClarification.disabled = true;
        btnSubmitConfirm.disabled = true;
      } else {
        staffOwnershipNotice.style.display = "none";
        formConfirmStatus.disabled = false;
        formClarification.disabled = false;
        btnSubmitConfirm.disabled = false;
      }

      const curSt = item.confirmation_status;
      if (curSt === "Dikonfirmasi (Mengakui)" || curSt === "Bantahan / Klarifikasi") {
        formConfirmStatus.value = curSt;
      } else {
        formConfirmStatus.value = "Dikonfirmasi (Mengakui)";
      }
    } else {
      // Operator & Manajer tidak boleh memalsukan konfirmasi pekerja (Segregation of Duties)
      formWorkerName.value = item.worker_name || "Pekerja Lapangan";
      staffOwnershipNotice.textContent =
        "Pemisahan Tugas (Anti-Curang): Hanya Pekerja Lapangan terlapor yang berhak mengisi atau mengubah pernyataan konfirmasi.";
      staffOwnershipNotice.style.display = "block";
      formConfirmStatus.disabled = true;
      formClarification.disabled = true;
      btnSubmitConfirm.disabled = true;
      const curSt = item.confirmation_status;
      formConfirmStatus.value =
        curSt === "Dikonfirmasi (Mengakui)" || curSt === "Bantahan / Klarifikasi"
          ? curSt
          : "Dikonfirmasi (Mengakui)";
    }

    formClarification.value = item.clarification || "";

    // TAHAP 03: Validasi & Pengesahan Atasan (Hanya Manajer K3 yang interaktif; Operator & Staff read-only)
    if (isManager) {
      adminSanctionSection.style.display = "flex";
      staffSanctionReadonly.style.display = "none";
      formOfficeDecision.value = item.office_decision || "Menunggu Review";
      formSanctionLevel.value = item.sanction_level || "Belum Ditetapkan";
      formOfficeNotes.value = item.office_notes || "";
      syncSanctionDropdownState();
    } else {
      adminSanctionSection.style.display = "none";
      staffSanctionReadonly.style.display = "flex";
      applyOfficeDecisionEl(readonlyOfficeDecision, item.office_decision || "Menunggu Review");
      readonlyDecidedAt.textContent = item.decided_at || "Belum disahkan";
      readonlySanctionLevel.textContent = `${item.sanction_level || "Belum Ditetapkan"} (${item.sanction_points || 0} poin)`;
      readonlyOfficeNotes.textContent =
        item.office_notes ||
        (item.decided_by
          ? `Disahkan oleh ${item.decided_by}.`
          : "Menunggu validasi & pengesahan dari Manajer K3 (Validator Pihak Ketiga).");
    }

    // Ringkasan Konfirmasi Tersimpan
    if (item.confirmed_at && item.confirmed_at !== "-") {
      confirmedSummaryBox.style.display = "flex";
      applyStatusBadgeEl(summaryStatusBadge, item.confirmation_status);
      summaryConfirmedAt.textContent = item.confirmed_at;
      summaryClarificationText.textContent = item.clarification || "(Tidak ada catatan khusus)";
    } else {
      confirmedSummaryBox.style.display = "none";
    }

    evidenceModal.classList.add("show");
    evidenceModal.setAttribute("aria-hidden", "false");
  }

  function syncSanctionDropdownState() {
    if (!formOfficeDecision || !formSanctionLevel) return;
    const dec = formOfficeDecision.value;
    if (dec === "Bantahan Diterima" || dec === "Dibatalkan (False Positive)") {
      formSanctionLevel.value = "Tidak Ada Sanksi";
      formSanctionLevel.disabled = true;
    } else if (dec === "Menunggu Review") {
      formSanctionLevel.value = "Belum Ditetapkan";
      formSanctionLevel.disabled = true;
    } else {
      formSanctionLevel.disabled = false;
      if (formSanctionLevel.value === "Belum Ditetapkan" || formSanctionLevel.value === "Tidak Ada Sanksi") {
        formSanctionLevel.value = "Teguran Lisan";
      }
    }
  }

  if (formOfficeDecision) {
    formOfficeDecision.addEventListener("change", syncSanctionDropdownState);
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
    if (e.key === "Escape" && evidenceModal.classList.contains("show")) closeEvidenceModal();
  });

  // Tahap 01: Operator CCTV — Identifikasi Pekerja & Ajukan Usulan Sanksi
  if (btnAssignWorker && assignWorkerSelect) {
    btnAssignWorker.addEventListener("click", async () => {
      const violationId = formViolationId.value;
      const targetWorker = assignWorkerSelect.value;
      const proposedSanction = assignProposedSanction ? assignProposedSanction.value : "Belum Diusulkan";
      const operatorNotes = assignOperatorNotes ? assignOperatorNotes.value.trim() : "";
      if (!violationId || !targetWorker) return;

      btnAssignWorker.disabled = true;
      btnAssignWorker.textContent = "Mengirim Laporan...";
      try {
        const res = await apiFetch(`/api/violations/${violationId}/assign`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            worker_name: targetWorker,
            proposed_sanction: proposedSanction,
            operator_notes: operatorNotes,
          }),
        });
        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          throw new Error(err.detail || "Gagal mengirim laporan operator.");
        }
        const data = await res.json();
        if (data.item) {
          const idx = cachedViolationItems.findIndex((i) => i.id === parseInt(violationId, 10));
          if (idx !== -1) cachedViolationItems[idx] = data.item;
          modalMetaWorker.textContent = data.item.worker_name;
          formWorkerName.value = data.item.worker_name;
          renderLogsTable();
        }
        lastLogSignature = null;
        fetchWorkersSummary();
        showToast(`Laporan #${violationId} ditugaskan ke ${targetWorker} (${proposedSanction})`, "success");
      } catch (err) {
        showToast(err.message, "danger");
      } finally {
        btnAssignWorker.disabled = false;
        btnAssignWorker.textContent = "Kirim Laporan & Usulan";
      }
    });
  }

  // Submit Tahap 1: Konfirmasi Pekerja
  formConfirmViolation.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (isSubmittingConfirm) return;

    const violationId = formViolationId.value;
    if (!violationId) return;

    isSubmittingConfirm = true;
    btnSubmitConfirm.disabled = true;
    btnSubmitConfirm.textContent = "Menyimpan...";
    formStatusNotice.style.display = "none";

    try {
      const res = await apiFetch(`/api/violations/${violationId}/confirm`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          status: formConfirmStatus.value,
          clarification: formClarification.value.trim(),
          worker_name: formWorkerName.value.trim(),
        }),
      });

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || "Gagal menyimpan konfirmasi.");
      }

      const data = await res.json();
      formStatusNotice.className = "form-notice success";
      formStatusNotice.textContent = "Konfirmasi pekerja berhasil disimpan.";
      formStatusNotice.style.display = "block";
      showToast(`Konfirmasi insiden #${violationId} tersimpan`, "success");

      if (data.item) {
        const idx = cachedViolationItems.findIndex((i) => i.id === parseInt(violationId, 10));
        if (idx !== -1) cachedViolationItems[idx] = data.item;
        applyStatusBadgeEl(modalStatusHeaderBadge, data.item.confirmation_status);
        modalMetaWorker.textContent = data.item.worker_name;
        if (confirmedSummaryBox && data.item.confirmed_at && data.item.confirmed_at !== "-") {
          confirmedSummaryBox.style.display = "flex";
          applyStatusBadgeEl(summaryStatusBadge, data.item.confirmation_status);
          summaryConfirmedAt.textContent = data.item.confirmed_at;
          summaryClarificationText.textContent = data.item.clarification || "(Tidak ada catatan khusus)";
        }
        renderLogsTable();
      }
      lastLogSignature = null;
      fetchStatus();
      fetchWorkersSummary();
    } catch (err) {
      formStatusNotice.className = "form-notice error";
      formStatusNotice.textContent = err.message;
      formStatusNotice.style.display = "block";
      showToast(err.message, "danger");
    } finally {
      isSubmittingConfirm = false;
      btnSubmitConfirm.disabled = false;
      btnSubmitConfirm.textContent = "Simpan Konfirmasi";
    }
  });

  // Submit Tahap 2: Keputusan & Sanksi Kantor (Khusus Admin)
  if (formOfficeSanction) {
    formOfficeSanction.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (isSubmittingSanction) return;

      const violationId = formViolationId.value;
      if (!violationId) return;

      isSubmittingSanction = true;
      btnSubmitSanction.disabled = true;
      btnSubmitSanction.textContent = "Menetapkan Sanksi...";
      sanctionStatusNotice.style.display = "none";

      try {
        const res = await apiFetch(`/api/violations/${violationId}/sanction`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            office_decision: formOfficeDecision.value,
            sanction_level: formSanctionLevel.value,
            office_notes: formOfficeNotes.value.trim(),
            worker_name: formWorkerName.value.trim(),
          }),
        });

        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          throw new Error(err.detail || "Gagal menetapkan sanksi kantor.");
        }

        const data = await res.json();
        sanctionStatusNotice.className = "form-notice success";
        sanctionStatusNotice.textContent = `Keputusan kantor & sanksi (${data.item.sanction_level}) berhasil ditetapkan!`;
        sanctionStatusNotice.style.display = "block";
        showToast(`Sanksi insiden #${violationId} ditetapkan: ${data.item.sanction_level}`, "success");

        if (data.item) {
          const idx = cachedViolationItems.findIndex((i) => i.id === parseInt(violationId, 10));
          if (idx !== -1) cachedViolationItems[idx] = data.item;
          modalMetaWorker.textContent = data.item.worker_name;
          renderLogsTable();
        }
        lastLogSignature = null;
        fetchStatus();
        fetchWorkersSummary();
      } catch (err) {
        sanctionStatusNotice.className = "form-notice error";
        sanctionStatusNotice.textContent = err.message;
        sanctionStatusNotice.style.display = "block";
        showToast(err.message, "danger");
      } finally {
        isSubmittingSanction = false;
        btnSubmitSanction.disabled = false;
        btnSubmitSanction.textContent = "Tetapkan Sanksi Kantor";
      }
    });
  }

  // ==========================================================================
  // Kontrol Video (Admin Only — Dilindungi RBAC Token)
  // ==========================================================================
  btnUpload.addEventListener("click", () => videoFileInput.click());

  videoFileInput.addEventListener("change", async () => {
    const file = videoFileInput.files[0];
    if (!file) return;

    showError("");
    btnUpload.disabled = true;

    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await apiFetch("/api/stream/upload", {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data.detail || "Gagal mengunggah video.");
      }

      showToast(`Rekaman ${file.name} berhasil diputar`, "success");
      fetchSampleVideos();
      fetchStatus();
    } catch (err) {
      showError(err.message);
      showToast(err.message, "danger");
    } finally {
      btnUpload.disabled = false;
      videoFileInput.value = "";
    }
  });

  btnSample.addEventListener("click", async () => {
    showError("");
    btnSample.disabled = true;
    try {
      const selected = sampleVideoSelect ? sampleVideoSelect.value : "";
      const url = selected
        ? `/api/stream/sample?filename=${encodeURIComponent(selected)}`
        : "/api/stream/sample";
      const res = await apiFetch(url, { method: "POST" });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data.detail || "Gagal memutar video sampel.");
      }
      const data = await res.json();
      showToast(`Memutar sampel: ${data.source}`, "success");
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
      const res = await apiFetch("/api/stream/webcam", { method: "POST" });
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
      const res = await apiFetch("/api/stream/stop", { method: "POST" });
      if (res.ok) {
        showToast("Streaming dihentikan", "info");
        fetchStatus();
      }
    } catch {
      // Abaikan
    } finally {
      btnStop.disabled = false;
    }
  });

  btnClearLogs.addEventListener("click", async () => {
    const confirmed = confirm(
      "Apakah Anda yakin ingin menghapus SELURUH riwayat pelanggaran dan seluruh file foto bukti tangkapan layar?"
    );
    if (!confirmed) return;

    try {
      const res = await apiFetch("/api/logs", { method: "DELETE" });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || "Gagal membersihkan riwayat.");
      }
      cachedViolationItems = [];
      lastLogSignature = null;
      renderLogsTable();
      fetchStatus();
      fetchWorkersSummary();
      showToast("Seluruh riwayat berhasil dibersihkan", "success");
    } catch (err) {
      showToast(err.message, "danger");
    }
  });

  function escapeHtml(str) {
    if (!str) return "";
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  // Inisialisasi
  restoreSession();
  fetchSampleVideos();
  fetchStatus();
  fetchLogs();
  fetchWorkersSummary();

  setInterval(fetchStatus, 1500);
  setInterval(fetchLogs, 1500);
});
