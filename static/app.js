/* 知构引擎 SCIG — commercial demo workbench
 * Vanilla JS, no build step. All analytical values come from /api/analyze.
 */

(() => {
  "use strict";

  const THEME_KEY = "zhigou.theme.v1";
  const THEMES = [
    { id: "paper", label: "纸页", hint: "档案纸 · 墨绿" },
    { id: "blueprint", label: "蓝图", hint: "蓝晒图 · 青蓝" },
    { id: "graphite", label: "石墨", hint: "暗房 · 石墨与铜" },
    { id: "specimen", label: "标本", hint: "标本纸 · 苔绿与赭石" },
  ];
  const THEME_COLORS = {
    paper: "#f2eee5",
    blueprint: "#0d2836",
    graphite: "#151819",
    specimen: "#e8e2d3",
  };
  const BADGE_HOME = { rx: -7, ry: 14 };

  const RECENT_KEY = "zhigou.demo.recent.v1";
  const DETAILS_TABS = ["models", "risk", "audit"];
  const DEFAULT_CONFIG = {
    bootstrap_samples: 36,
    cv_folds: 4,
    random_seed: 2026,
    experiment_constraints: {
      temperature_min: 40,
      temperature_max: 180,
      safety_max_temperature: 160,
      budget: 3.0,
      cost_weight: 0.08,
    },
  };
  const TRIGGER_LABELS = {
    extrapolation_disagreement: "外推区机制分歧",
    structured_residual_or_anomaly_pressure: "结构化残差 / 异常压力",
    no_hypothesis_passed_all_gates: "没有候选机制通过全部门控",
  };
  const SEVERITY_LABELS = {
    low: "低",
    medium: "中",
    high: "高",
    critical: "高",
  };
  const REGION_LABELS = {
    interpolation: "观测区间内",
    extrapolation: "外推区间",
  };
  const CAUSE_ORDER = ["entry_error", "measurement_error", "model_mismatch", "mechanism_change"];
  const CAUSE_CLASSES = {
    entry_error: "cause-entry",
    measurement_error: "cause-measurement",
    model_mismatch: "cause-mismatch",
    mechanism_change: "cause-mechanism",
  };
  const TRACE_LABELS = {
    normalize_and_preserve_provenance: ["标准化并保留原始值", "边界、单位与来源字段统一"],
    physics_constraint_gate: ["科学约束门控", "边界、单调性、可行域与参数可行性"],
    statistical_evidence_gate: ["统计证据门控", "AICc / BIC / 交叉验证比较候选机制"],
    identifiability_and_bootstrap_gate: ["稳定性与可识别性检查", "Bootstrap 参数稳定性与预测区间"],
    anomaly_posterior_attribution: ["异常后验归因", "异常点保留并给出可能原因与复核动作"],
    open_set_abstention_check: ["开放集拒答检查", "H_other 与后验熵判断是否形成唯一结论"],
    constrained_active_experiment_design: ["受约束的实验设计", "安全、温度、预算与成本权重下的下一实验点"],
  };
  const AUDIT_TAB_NAMES = ["rows", "contract", "trace"];

  const state = {
    bootstrap: null,
    scenarios: [],
    scenarioId: null,
    pendingScenarioId: null,
    detailsTab: "models",
    llmEnabled: false,
    interpretation: null,
    interpretationPending: false,
    interpretationRequestId: 0,
    interpretationCache: new Map(),
    prefetchedInterpretations: new Map(),
    prewarmPromises: new Map(),
    prewarmStarted: false,
    customMode: false,
    libraryFilter: "all",
    libraryCategories: [],
    currentTitle: "",
    currentDataset: null,
    currentSourceText: "",
    currentSourceName: "",
    result: null,
    selectedModelKey: null,
    showAllModels: false,
    auditTab: "rows",
    loading: false,
    lastAnalyzedAt: null,
    recent: [],
    currentRecentId: null,
    conversationId: null,
    assistantMessages: [],
    assistantLoading: false,
    reportMarkdown: "",
    auth: {
      ready: false,
      authenticated: false,
      user: null,
      persistent: null,
      sessionDays: 30,
      mode: "login",
      intent: "account",
      unavailable: false,
    },
    authBusy: false,
  };

  const el = {};
  const ELEMENT_IDS = [
    "appShell", "coverScreen", "coverAccountBtn", "enterWorkbenchBtn", "coverLibraryBtn",
    "coverEngineStatus", "coverPulseDot", "badgeField", "engineBadge", "homeCoverBtn", "themeColorMeta",
    "sidebar", "sidebarCloseBtn", "sidebarScrim", "menuBtn", "mainContent", "topbar", "content", "projectName",
    "accountBtn", "accountAvatar", "accountName", "accountAction",
    "engineStatusTitle", "engineStatusDetail", "enginePulseDot", "engineChip",
    "scenarioTabs", "openLibraryBtn", "libraryCount", "libraryDialog", "libraryFilters", "libraryLead", "libraryGrid", "libraryFooterCount",
    "connectionBanner", "connectionBannerText", "retryConnectionBtn",
    "brief", "decisionBadge", "decisionBadgeText",
    "briefTitle", "briefLead", "briefConfidenceInline", "briefRiskInline", "briefActionBtn",
    "briefEvidenceBtn", "briefReportBtn",
    "researchNote", "noteSource", "noteTitle", "noteBody", "noteFollowUpBtn", "evidenceChain",
    "chartPanel", "chartModelChip", "restoreRecommendedBtn", "backToRankingBtn", "chartLegendBand",
    "chartFrame", "chart", "chartTooltip", "chartCaption", "formulaText", "copyFormulaBtn",
    "rankingPanel", "rankingCount", "toggleAllModelsBtn", "rankingBody", "rankingFoot",
    "anomalyBadge", "anomalyList",
    "experimentPanel", "experimentConfirmBadge", "nextTemp", "nextExperimentCopy", "expPredicted",
    "expGain", "expCost", "expRegion", "experimentCandidates", "exportExperimentBtn", "openExperimentDetailBtn",
    "openSetPanel", "hotherValue", "hotherMeter", "openSetVerdict", "openSetSummary",
    "posteriorTotal", "posteriorStack", "posteriorLegend", "openSetTriggers", "openSetHelpBtn",
    "details", "detailsTabs", "detailsIndicator", "modelsTabCount", "riskTabCount", "detailsBody",
    "recentList", "recentWindow", "clearRecentBtn", "guideBtn",
    "dataDialog", "dataDrop", "pickFileBtn", "fileInput", "fileHint", "datasetInput",
    "tempUnitInput", "convUnitInput", "importError", "refillDemoBtn", "runImportBtn",
    "reportDialog", "reportPreview", "reportMetaTitle", "downloadMarkdownBtn", "downloadDocxBtn",
    "experimentDialog", "experimentDialogBody", "exportExperimentDialogBtn",
    "infoDialog", "infoDialogKicker", "infoDialogTitle", "infoDialogBody",
    "assistantDrawer", "assistantScrim", "assistantCloseBtn", "assistantContext", "assistantMessages",
    "assistantPrompts", "assistantForm", "assistantInput", "assistantSendBtn",
    "openAssistantBtn", "openImportBtn", "openReportBtn", "audit",
    "auditRows", "auditContract", "auditTrace", "auditHash", "auditFacts", "copyAuditBtn",
    "authDialog", "authTabs", "authTitle", "authLead", "authError",
    "loginForm", "loginEmail", "loginPassword", "loginSubmit",
    "registerForm", "registerName", "registerEmail", "registerPassword", "registerConfirm", "registerSubmit",
    "authDbNote", "authGuestBtn", "authCloseBtn",
    "accountDialog", "accountDialogTitle", "accountDialogAvatar", "accountDialogName", "accountDialogEmail",
    "accountCreatedAt", "accountLastLoginAt", "accountStorageNote", "accountLogoutBtn",
    "toastRegion",
  ];

  let scrollSpyFrame = null;
  let navLockUntil = 0;
  let navLockTimer = 0;
  let navPinned = null;
  const SECTION_IDS = ["brief", "evidence", "chartPanel", "details"];
  const SECTION_ALIASES = { experimentPanel: "chartPanel" };
  let resizeFrame = null;
  let currentTheme = "paper";
  let authReadyPromise = null;

  document.addEventListener("DOMContentLoaded", init);

  function init() {
    bindElements();
    initTheme();
    initCover();
    initBadge();
    initTilt();
    initFusion();
    bindEvents();
    bindAuthEvents();
    syncTopbarHeight();
    applyDetailsTabState({ instant: true });
    loadRecent();
    initializeAssistant();
    updateAssistantOpenState();
    loadAuthSession();
    loadBootstrap();
  }

  function bindElements() {
    ELEMENT_IDS.forEach((id) => {
      el[id] = document.getElementById(id);
    });
  }

  function on(node, event, handler, options) {
    if (node) node.addEventListener(event, handler, options);
  }

  // ---------------------------------------------------------------------------
  // Theme, cover, badge and tactile effects
  // ---------------------------------------------------------------------------

  function initTheme() {
    const initial = document.documentElement.dataset.theme;
    currentTheme = THEMES.some((theme) => theme.id === initial) ? initial : "paper";
    renderThemeSwitches();
    applyThemeUI(false);
    updateThemeIndicators(false);
    window.addEventListener("resize", () => updateThemeIndicators(false), { passive: true });
    if (document.fonts?.ready) {
      document.fonts.ready.then(() => updateThemeIndicators(false)).catch(() => {});
    }
  }

  function renderThemeSwitches() {
    document.querySelectorAll("[data-theme-switch]").forEach((switcher) => {
      switcher.setAttribute("role", "group");
      switcher.setAttribute("aria-label", switcher.getAttribute("aria-label") || "界面主题");
      switcher.innerHTML = `
        <span class="theme-goo" aria-hidden="true"><span class="goo-drop"></span><span class="goo-pill"></span></span>
        ${THEMES.map((theme) => `<button class="theme-option" type="button" data-theme-option="${theme.id}" aria-pressed="false" title="${escapeHtml(`${theme.label} · ${theme.hint}`)}">${escapeHtml(theme.label)}</button>`).join("")}
      `;
    });
  }

  function applyThemeUI(persist = true) {
    document.documentElement.dataset.theme = currentTheme;
    document.querySelectorAll("[data-theme-option]").forEach((button) => {
      const active = button.dataset.themeOption === currentTheme;
      button.setAttribute("aria-pressed", active ? "true" : "false");
    });
    if (el.themeColorMeta) {
      el.themeColorMeta.setAttribute("content", THEME_COLORS[currentTheme] || THEME_COLORS.paper);
    }
    if (persist) {
      try {
        localStorage.setItem(THEME_KEY, currentTheme);
      } catch (error) {}
    }
  }

  function setTheme(themeId) {
    if (!THEMES.some((theme) => theme.id === themeId) || themeId === currentTheme) return;
    const previous = currentTheme;
    currentTheme = themeId;
    updateThemeIndicators(true, previous, themeId);
    applyThemeUI(true);
  }

  function updateThemeIndicators(animate = false, fromTheme = null, toTheme = currentTheme) {
    document.querySelectorAll("[data-theme-switch]").forEach((switcher) => {
      const buttons = [...switcher.querySelectorAll(".theme-option")];
      const targetButton = buttons.find((button) => button.dataset.themeOption === toTheme);
      const pill = switcher.querySelector(".goo-pill");
      const drop = switcher.querySelector(".goo-drop");
      if (!targetButton || !targetButton.offsetWidth || !pill || !drop) return;
      const newX = targetButton.offsetLeft - 3;
      const newW = targetButton.offsetWidth;
      const fromButton = fromTheme ? buttons.find((button) => button.dataset.themeOption === fromTheme) : null;
      const oldX = fromButton ? fromButton.offsetLeft - 3 : newX;
      const oldW = fromButton ? fromButton.offsetWidth : newW;
      const applyGeometry = (x, width) => {
        pill.style.transform = `translateX(${x}px)`;
        pill.style.width = `${width}px`;
      };
      const placeDrop = (center) => {
        drop.style.transform = `translateX(${center - 5}px)`;
      };
      if (animate && switcher.dataset.ready === "1" && fromButton) {
        pill.style.transition = "none";
        drop.style.transition = "none";
        applyGeometry(oldX, oldW);
        placeDrop(oldX + oldW / 2);
        void switcher.offsetWidth;
        pill.style.transition = "";
        drop.style.transition = "";
        switcher.classList.add("is-fusing");
        window.requestAnimationFrame(() => {
          applyGeometry(newX, newW);
          placeDrop(newX + newW / 2);
        });
        window.clearTimeout(switcher._fuseTimer);
        switcher._fuseTimer = window.setTimeout(() => switcher.classList.remove("is-fusing"), 760);
      } else {
        pill.style.transition = "none";
        drop.style.transition = "none";
        applyGeometry(newX, newW);
        placeDrop(newX + newW / 2);
        void switcher.offsetWidth;
        pill.style.transition = "";
        drop.style.transition = "";
      }
      switcher.dataset.ready = "1";
    });
  }

  function initCover() {
    const skip = document.documentElement.classList.contains("skip-cover");
    const cover = el.coverScreen;
    if (skip) {
      document.body.classList.remove("cover-active");
      if (cover) {
        cover.hidden = true;
        cover.inert = true;
      }
      if (el.appShell) el.appShell.inert = false;
      return;
    }
    if (el.appShell) el.appShell.inert = true;
    if (cover) cover.inert = false;
    document.body.classList.add("cover-active");
  }

  function enterWorkbench({ library = false } = {}) {
    if (!document.body.classList.contains("cover-active")) {
      if (library) openLibraryDialog();
      return;
    }
    const cover = el.coverScreen;
    const reduced = prefersReducedMotion();
    document.body.classList.remove("cover-active");
    document.body.classList.add("cover-leaving");
    cover?.classList.add("is-leaving");
    if (el.appShell) el.appShell.inert = false;
    if (el.mainContent) el.mainContent.scrollTop = 0;
    const finish = () => {
      if (cover) {
        cover.hidden = true;
        cover.inert = true;
        cover.classList.remove("is-leaving");
      }
      document.body.classList.remove("cover-leaving");
      syncTopbarHeight();
      positionScenarioIndicator();
      positionDetailsIndicator();
      window.setTimeout(() => el.mainContent?.focus({ preventScroll: true }), 80);
      if (library) openLibraryDialog();
    };
    if (reduced) finish();
    else window.setTimeout(finish, 600);
  }

  function openCover() {
    closeNav();
    if (document.body.classList.contains("assistant-open")) closeAssistant();
    const cover = el.coverScreen;
    if (!cover) return;
    cover.hidden = false;
    cover.inert = false;
    cover.scrollTop = 0;
    cover.classList.remove("is-leaving");
    cover.classList.add("is-returning");
    document.body.classList.add("cover-active");
    if (el.appShell) el.appShell.inert = true;
    updateThemeIndicators(false);
    window.setTimeout(() => cover.classList.remove("is-returning"), 680);
    window.setTimeout(() => el.enterWorkbenchBtn?.focus({ preventScroll: true }), 140);
  }

  function initBadge() {
    const badge = el.engineBadge;
    const field = el.badgeField;
    if (!badge || !field) return;
    const pos = { rx: BADGE_HOME.rx, ry: BADGE_HOME.ry, vx: 0, vy: 0 };
    let dragging = false;
    let pointerId = null;
    let lastX = 0;
    let lastY = 0;
    let lastTime = 0;
    let inertiaFrame = 0;
    const clampRx = (value) => clamp(value, -32, 32);
    const clampRy = (value) => clamp(value, -58, 68);

    const apply = () => {
      badge.style.setProperty("--badge-rx", `${pos.rx.toFixed(2)}deg`);
      badge.style.setProperty("--badge-ry", `${pos.ry.toFixed(2)}deg`);
      field.style.setProperty("--glare-x", `${(50 + pos.ry * 1.15).toFixed(1)}%`);
      field.style.setProperty("--glare-y", `${(34 - pos.rx * 1.3).toFixed(1)}%`);
      field.style.setProperty("--shadow-x", `${(-pos.ry * 0.6).toFixed(1)}px`);
      field.style.setProperty("--rim-angle", `${(210 + pos.ry * 1.6).toFixed(1)}deg`);
    };
    const stopInertia = () => window.cancelAnimationFrame(inertiaFrame);
    const resetBadge = () => {
      stopInertia();
      pos.rx = BADGE_HOME.rx;
      pos.ry = BADGE_HOME.ry;
      pos.vx = 0;
      pos.vy = 0;
      apply();
    };
    const inertia = () => {
      const step = () => {
        pos.ry = clampRy(pos.ry + pos.vy);
        pos.rx = clampRx(pos.rx + pos.vx);
        pos.vy *= 0.945;
        pos.vx *= 0.92;
        apply();
        if (Math.abs(pos.vy) > 0.05 || Math.abs(pos.vx) > 0.05) inertiaFrame = window.requestAnimationFrame(step);
      };
      inertiaFrame = window.requestAnimationFrame(step);
    };

    badge.addEventListener("pointerdown", (event) => {
      if (event.pointerType === "mouse" && event.button !== 0) return;
      stopInertia();
      dragging = true;
      pointerId = event.pointerId;
      lastX = event.clientX;
      lastY = event.clientY;
      lastTime = performance.now();
      pos.vx = 0;
      pos.vy = 0;
      badge.classList.add("is-dragging");
      badge.focus({ preventScroll: true });
      try {
        badge.setPointerCapture(event.pointerId);
      } catch (error) {}
      event.preventDefault();
    });
    badge.addEventListener("pointermove", (event) => {
      if (!dragging || event.pointerId !== pointerId) return;
      const now = performance.now();
      const dx = event.clientX - lastX;
      const dy = event.clientY - lastY;
      const dt = Math.max(now - lastTime, 8);
      pos.ry = clampRy(pos.ry + dx * 0.42);
      pos.rx = clampRx(pos.rx - dy * 0.36);
      pos.vy = ((dx * 0.42) / dt) * 16.7;
      pos.vx = ((-dy * 0.36) / dt) * 16.7;
      lastX = event.clientX;
      lastY = event.clientY;
      lastTime = now;
      apply();
    });
    const release = (event) => {
      if (!dragging || (event.pointerId !== undefined && event.pointerId !== pointerId)) return;
      dragging = false;
      badge.classList.remove("is-dragging");
      try {
        badge.releasePointerCapture(pointerId);
      } catch (error) {}
      pointerId = null;
      if (!prefersReducedMotion()) inertia();
    };
    badge.addEventListener("pointerup", release);
    badge.addEventListener("pointercancel", release);
    badge.addEventListener("lostpointercapture", () => {
      if (!dragging) return;
      dragging = false;
      badge.classList.remove("is-dragging");
    });
    badge.addEventListener("dblclick", resetBadge);
    badge.addEventListener("keydown", (event) => {
      const step = event.shiftKey ? 10 : 5;
      if (event.key === "ArrowLeft") pos.ry = clampRy(pos.ry - step);
      else if (event.key === "ArrowRight") pos.ry = clampRy(pos.ry + step);
      else if (event.key === "ArrowUp") pos.rx = clampRx(pos.rx - step);
      else if (event.key === "ArrowDown") pos.rx = clampRx(pos.rx + step);
      else if (event.key === "Home" || event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        resetBadge();
        return;
      } else return;
      event.preventDefault();
      stopInertia();
      apply();
    });
    apply();
  }

  function initTilt() {
    if (prefersReducedMotion()) return;
    if (!window.matchMedia("(hover: hover) and (pointer: fine)").matches) return;
    let active = null;
    const reset = (node) => {
      if (!node) return;
      node.classList.remove("is-tilting");
      node.style.setProperty("--tilt-x", "0deg");
      node.style.setProperty("--tilt-y", "0deg");
      node.style.setProperty("--glare-o", "0");
    };
    document.addEventListener("pointermove", (event) => {
      const card = event.target?.closest?.("[data-tilt]") || null;
      if (card !== active) {
        reset(active);
        active = card;
        if (active) active.classList.add("is-tilting");
      }
      if (!active) return;
      const rect = active.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      const max = Number(active.dataset.tilt) || 3;
      const px = clamp((event.clientX - rect.left) / rect.width, 0, 1);
      const py = clamp((event.clientY - rect.top) / rect.height, 0, 1);
      active.style.setProperty("--tilt-x", `${((0.5 - py) * max).toFixed(2)}deg`);
      active.style.setProperty("--tilt-y", `${((px - 0.5) * max).toFixed(2)}deg`);
      active.style.setProperty("--glare-x", `${(px * 100).toFixed(1)}%`);
      active.style.setProperty("--glare-y", `${(py * 100).toFixed(1)}%`);
      active.style.setProperty("--glare-o", "1");
    }, { passive: true });
    document.addEventListener("pointerout", (event) => {
      if (active && !active.contains(event.relatedTarget)) {
        reset(active);
        active = null;
      }
    }, { passive: true });
    window.addEventListener("blur", () => {
      reset(active);
      active = null;
    });
  }

  function initFusion() {
    if (prefersReducedMotion()) return;
    const layer = document.createElement("div");
    layer.className = "fusion-layer";
    layer.setAttribute("aria-hidden", "true");
    document.body.appendChild(layer);
    const selector = ".btn, .cover-link, .cover-skip, .scenario-tab, .library-btn, .details-tab, .audit-tab, .library-card, .chain-step, .side-link, .note-follow, .text-btn, .brief-fact-link, .assistant-prompts button, .send-btn, .ranking-row, .recent-item";
    document.addEventListener("pointerdown", (event) => {
      if (event.pointerType === "mouse" && event.button !== 0) return;
      const target = event.target?.closest?.(selector);
      if (!target || target.disabled) return;
      if (target.closest("dialog[open], #chart")) return;
      spawnFusionBurst(layer, event.clientX, event.clientY);
    }, { passive: true });
  }

  function spawnFusionBurst(layer, x, y) {
    if (!layer || layer.childElementCount > 4) return;
    const burst = document.createElement("span");
    burst.className = "fusion-burst";
    burst.style.left = `${x}px`;
    burst.style.top = `${y}px`;
    const seeds = [
      { dx: -15, dy: -9, size: 9, delay: 0 },
      { dx: 14, dy: -12, size: 7, delay: 22 },
      { dx: 6, dy: 13, size: 8, delay: 38 },
    ];
    burst.innerHTML = seeds
      .map((seed) => `<i style="--dx:${seed.dx}px;--dy:${seed.dy}px;--size:${seed.size}px;--delay:${seed.delay}ms"></i>`)
      .join("");
    layer.appendChild(burst);
    window.setTimeout(() => burst.remove(), 760);
  }

  function bindEvents() {
    // Navigation
    on(el.menuBtn, "click", openNav);
    on(el.sidebarCloseBtn, "click", closeNav);
    on(el.sidebarScrim, "click", closeNav);
    on(el.enterWorkbenchBtn, "click", handleEnterWorkbench);
    on(el.coverAccountBtn, "click", handleAccountEntry);
    on(el.accountBtn, "click", handleAccountEntry);
    on(el.coverLibraryBtn, "click", () => enterWorkbench({ library: true }));
    on(el.homeCoverBtn, "click", openCover);
    document.querySelectorAll("[data-cover-link]").forEach((node) => {
      node.addEventListener("click", openCover);
    });
    on(document, "click", (event) => {
      const themeButton = event.target.closest?.("[data-theme-option]");
      if (themeButton) setTheme(themeButton.dataset.themeOption);
    });
    document.querySelectorAll("[data-section-link]").forEach((link) => {
      link.addEventListener("click", (event) => {
        event.preventDefault();
        const id = link.dataset.sectionLink;
        closeNav();
        if (!SECTION_IDS.includes(id)) return;
        scrollToSection(id);
        if (id === "brief") {
          window.history.replaceState(null, "", `${window.location.pathname}${window.location.search}`);
        } else {
          window.history.replaceState(null, "", `#${id}`);
        }
      });
    });
    on(el.mainContent, "scroll", scheduleScrollSpy, { passive: true });
    on(document, "keydown", (event) => {
      if (event.key !== "Escape") return;
      if (document.querySelector("dialog.dialog[open]")) return;
      if (document.body.classList.contains("assistant-open")) closeAssistant();
      else if (document.body.classList.contains("nav-open")) closeNav();
    });

    // Scenarios and analysis
    on(el.scenarioTabs, "click", (event) => {
      const button = event.target.closest("[data-scenario]");
      if (!button || state.loading) return;
      selectScenario(button.dataset.scenario);
    });
    on(el.openLibraryBtn, "click", openLibraryDialog);
    on(el.libraryFilters, "click", (event) => {
      const button = event.target.closest("[data-library-filter]");
      if (!button) return;
      const filter = button.dataset.libraryFilter || "all";
      if (filter === state.libraryFilter) return;
      state.libraryFilter = filter;
      renderLibrary();
      const nextButton = [...(el.libraryFilters?.querySelectorAll("[data-library-filter]") || [])]
        .find((item) => item.dataset.libraryFilter === filter);
      nextButton?.focus({ preventScroll: true });
      const dialogBody = el.libraryFilters?.closest(".dialog-body");
      if (dialogBody) dialogBody.scrollTop = 0;
    });
    on(el.libraryGrid, "click", (event) => {
      const card = event.target.closest("[data-library-id]");
      if (!card || state.loading) return;
      const scenarioId = card.dataset.libraryId;
      if (el.libraryDialog?.open) el.libraryDialog.close();
      const pending = selectScenario(scenarioId, { scrollTop: true });
      if (pending && typeof pending.finally === "function") {
        pending
          .finally(() => window.setTimeout(() => el.mainContent?.focus({ preventScroll: true }), 120))
          .catch(() => {});
      }
    });
    on(el.briefEvidenceBtn, "click", () => scrollToSection("evidence"));
    on(el.briefActionBtn, "click", () => scrollToSection("experimentPanel"));
    on(el.briefReportBtn, "click", openReportDialog);
    on(el.noteFollowUpBtn, "click", openFollowUpInAssistant);
    on(el.openReportBtn, "click", openReportDialog);
    on(el.openImportBtn, "click", openDataDialog);
    on(el.refillDemoBtn, "click", fillImportFromCurrent);
    on(el.retryConnectionBtn, "click", loadBootstrap);

    // Evidence chain
    on(el.evidenceChain, "click", (event) => {
      const button = event.target.closest("[data-step]");
      if (button) openEvidenceStep(button.dataset.step);
    });

    // Chart controls
    on(el.restoreRecommendedBtn, "click", () => {
      const key = state.result?.recommended_model?.key;
      if (key) selectModel(key, { scroll: false });
    });
    on(el.backToRankingBtn, "click", () => {
      setDetailsTab("models", { instant: true });
      scrollToSection("details");
    });
    on(el.copyFormulaBtn, "click", () => {
      const formula = el.formulaText?.textContent?.trim();
      if (!formula || formula === "—") {
        showToast("当前没有可复制的公式", "error");
        return;
      }
      copyText(formula, "公式已复制");
    });
    on(el.chart, "pointermove", handleChartPointer);
    on(el.chart, "pointerdown", handleChartPointer);
    on(el.chart, "pointerleave", hideChartTooltip);
    on(el.chartFrame, "scroll", hideChartTooltip, { passive: true });

    // Ranking
    on(el.rankingBody, "click", (event) => {
      const row = event.target.closest("[data-model-key]");
      if (row) selectModel(row.dataset.modelKey);
    });
    on(el.rankingBody, "keydown", (event) => {
      if (event.key !== "Enter" && event.key !== " ") return;
      const row = event.target.closest("[data-model-key]");
      if (!row) return;
      event.preventDefault();
      selectModel(row.dataset.modelKey);
    });
    on(el.toggleAllModelsBtn, "click", () => {
      state.showAllModels = !state.showAllModels;
      renderRanking();
    });

    // Experiment
    on(el.exportExperimentBtn, "click", exportExperimentCsv);
    on(el.exportExperimentDialogBtn, "click", exportExperimentCsv);
    on(el.openExperimentDetailBtn, "click", openExperimentDialog);

    // Open-set help
    on(el.openSetHelpBtn, "click", () => openEvidenceStep("open-set"));

    // Audit
    document.querySelectorAll(".audit-tab").forEach((tab) => {
      tab.addEventListener("click", () => setAuditTab(tab.dataset.auditTab));
    });
    on(el.detailsTabs, "click", (event) => {
      const tab = event.target.closest("[data-details-tab]");
      if (tab) setDetailsTab(tab.dataset.detailsTab);
    });
    on(el.copyAuditBtn, "click", copyAuditSummary);

    // Demo guide
    on(el.guideBtn, "click", openGuide);

    // Dialogs: backdrop click, close buttons, body scroll lock
    document.querySelectorAll("dialog.dialog").forEach((dialog) => {
      dialog.addEventListener("click", (event) => {
        if (event.target !== dialog) return;
        if (dialog === el.authDialog && state.authBusy) return;
        dialog.close();
      });
      dialog.addEventListener("close", () => {
        if (!document.querySelector("dialog.dialog[open]")) {
          document.body.classList.remove("dialog-open");
        }
      });
    });
    on(document, "click", (event) => {
      const closeButton = event.target.closest("[data-close-dialog]");
      if (!closeButton) return;
      const dialog = closeButton.closest("dialog");
      if (dialog) dialog.close();
    });

    // Data import dialog
    on(el.pickFileBtn, "click", () => el.fileInput?.click());
    on(el.fileInput, "change", (event) => {
      const file = event.target.files?.[0];
      if (file) readImportFile(file);
      event.target.value = "";
    });
    on(el.runImportBtn, "click", submitImport);
    on(el.dataDrop, "dragover", (event) => {
      event.preventDefault();
      el.dataDrop.classList.add("is-dragover");
    });
    on(el.dataDrop, "dragleave", () => el.dataDrop.classList.remove("is-dragover"));
    on(el.dataDrop, "drop", (event) => {
      event.preventDefault();
      el.dataDrop.classList.remove("is-dragover");
      const file = event.dataTransfer?.files?.[0];
      if (file) readImportFile(file);
    });

    // Report download
    on(el.downloadDocxBtn, "click", () => downloadReport("docx"));
    on(el.downloadMarkdownBtn, "click", () => downloadReport("markdown"));

    // Assistant
    on(el.openAssistantBtn, "click", openAssistant);
    on(el.assistantCloseBtn, "click", closeAssistant);
    on(el.assistantScrim, "click", closeAssistant);
    on(el.assistantForm, "submit", (event) => {
      event.preventDefault();
      sendAssistant(el.assistantInput.value);
    });
    on(el.assistantInput, "keydown", (event) => {
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        sendAssistant(el.assistantInput.value);
      }
    });
    on(el.assistantInput, "input", () => autosizeTextarea(el.assistantInput, 130));
    on(el.assistantPrompts, "click", (event) => {
      const button = event.target.closest("[data-prompt]");
      if (!button || state.assistantLoading) return;
      el.assistantInput.value = button.dataset.prompt;
      autosizeTextarea(el.assistantInput, 130);
      sendAssistant(button.dataset.prompt);
    });

    // Recent
    on(el.recentList, "scroll", updateRecentWindow, { passive: true });
    on(el.recentList, "click", (event) => {
      const button = event.target.closest("[data-recent-id]");
      if (!button || state.loading) return;
      const record = state.recent.find((item) => item.id === button.dataset.recentId);
      if (!record) return;
      closeNav();
      if (record.scenarioId) {
        selectScenario(record.scenarioId, { scrollTop: true });
      } else if (record.dataset) {
        runAnalysis(record.dataset, {
          title: record.title || "自定义数据 · 临时分析",
          sourceText: record.sourceText || "",
          sourceName: record.sourceName || "",
          recentId: record.id,
        }).then(() => scrollToTop())
          .catch((error) => showToast(error.message || "分析失败，请稍后重试", "error"));
      } else {
        showToast("该记录只保存了场景摘要，请重新选择场景运行", "error");
      }
    });
    on(el.clearRecentBtn, "click", clearRecent);
    on(window, "resize", () => {
      if (resizeFrame) window.cancelAnimationFrame(resizeFrame);
      resizeFrame = window.requestAnimationFrame(() => {
        resizeFrame = null;
        syncTopbarHeight();
        positionScenarioIndicator();
        positionDetailsIndicator();
        updateThemeIndicators(false);
        updateRecentWindow();
        updateSectionSpy();
      });
    });
  }

  // ---------------------------------------------------------------------------
  // Bootstrap and engine state
  // ---------------------------------------------------------------------------

  async function loadBootstrap() {
    setEngineConnecting();
    hideConnectionBanner();
    try {
      const response = await fetch("/api/bootstrap", { headers: { Accept: "application/json" } });
      let data = null;
      try {
        data = await response.json();
      } catch (error) {
        data = null;
      }
      if (!response.ok || !data) {
        throw new Error("分析引擎返回了异常响应");
      }
      state.bootstrap = data;
      state.llmEnabled = Boolean(data.llm_provider?.enabled);
      setupScenarios(data);
      setEngineConnected(data);
      if (data.configuration_warning) console.warn(data.configuration_warning);
      const initial = state.scenarios.find((scenario) => scenario.featured) || state.scenarios[0];
      if (!initial) {
        renderScenarioTabs();
        throw new Error("没有可用的演示场景");
      }
      await selectScenario(initial.id, { initial: true });
      updateSectionSpy();
    } catch (error) {
      console.error("Bootstrap failed:", error);
      setEngineOffline();
      showDisconnectedState(error);
    }
  }

  function setupScenarios(data) {
    let scenarios = Array.isArray(data.demo_scenarios) ? data.demo_scenarios.filter((item) => item && item.id) : [];
    if (!scenarios.length) {
      scenarios = [
        {
          id: "legacy-demo",
          index: 1,
          short_label: "演示数据",
          title: "催化转化 · 证据补全",
          focus: "决策演示",
          featured: true,
          dataset: { data: data.dataset || [], config: deepClone(DEFAULT_CONFIG) },
        },
      ];
    }
    state.scenarios = scenarios.map((scenario, index) => ({
      ...scenario,
      index: Number.isFinite(Number(scenario.index)) ? Number(scenario.index) : index + 1,
      short_label: scenario.short_label || scenario.title || `场景 ${index + 1}`,
      title: scenario.title || scenario.short_label || `演示场景 ${index + 1}`,
      focus: scenario.focus || "演示分析",
    }));
    if (el.coverLibraryBtn) el.coverLibraryBtn.textContent = `浏览 ${state.scenarios.length} 组实验数据`;
    const categoryOrder = Array.isArray(data.case_library?.categories)
      ? data.case_library.categories.map((item) => item?.name).filter(Boolean)
      : [];
    const derivedCategories = [...new Set(state.scenarios.map((scenario) => scenario.category || "实验数据"))];
    state.libraryCategories = [
      ...categoryOrder.filter((name) => derivedCategories.includes(name)),
      ...derivedCategories.filter((name) => !categoryOrder.includes(name)),
    ];
    renderScenarioTabs();
  }

  function setEngineConnecting() {
    const detail = "读取本地分析环境…";
    if (el.engineStatusTitle) el.engineStatusTitle.textContent = "正在连接引擎";
    if (el.engineStatusDetail) el.engineStatusDetail.textContent = detail;
    if (el.engineChip) el.engineChip.title = detail;
    if (el.coverEngineStatus) el.coverEngineStatus.textContent = "正在连接分析引擎…";
    el.enginePulseDot?.classList.remove("is-warning", "is-offline");
    el.coverPulseDot?.classList.remove("is-warning", "is-offline");
  }

  function setEngineConnected(data) {
    const deployment = String(data.deployment_mode || "development").toLowerCase();
    const isProduction = deployment === "production" || deployment === "prod";
    const dbMode = String(data.database_mode || "");
    const detail = databaseModeText(dbMode, deployment);
    if (el.engineStatusTitle) el.engineStatusTitle.textContent = isProduction ? "服务引擎已就绪" : "本地引擎已就绪";
    if (el.engineStatusDetail) el.engineStatusDetail.textContent = detail;
    if (el.engineChip) el.engineChip.title = detail;
    if (el.coverEngineStatus) {
      const count = state.scenarios.length;
      el.coverEngineStatus.textContent = `分析引擎已就绪 · ${count} 组合成案例`;
    }
    el.enginePulseDot?.classList.remove("is-warning", "is-offline");
    el.coverPulseDot?.classList.remove("is-warning", "is-offline");
  }

  function setEngineOffline() {
    const detail = "启动 python main.py 后重新连接";
    if (el.engineStatusTitle) el.engineStatusTitle.textContent = "等待本地引擎";
    if (el.engineStatusDetail) el.engineStatusDetail.textContent = detail;
    if (el.engineChip) el.engineChip.title = detail;
    if (el.coverEngineStatus) el.coverEngineStatus.textContent = "分析引擎未连接 · 启动 python main.py 后可重新连接";
    el.enginePulseDot?.classList.add("is-offline");
    el.coverPulseDot?.classList.add("is-offline");
  }

  function databaseModeText(mode, deployment = "development") {
    const production = deployment === "production" || deployment === "prod";
    if (mode === "embedded") return production ? "内嵌 PostgreSQL（生产配置异常）" : "内嵌 PostgreSQL · 本地演示";
    if (mode === "external") return "外部 PostgreSQL · 审计持久化";
    if (mode === "sqlite") return "本地 SQLite · 账户与记录持久化";
    if (mode === "ephemeral") return "临时会话 · 重启后记录不保留";
    if (mode === "fake") return "测试模式";
    return "本地规则代理 · 分析就绪";
  }

  function showDisconnectedState(error) {
    if (el.connectionBanner) {
      el.connectionBanner.hidden = false;
      if (el.connectionBannerText) {
        const detail = error?.message ? `（${error.message}）` : "";
        el.connectionBannerText.textContent = `请确认本地服务已启动（python main.py），然后重新连接。当前页面不会显示伪造的分析结果。${detail}`;
      }
    }
    if (el.decisionBadge) {
      el.decisionBadge.className = "status-badge tone-neutral";
      el.decisionBadgeText.textContent = "等待引擎连接";
    }
    if (el.briefTitle) el.briefTitle.textContent = "暂时无法读取证据链";
    if (el.briefLead) el.briefLead.textContent = "启动本地分析服务后点击“重新连接”。连接成功后，页面会自动载入演示场景并运行五步证据链。";
    if (el.noteTitle) el.noteTitle.textContent = "等待证据链";
    if (el.noteBody) el.noteBody.textContent = "分析引擎就绪后，这里会先给出本地解读，再在可用时请 DeepSeek 润色表达。";
    if (el.noteSource) {
      el.noteSource.textContent = "未连接";
      el.noteSource.className = "note-source";
    }
    if (el.noteFollowUpBtn) el.noteFollowUpBtn.hidden = true;
    renderScenarioTabs();
  }

  function hideConnectionBanner() {
    if (el.connectionBanner) el.connectionBanner.hidden = true;
  }

  // ---------------------------------------------------------------------------
  // Accounts: session, sign-in sheet and profile
  // ---------------------------------------------------------------------------

  function loadAuthSession() {
    authReadyPromise = (async () => {
      const controller = new AbortController();
      const timer = window.setTimeout(() => controller.abort(), 8000);
      try {
        const response = await fetch("/api/auth/session", {
          headers: { Accept: "application/json" },
          cache: "no-store",
          signal: controller.signal,
        });
        let data = null;
        try {
          data = await response.json();
        } catch (error) {
          data = null;
        }
        if (!response.ok || !data) throw new Error("无法读取登录状态");
        applyAuthState(data);
      } catch (error) {
        console.warn("Auth session failed:", error);
        applyAuthState({
          authenticated: false,
          user: null,
          persistent: null,
          session_days: 30,
        }, { unavailable: true });
      } finally {
        window.clearTimeout(timer);
      }
    })();
    return authReadyPromise;
  }

  function ensureAuthReady() {
    return authReadyPromise || Promise.resolve();
  }

  function applyAuthState(data, { unavailable = false } = {}) {
    const previousUserId = state.auth.user?.id || null;
    const user = data?.user && typeof data.user === "object" && data.user.id ? data.user : null;
    const authenticated = Boolean(data?.authenticated && user);
    state.auth.authenticated = authenticated;
    state.auth.user = authenticated ? user : null;
    state.auth.persistent = typeof data?.persistent === "boolean" ? data.persistent : null;
    state.auth.sessionDays = Math.max(1, Number(data?.session_days) || 30);
    state.auth.unavailable = Boolean(unavailable);
    state.auth.ready = true;
    applyAuthUI();
    if ((state.auth.user?.id || null) !== previousUserId) {
      loadRecent();
      // Never write the signed-in user's current case into the guest bucket on
      // logout; only the authenticated account gets the currently open case.
      if (state.auth.authenticated) rememberCurrentScenario();
      renderRecent();
    }
  }

  function rememberCurrentScenario() {
    if (!state.result || !state.scenarioId || state.customMode || !state.currentTitle) return;
    const record = {
      id: state.scenarioId,
      scenarioId: state.scenarioId,
      title: state.currentTitle,
      meta: decisionInfo(state.result).badge,
      timestamp: state.lastAnalyzedAt?.getTime() || Date.now(),
    };
    state.recent = [record, ...state.recent.filter((item) => item.id !== record.id)].slice(0, 6);
    state.currentRecentId = state.currentRecentId || record.id;
    persistRecent();
  }

  function applyAuthUI() {
    const user = state.auth.authenticated ? state.auth.user : null;
    const name = user?.display_name || "访客模式";
    const initial = user ? avatarInitial(user.display_name) : "访";
    if (el.accountAvatar) el.accountAvatar.textContent = initial;
    if (el.accountName) el.accountName.textContent = name;
    if (el.accountAction) el.accountAction.textContent = user ? "账户" : "登录";
    if (el.accountBtn) {
      el.accountBtn.setAttribute("aria-label", user ? `打开${name}的账户` : "登录或注册账户");
      el.accountBtn.title = user ? `${name} · ${user.email || ""}` : "登录或注册账户";
    }
    if (el.coverAccountBtn) {
      el.coverAccountBtn.textContent = user ? name : "登录 / 注册";
      el.coverAccountBtn.classList.toggle("is-authenticated", Boolean(user));
      el.coverAccountBtn.setAttribute("aria-label", user ? `打开${name}的账户` : "登录或注册账户");
      el.coverAccountBtn.title = user ? "打开账户" : "登录或注册";
    }
    renderAccountDialog();
    renderAuthDbNote();
    updateRecentWindow();
  }

  function renderAuthDbNote() {
    if (!el.authDbNote) return;
    if (state.auth.unavailable) {
      el.authDbNote.hidden = false;
      el.authDbNote.classList.add("is-warning");
      el.authDbNote.textContent = "账户服务暂时不可用，请稍后重试；仍可先以访客身份浏览工作台。";
      return;
    }
    if (!state.auth.ready || state.auth.persistent === null) {
      el.authDbNote.hidden = true;
      el.authDbNote.textContent = "";
      el.authDbNote.classList.remove("is-warning");
      return;
    }
    el.authDbNote.hidden = false;
    if (state.auth.persistent) {
      el.authDbNote.classList.remove("is-warning");
      el.authDbNote.textContent = `账户与登录状态保存在用户数据库，${state.auth.sessionDays} 天内保持登录。`;
    } else {
      el.authDbNote.classList.add("is-warning");
      el.authDbNote.textContent = "临时模式：当前部署未连接用户数据库，账户不会持久保存，刷新或重启后可能失效。";
    }
  }

  function avatarInitial(name) {
    const first = Array.from(String(name || "").trim())[0];
    return first ? first.toUpperCase() : "访";
  }

  function formatAccountDate(value) {
    if (!value) return "—";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "—";
    return new Intl.DateTimeFormat("zh-CN", {
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    }).format(date);
  }

  function renderAccountDialog() {
    const user = state.auth.authenticated ? state.auth.user : null;
    if (el.accountDialogAvatar) el.accountDialogAvatar.textContent = user ? avatarInitial(user.display_name) : "—";
    if (el.accountDialogName) el.accountDialogName.textContent = user?.display_name || "—";
    if (el.accountDialogTitle) {
      el.accountDialogTitle.textContent = user?.role === "admin" ? "管理员账户" : "我的账户";
    }
    if (el.accountDialogEmail) {
      const identity = user
        ? user.username
          ? `@${user.username}${user.email ? ` · ${user.email}` : ""}`
          : user.email || "—"
        : "—";
      el.accountDialogEmail.textContent = identity;
    }
    if (el.accountCreatedAt) el.accountCreatedAt.textContent = user ? formatAccountDate(user.created_at) : "—";
    if (el.accountLastLoginAt) {
      el.accountLastLoginAt.textContent = user ? formatAccountDate(user.last_login_at) : "—";
    }
    if (el.accountStorageNote) {
      if (!user) {
        el.accountStorageNote.textContent = "登录后可将研究身份保存到用户数据库。";
        el.accountStorageNote.classList.remove("is-warning");
      } else if (state.auth.persistent) {
        el.accountStorageNote.textContent = `账户保存在用户数据库，登录状态在此设备保持 ${state.auth.sessionDays} 天。`;
        el.accountStorageNote.classList.remove("is-warning");
      } else {
        el.accountStorageNote.textContent = "临时模式：账户未写入用户数据库，刷新或重启后可能失效。";
        el.accountStorageNote.classList.add("is-warning");
      }
    }
  }

  function setAuthError(message = "", field = null) {
    document.querySelectorAll("#authDialog [aria-invalid='true']").forEach((input) => {
      input.removeAttribute("aria-invalid");
    });
    if (field) {
      field.setAttribute("aria-invalid", "true");
      field.focus({ preventScroll: true });
    }
    if (!el.authError) return;
    el.authError.textContent = message || "";
    el.authError.hidden = !message;
  }

  function setAuthBusy(busy, mode = null) {
    state.authBusy = busy;
    if (el.loginSubmit) {
      el.loginSubmit.disabled = busy;
      const label = el.loginSubmit.querySelector("span");
      if (label) label.textContent = busy && mode === "login" ? "正在登录…" : "登录并继续";
    }
    if (el.registerSubmit) {
      el.registerSubmit.disabled = busy;
      const label = el.registerSubmit.querySelector("span");
      if (label) label.textContent = busy && mode === "register" ? "正在创建…" : "创建账户";
    }
    if (el.authTabs) el.authTabs.setAttribute("aria-busy", busy ? "true" : "false");
  }

  function setAuthMode(mode, { focus = false } = {}) {
    if (mode !== "login" && mode !== "register") return;
    state.auth.mode = mode;
    const registering = mode === "register";
    if (el.authTitle) el.authTitle.textContent = registering ? "创建账户" : "欢迎回来";
    if (el.authLead) {
      el.authLead.textContent = registering
        ? "填写基本信息，保存你的研究身份。"
        : "使用邮箱或管理员账号登录，继续你的研究。";
    }
    if (el.authTabs) {
      el.authTabs.querySelectorAll("[data-auth-mode]").forEach((tab) => {
        const active = tab.dataset.authMode === mode;
        tab.classList.toggle("is-active", active);
        tab.setAttribute("aria-selected", active ? "true" : "false");
        tab.tabIndex = active ? 0 : -1;
      });
    }
    if (el.loginForm) el.loginForm.hidden = registering;
    if (el.registerForm) el.registerForm.hidden = !registering;
    setAuthError("");
    const loginValue = el.loginEmail?.value.trim() || "";
    if (registering && el.registerEmail && !el.registerEmail.value && loginValue.includes("@")) {
      el.registerEmail.value = loginValue;
    }
    if (!registering && el.loginEmail && !el.loginEmail.value && el.registerEmail?.value) {
      el.loginEmail.value = el.registerEmail.value;
    }
    if (focus) {
      (registering ? el.registerName : el.loginEmail)?.focus({ preventScroll: true });
    }
  }

  function openAuth({ mode = "login", intent = "account" } = {}) {
    if (!el.authDialog) return;
    state.auth.intent = intent;
    setAuthMode(mode);
    renderAuthDbNote();
    showDialog(el.authDialog);
    window.setTimeout(() => {
      (mode === "register" ? el.registerName : el.loginEmail)?.focus({ preventScroll: true });
    }, 60);
  }

  function resetAuthDialog() {
    setAuthError("");
    setAuthBusy(false);
    [
      el.loginEmail,
      el.loginPassword,
      el.registerName,
      el.registerEmail,
      el.registerPassword,
      el.registerConfirm,
    ].forEach((input) => {
      if (input) input.value = "";
    });
  }

  async function handleAccountEntry() {
    await ensureAuthReady();
    if (state.auth.authenticated) openAccountDialog();
    else openAuth({ mode: "login", intent: "account" });
  }

  async function authRequest(path, payload) {
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), 20000);
    try {
      return await postJson(path, payload, { signal: controller.signal });
    } finally {
      window.clearTimeout(timer);
    }
  }

  async function handleEnterWorkbench() {
    await ensureAuthReady();
    if (state.auth.authenticated) {
      enterWorkbench();
      return;
    }
    openAuth({ mode: "login", intent: "enter" });
  }

  function openAccountDialog() {
    if (!state.auth.authenticated || !state.auth.user) {
      openAuth({ mode: "login", intent: "account" });
      return;
    }
    renderAccountDialog();
    showDialog(el.accountDialog);
  }

  function handleAuthSuccess(data, { migrateGuestRecent = false } = {}) {
    const shouldEnter = state.auth.intent === "enter";
    const dialogWasOpen = Boolean(el.authDialog?.open);
    const wasOnCover = document.body.classList.contains("cover-active");
    const guestRecent = migrateGuestRecent
      ? state.recent
          .filter((item) => !item.custom && item.scenarioId && item.id && item.title)
          .map((item) => ({
            id: item.id,
            scenarioId: item.scenarioId,
            title: item.title,
            meta: item.meta,
            timestamp: item.timestamp,
          }))
      : [];
    applyAuthState(data);
    if (migrateGuestRecent && state.auth.authenticated && guestRecent.length) {
      const existingIds = new Set(state.recent.map((item) => item.id));
      const merged = [...guestRecent.filter((item) => !existingIds.has(item.id)), ...state.recent].slice(0, 6);
      if (merged.length !== state.recent.length) {
        state.recent = merged;
        state.currentRecentId = state.currentRecentId || merged[0].id;
        persistRecent();
        renderRecent();
      }
    }
    setAuthBusy(false);
    if (el.authDialog?.open) el.authDialog.close();
    if (state.auth.authenticated) {
      const name = state.auth.user?.display_name;
      const suffix = state.auth.persistent === false ? "（临时模式）" : "";
      showToast(name ? `已登录，欢迎 ${name}${suffix}` : "已登录", "ok");
    }
    if (shouldEnter && dialogWasOpen && wasOnCover) enterWorkbench();
  }

  function isValidEmail(value) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(value || "").trim());
  }

  function isValidLoginIdentifier(value) {
    const text = String(value || "").trim();
    if (!text) return false;
    if (text.includes("@")) return isValidEmail(text);
    return /^[A-Za-z0-9][A-Za-z0-9_.-]{2,31}$/.test(text);
  }

  async function submitLogin() {
    if (state.authBusy) return;
    const account = String(el.loginEmail?.value || "").trim();
    const password = String(el.loginPassword?.value || "");
    if (!account) {
      setAuthError("请输入邮箱或管理员账号。", el.loginEmail);
      return;
    }
    if (!isValidLoginIdentifier(account)) {
      setAuthError("请输入有效的邮箱或管理员账号。", el.loginEmail);
      return;
    }
    if (!password) {
      setAuthError("请输入密码。", el.loginPassword);
      return;
    }
    setAuthError("");
    setAuthBusy(true, "login");
    try {
      const data = await authRequest("/api/auth/login", { identifier: account, password });
      handleAuthSuccess(data);
    } catch (error) {
      setAuthBusy(false);
      if (el.authDialog?.open) setAuthError(error.message || "登录失败，请稍后重试。");
    }
  }

  async function submitRegister() {
    if (state.authBusy) return;
    const displayName = String(el.registerName?.value || "").trim().replace(/\s+/g, " ");
    const email = String(el.registerEmail?.value || "").trim();
    const password = String(el.registerPassword?.value || "");
    const confirm = String(el.registerConfirm?.value || "");
    if (!displayName) {
      setAuthError("请填写姓名或称呼。", el.registerName);
      return;
    }
    if (displayName.length > 40) {
      setAuthError("姓名或称呼需为 1–40 个字符。", el.registerName);
      return;
    }
    if (!isValidEmail(email)) {
      setAuthError("请输入有效的邮箱地址。", el.registerEmail);
      return;
    }
    if (password.length < 8) {
      setAuthError("密码至少需要 8 位。", el.registerPassword);
      return;
    }
    if (password.length > 128) {
      setAuthError("密码不能超过 128 位。", el.registerPassword);
      return;
    }
    if (!/[A-Za-z]/.test(password) || !/\d/.test(password)) {
      setAuthError("密码需同时包含字母和数字。", el.registerPassword);
      return;
    }
    if (password !== confirm) {
      setAuthError("两次输入的密码不一致。", el.registerConfirm);
      return;
    }
    setAuthError("");
    setAuthBusy(true, "register");
    try {
      const data = await authRequest("/api/auth/register", {
        display_name: displayName,
        email,
        password,
      });
      handleAuthSuccess(data, { migrateGuestRecent: true });
    } catch (error) {
      setAuthBusy(false);
      if (el.authDialog?.open) setAuthError(error.message || "注册失败，请稍后重试。");
    }
  }

  async function handleLogout() {
    if (state.authBusy) return;
    state.authBusy = true;
    if (el.accountLogoutBtn) {
      el.accountLogoutBtn.disabled = true;
      el.accountLogoutBtn.textContent = "正在退出…";
    }
    try {
      const data = await postJson("/api/auth/logout", {});
      applyAuthState(data);
      if (el.accountDialog?.open) el.accountDialog.close();
      showToast("已退出登录", "ok");
    } catch (error) {
      showToast(error.message || "退出失败，请稍后重试。", "error");
    } finally {
      state.authBusy = false;
      if (el.accountLogoutBtn) {
        el.accountLogoutBtn.disabled = false;
        el.accountLogoutBtn.textContent = "退出登录";
      }
    }
  }

  function continueAsGuest() {
    if (state.authBusy) return;
    if (el.authDialog?.open) el.authDialog.close();
    if (document.body.classList.contains("cover-active")) enterWorkbench();
  }

  function bindAuthEvents() {
    on(el.loginForm, "submit", (event) => {
      event.preventDefault();
      submitLogin();
    });
    on(el.registerForm, "submit", (event) => {
      event.preventDefault();
      submitRegister();
    });
    on(el.authTabs, "click", (event) => {
      const tab = event.target.closest("[data-auth-mode]");
      if (!tab || state.authBusy) return;
      setAuthMode(tab.dataset.authMode, { focus: true });
    });
    on(el.authTabs, "keydown", (event) => {
      if (!["ArrowLeft", "ArrowRight"].includes(event.key) || state.authBusy) return;
      event.preventDefault();
      const tabs = [...el.authTabs.querySelectorAll("[data-auth-mode]")];
      const index = tabs.indexOf(event.target.closest("[data-auth-mode]"));
      if (index < 0) return;
      const next = tabs[(index + (event.key === "ArrowRight" ? 1 : -1) + tabs.length) % tabs.length];
      setAuthMode(next.dataset.authMode);
      next.focus({ preventScroll: true });
    });
    on(el.authGuestBtn, "click", continueAsGuest);
    on(el.authCloseBtn, "click", () => {
      if (!state.authBusy) el.authDialog?.close();
    });
    on(el.authDialog, "cancel", (event) => {
      if (state.authBusy) event.preventDefault();
    });
    on(el.authDialog, "close", resetAuthDialog);
    on(el.accountLogoutBtn, "click", handleLogout);
    document.querySelectorAll("#authDialog input").forEach((input) => {
      input.addEventListener("input", () => {
        if (input.getAttribute("aria-invalid") === "true") input.removeAttribute("aria-invalid");
        if (el.authError && !el.authError.hidden) setAuthError("");
      });
    });
  }

  // ---------------------------------------------------------------------------
  // Scenarios and analysis
  // ---------------------------------------------------------------------------

  function datasetForScenario(scenario) {
    const raw = scenario?.dataset ?? {};
    let data;
    let config;
    if (Array.isArray(raw)) {
      data = raw;
      config = {};
    } else {
      data = raw.data || raw.rows || [];
      config = raw.config || {};
    }
    return {
      data: Array.isArray(data) ? deepClone(data) : [],
      config: mergeConfig(DEFAULT_CONFIG, config),
    };
  }

  async function selectScenario(id, options = {}) {
    if (state.loading) return;
    const scenario = state.scenarios.find((item) => item.id === id);
    if (!scenario) {
      showToast("未找到该演示场景", "error");
      return;
    }
    if (!options.initial && state.scenarioId === id && !state.customMode && state.result) {
      if (options.scrollTop) scrollToTop();
      closeNav();
      return;
    }
    closeNav();
    try {
      await runAnalysis(datasetForScenario(scenario), {
        scenario,
      });
      if (options.scrollTop) scrollToTop();
    } catch (error) {
      console.error("Scenario analysis failed:", error);
      if (options.initial) {
        setEngineOffline();
        showDisconnectedState(error);
      } else {
        showToast(error.message || "分析失败，请稍后重试", "error");
      }
    }
  }

  async function runAnalysis(dataset, options = {}) {
    if (state.loading) throw new Error("正在执行分析，请稍候");
    state.pendingScenarioId = options.scenario?.id || null;
    state.loading = true;
    document.body.classList.add("is-analyzing");
    document.body.setAttribute("aria-busy", "true");
    renderScenarioTabs();
    try {
      const result = await postJson("/api/analyze", { dataset });
      if (state.result && !prefersReducedMotion()) {
        await transitionContent(() => applyResult(result, dataset, options));
      } else {
        applyResult(result, dataset, options);
      }
      return result;
    } finally {
      state.loading = false;
      state.pendingScenarioId = null;
      document.body.classList.remove("is-analyzing");
      document.body.removeAttribute("aria-busy");
      renderScenarioTabs();
    }
  }

  function applyResult(result, dataset, options = {}) {
    state.result = result;
    state.currentDataset = dataset;
    state.selectedModelKey = result.recommended_model?.key || null;
    state.showAllModels = false;
    state.auditTab = "rows";
    state.lastAnalyzedAt = new Date();

    if (options.scenario) {
      state.scenarioId = options.scenario.id;
      state.customMode = false;
      state.currentTitle = options.scenario.title;
      state.currentSourceText = datasetToCsv(dataset.data);
      state.currentSourceName = "";
      state.currentRecentId = options.scenario.id;
    } else {
      state.scenarioId = null;
      state.customMode = true;
      state.currentTitle = options.title || "自定义数据 · 临时分析";
      state.currentSourceText = options.sourceText || "";
      state.currentSourceName = options.sourceName || "";
      state.currentRecentId = options.recentId || `custom-${Date.now()}`;
    }

    const interpretationCacheKey = interpretationKey(result);
    const prefetched = options.scenario ? state.prefetchedInterpretations.get(options.scenario.id) : null;
    const cached = prefetched || state.interpretationCache.get(interpretationCacheKey);
    state.interpretation = cached
      ? {
          ...deepClone(cached),
          source: cached.source === "deepseek" ? "deepseek" : cached.source || "local",
          cached: cached.source === "deepseek",
        }
      : localInterpretation(result);
    state.interpretationPending = Boolean(state.llmEnabled && !cached);
    if (state.interpretationPending) state.interpretation.source = "pending";
    const requestId = ++state.interpretationRequestId;

    resetAssistant();
    renderAll();
    addRecent({
      id: state.currentRecentId,
      scenarioId: options.scenario?.id || null,
      title: state.currentTitle,
      meta: decisionInfo(result).badge,
      timestamp: state.lastAnalyzedAt.getTime(),
      custom: state.customMode,
      dataset: state.customMode ? dataset : undefined,
      sourceText: state.customMode ? state.currentSourceText : undefined,
      sourceName: state.customMode ? state.currentSourceName : undefined,
    });
    updateSectionSpy();
    if (state.interpretationPending) {
      requestInterpretation(result, interpretationCacheKey, requestId);
    } else {
      schedulePrewarm();
    }
  }

  function renderScenarioTabs() {
    if (!el.scenarioTabs) return;
    if (!state.scenarios.length) {
      if (el.scenarioTabs.dataset.signature !== "pending") {
        el.scenarioTabs.dataset.signature = "pending";
        el.scenarioTabs.innerHTML = `<span class="scenario-placeholder">正在载入案例…</span>`;
      }
      return;
    }
    const visibleScenarios = topbarScenarios();
    if (el.libraryCount) el.libraryCount.textContent = String(state.scenarios.length);
    if (el.libraryFooterCount) el.libraryFooterCount.textContent = String(state.scenarios.length);
    const signature = visibleScenarios
      .map((scenario) => `${scenario.id}:${scenario.short_label}:${scenario.focus}`)
      .join("|");
    if (el.scenarioTabs.dataset.signature !== signature) {
      el.scenarioTabs.dataset.signature = signature;
      el.scenarioTabs.innerHTML = visibleScenarios.map((scenario) => {
        const index = String(scenario.index || 0).padStart(2, "0");
        return `
          <button class="scenario-tab" type="button" role="tab" aria-selected="false" data-scenario="${escapeHtml(scenario.id)}" title="${escapeHtml(scenario.description || scenario.title || "")}" aria-label="${escapeHtml(`${scenario.title}，${scenario.focus || ""}`)}">
            <span class="scenario-index">${escapeHtml(index)}</span>
            <span class="scenario-label">${escapeHtml(scenario.short_label)}</span>
          </button>`;
      }).join("") + '<span class="tab-indicator" id="scenarioIndicator" aria-hidden="true"></span>';
    }
    syncScenarioTabs();
    syncTopbarHeight();
  }

  function topbarScenarios() {
    const quick = state.scenarios.filter((scenario) => scenario.quick);
    const focusId = state.pendingScenarioId || state.scenarioId;
    const focusScenario = state.scenarios.find((scenario) => scenario.id === focusId);
    if (focusScenario && !focusScenario.quick) return [...quick, focusScenario];
    return quick;
  }

  function openLibraryDialog() {
    state.libraryFilter = "all";
    renderLibrary();
    showDialog(el.libraryDialog);
  }

  function renderLibrary() {
    if (!el.libraryGrid) return;
    const currentId = state.pendingScenarioId || state.scenarioId;
    const total = state.scenarios.length;
    if (el.libraryCount) el.libraryCount.textContent = String(total);
    if (el.libraryFooterCount) el.libraryFooterCount.textContent = String(total);
    if (!total) {
      if (el.libraryFilters) el.libraryFilters.innerHTML = "";
      if (el.libraryLead) el.libraryLead.textContent = "连接分析引擎后会自动载入实验数据。";
      el.libraryGrid.innerHTML = `<div class="empty-state"><div><strong>案例库尚未就绪</strong>连接分析引擎后会自动载入实验数据。</div></div>`;
      return;
    }
    const knownCategories = state.libraryCategories || [];
    const categories = [...new Set(state.scenarios.map((scenario) => scenario.category || "实验数据"))];
    const orderedCategories = [
      ...knownCategories.filter((name) => categories.includes(name)),
      ...categories.filter((name) => !knownCategories.includes(name)),
    ];
    if (state.libraryFilter !== "all" && !orderedCategories.includes(state.libraryFilter)) {
      state.libraryFilter = "all";
    }
    const libraryCount = state.scenarios.filter((scenario) => !scenario.quick).length;
    if (el.libraryLead) {
      el.libraryLead.textContent = `三组核心演示之外，另有 ${libraryCount} 组化学、材料、热电、能源、环境与高分子实验数据。按领域筛选，点击卡片进入同一套证据链。`;
    }
    if (el.libraryFilters) {
      const filterButton = (id, label, count) => {
        const active = state.libraryFilter === id;
        return `<button class="library-filter ${active ? "is-active" : ""}" type="button" data-library-filter="${escapeHtml(id)}" aria-pressed="${active ? "true" : "false"}">${escapeHtml(label)}<span class="library-filter-count">${count}</span></button>`;
      };
      el.libraryFilters.innerHTML = [
        filterButton("all", "全部", total),
        ...orderedCategories.map((category) => filterButton(
          category,
          category,
          state.scenarios.filter((scenario) => (scenario.category || "实验数据") === category).length,
        )),
      ].join("");
    }
    const visibleScenarios = state.libraryFilter === "all"
      ? state.scenarios
      : state.scenarios.filter((scenario) => (scenario.category || "实验数据") === state.libraryFilter);
    el.libraryGrid.innerHTML = visibleScenarios.map((scenario, index) => {
      const rows = scenarioRows(scenario);
      const temperatures = rows.map((row) => Number(Array.isArray(row) ? row[0] : row.temperature)).filter(Number.isFinite);
      const range = temperatures.length
        ? `${formatTemp(Math.min(...temperatures))}–${formatTemp(Math.max(...temperatures))}°C`
        : "温度范围待读取";
      const isCurrent = scenario.id === currentId;
      const badge = scenario.featured
        ? '<span class="library-badge is-default">默认</span>'
        : scenario.quick
          ? '<span class="library-badge">核心演示</span>'
          : "";
      return `
        <button class="library-card ${isCurrent ? "is-current" : ""}" type="button" data-library-id="${escapeHtml(scenario.id)}" data-tilt="4" style="--i:${Math.min(index, 8)}" aria-current="${isCurrent ? "true" : "false"}" aria-label="${escapeHtml(`载入${scenario.title}，${rows.length} 个样本`)}">
          <span class="library-card-head">
            <span class="library-category">${escapeHtml(scenario.category || "实验数据")}</span>
            ${badge}
          </span>
          <strong class="library-card-title">${escapeHtml(scenario.title)}</strong>
          <span class="library-card-desc">${escapeHtml(scenario.description || "")}</span>
          <span class="library-card-meta">
            <span>${rows.length} 个样本</span>
            <span>${escapeHtml(range)}</span>
            <span class="library-card-action">${isCurrent ? "当前案例" : "载入分析"}<span aria-hidden="true">→</span></span>
          </span>
        </button>`;
    }).join("");
  }

  function scenarioRows(scenario) {
    const raw = scenario?.dataset ?? {};
    if (Array.isArray(raw)) return raw;
    if (Array.isArray(raw.data)) return raw.data;
    if (Array.isArray(raw.rows)) return raw.rows;
    return [];
  }

  function syncScenarioTabs() {
    if (!el.scenarioTabs) return;
    const activeId = state.pendingScenarioId || (!state.customMode ? state.scenarioId : null);
    el.scenarioTabs.setAttribute("aria-busy", state.loading ? "true" : "false");
    el.scenarioTabs.querySelectorAll("[data-scenario]").forEach((button) => {
      const active = button.dataset.scenario === activeId;
      button.classList.toggle("is-active", active);
      button.setAttribute("aria-selected", active ? "true" : "false");
      button.classList.toggle("is-loading", active && state.loading);
    });
    positionScenarioIndicator();
  }

  function renderAll() {
    if (!state.result) return;
    el.projectName.textContent = state.currentTitle;
    document.title = `${state.currentTitle} · 知构引擎`;
    renderBrief();
    renderNote();
    renderEvidenceChain();
    renderChart();
    renderRanking();
    renderAnomalies();
    renderExperiment();
    renderOpenSet();
    renderAudit();
    if (el.modelsTabCount) el.modelsTabCount.textContent = String((state.result.models || []).length);
    if (el.riskTabCount) el.riskTabCount.textContent = String((state.result.anomalies || []).length);
    applyDetailsTabState({ instant: true });
    renderScenarioTabs();
    renderRecent();
    renderAssistantContext();
  }

  // ---------------------------------------------------------------------------
  // Decision model helpers
  // ---------------------------------------------------------------------------

  function decisionInfo(result) {
    const summary = result.summary || {};
    const openSet = result.open_set_decision || {};
    const anomalies = result.anomalies || [];
    const abstain = Boolean(summary.abstained || openSet.abstain);
    const passCount = Number(summary.models_passing_all_gates || 0);
    const high = anomalies.find((item) => item.severity === "high" || item.severity === "critical");
    if (!abstain && passCount === 0) {
      return {
        abstain: false,
        tone: "amber",
        badge: "证据不足",
        headline: "证据仍不足，暂不形成结论",
      };
    }
    if (abstain) {
      if (high) {
        return {
          abstain: true,
          tone: "amber",
          badge: "先复核 · 再补证",
          headline: "先复核异常批次，再决定机理归属",
        };
      }
      return {
        abstain: true,
        tone: "amber",
        badge: "建议补证",
        headline: "先补一次判别实验，再冻结机理结论",
      };
    }
    return {
      abstain: false,
      tone: "green",
      badge: "证据闭环",
      headline: "证据已支持暂定结论，下一步验证边界",
    };
  }

  function buildBriefLead(result, info) {
    const summary = result.summary || {};
    const best = result.recommended_model || {};
    const openSet = result.open_set_decision || {};
    const recommendedExperiment = result.experiment_design?.recommended || {};
    const anomalies = result.anomalies || [];
    const count = summary.sample_count ?? (result.rows || []).length;
    const pass = Number(summary.models_passing_all_gates || 0);
    const hOther = fmtPct(openSet.h_other_probability);
    const temperature = formatTemp(recommendedExperiment.temperature);
    const triggers = (openSet.triggers || []).map(triggerLabel);
    const high = anomalies.find((item) => item.severity === "high" || item.severity === "critical");

    if (info.abstain) {
      if (high) {
        return `在 ${count} 条记录中，系统保留了 ${anomalies.length} 个${severityLabel(high.severity)}严重度异常点；库外解释力仍有 ${hOther}。建议先复核原始记录与批次，再在 ${temperature}°C 做一次判别实验。`;
      }
      const passText = pass > 0 ? `只有 ${pass} 个候选机制通过全部门控` : "暂无候选机制通过全部门控";
      const triggerText = triggers.length ? `主要风险来自${triggers.join("、")}` : "后验熵偏高";
      return `在 ${count} 条记录中，${passText}，库外解释力仍有 ${hOther}。${triggerText}，因此系统建议先补证，而不是冻结唯一结论；下一步可在 ${temperature}°C 做判别实验。`;
    }
    return `在 ${count} 条记录中，${best.name || "当前机制"} 通过全部门控，库外解释力降至 ${hOther}。系统给出暂定结论；下一步可在 ${temperature}°C 检验机制边界，而不是继续增加候选模型。`;
  }

  function triggerLabel(key) {
    return TRIGGER_LABELS[key] || String(key || "").replace(/_/g, " ");
  }

  function severityLabel(value) {
    return SEVERITY_LABELS[String(value || "").toLowerCase()] || "未知";
  }

  function regionLabel(value) {
    return REGION_LABELS[String(value || "")] || "约束内";
  }

  function gateStatus(gates, key, fallback = "caution") {
    return gates?.[key]?.status || fallback;
  }

  function statusTone(status) {
    if (status === "pass") return "pass";
    if (status === "fail") return "fail";
    return "warn";
  }

  function statusLabel(status) {
    if (status === "pass") return "通过";
    if (status === "fail") return "未通过";
    if (status === "caution") return "关注";
    return "待定";
  }

  function familyLabel(model, item) {
    const key = String(model.key || item.key || "");
    if (key.startsWith("symbolic") || model.kind === "symbolic") return "显式符号公式";
    if (key === "power") return "经验幂律";
    if (key === "arrhenius") return "温度依赖机理";
    return "机理候选模型";
  }

  // ---------------------------------------------------------------------------
  // Brief
  // ---------------------------------------------------------------------------

  function renderBrief() {
    const result = state.result;
    const summary = result.summary || {};
    const info = decisionInfo(result);
    const best = result.recommended_model || {};
    const openSet = result.open_set_decision || {};
    const experiment = result.experiment_design?.recommended || {};

    el.decisionBadge.className = `status-badge tone-${info.tone}`;
    el.decisionBadgeText.textContent = info.badge;
    el.briefTitle.innerHTML = headlineMarkup(info.headline);
    el.briefLead.textContent = buildBriefLead(result, info);

    const confidence = clamp(Number(summary.confidence) || 0, 0, 1);
    if (el.briefConfidenceInline) el.briefConfidenceInline.textContent = `${Math.round(confidence * 100)}%`;
    if (el.briefRiskInline) {
      el.briefRiskInline.textContent = fmtPct(openSet.h_other_probability);
      el.briefRiskInline.closest(".brief-fact")?.classList.toggle("is-risk", info.abstain);
    }
    if (el.briefActionBtn) {
      const hasExperiment = experiment.temperature !== undefined && experiment.temperature !== null;
      el.briefActionBtn.textContent = hasExperiment
        ? `${formatTemp(experiment.temperature)}°C · 增益 ${fmtNum(experiment.expected_information_gain, 3)}`
        : "查看实验建议";
    }
  }

  function highestSeverity(anomalies) {
    const order = { low: 1, medium: 2, high: 3, critical: 4 };
    return anomalies.reduce((highest, item) => {
      const current = String(item.severity || "").toLowerCase();
      return (order[current] || 0) > (order[highest] || 0) ? current : highest;
    }, "low");
  }

  function headlineMarkup(text) {
    const parts = String(text || "").match(/[^，、：；]+[，、：；]?/g) || [String(text || "")];
    return parts.map((part) => escapeHtml(part)).join("<wbr>");
  }

  function interpretationKey(result) {
    const audit = result.audit || {};
    const best = result.recommended_model || {};
    const openSet = result.open_set_decision || {};
    const experiment = result.experiment_design?.recommended || {};
    return [
      audit.data_sha256 || "no-hash",
      best.key || "no-model",
      fmtNum(openSet.h_other_probability, 4),
      fmtNum(experiment.temperature, 1),
      String((result.anomalies || []).length),
    ].join("|");
  }

  function contextForScenario(scenario) {
    if (!scenario) {
      return {
        title: state.currentTitle || "自定义实验数据",
        category: "自定义实验数据",
        description: "用户导入的实验数据，以温度与响应值进行分析。",
      };
    }
    return {
      title: scenario.title || scenario.short_label || "实验案例",
      short_label: scenario.short_label || "",
      category: scenario.category || "实验数据",
      description: scenario.description || "",
    };
  }

  function currentInterpretationContext() {
    const scenario = state.scenarios.find((item) => item.id === state.scenarioId);
    return contextForScenario(scenario);
  }

  function localInterpretation(result) {
    const summary = result.summary || {};
    const best = result.recommended_model || {};
    const openSet = result.open_set_decision || {};
    const experiment = result.experiment_design?.recommended || {};
    const anomalies = result.anomalies || [];
    const abstained = Boolean(summary.abstained || openSet.abstain);
    const hOther = fmtPct(openSet.h_other_probability);
    const temperature = formatTemp(experiment.temperature);
    const region = regionLabel(experiment.region);
    const name = best.name || "当前推荐机制";
    const highest = highestSeverity(anomalies);
    const severe = highest === "high" || highest === "critical";

    if (abstained && severe) {
      return {
        note_title: "先核实异常，再谈机制",
        note: `这批数据里最该先看的不是 R²，而是被系统保留的 ${anomalies.length} 个异常点。库外解释力 H_other 仍有 ${hOther}；在复核批次与原始记录之前，把“${name}”当作唯一结论并不稳妥。`,
        experiment_reason: `先复核异常，再用 ${temperature}°C 的判别实验区分机制分歧；该点仍在当前安全与预算约束内。`,
        follow_up: "如果复核后异常点仍需保留，下一步该怎么判断？",
      };
    }
    if (abstained) {
      const anomalySentence = anomalies.length ? `此外还有 ${anomalies.length} 个异常点待复核。` : "";
      return {
        note_title: "拟合很好，证据还没闭合",
        note: `${name} 的 R² 已达到 ${fmtNum(best.r2, 4)}，但库外解释力 H_other 仍有 ${hOther}。${anomalySentence}与其把“拟合最好”当作结论，不如先补一次判别实验。`,
        experiment_reason: `${temperature}°C 是当前约束下信息价值最高的候选点，用来降低候选机制之间的分歧。`,
        follow_up: "如果补证实验仍没有缩小分歧，下一步应该收集什么数据？",
      };
    }
    if (anomalies.length) {
      return {
        note_title: "可以暂定，但别忽略异常",
        note: `${name} 已通过全部门控，H_other 降至 ${hOther}；但本轮仍有 ${anomalies.length} 个异常点待复核。现在可以形成暂定结论，下一步实验应同时检查机制边界与异常来源。`,
        experiment_reason: `${temperature}°C 位于${region}，可用来验证推荐机制的预测稳定性，同时观察异常是否会复现。`,
        follow_up: "如果异常在同一边界点复现，这个暂定结论还成立吗？",
      };
    }
    return {
      note_title: "证据足够，先给暂定结论",
      note: `${name} 通过全部门控，H_other 降至 ${hOther}，本轮也没有待复核异常。可以形成暂定结论；下一步更像是在验证机制边界，而不是继续堆候选模型。`,
      experiment_reason: `${temperature}°C 位于${region}，可在当前安全与预算约束内检验推荐机制的预测稳定性。`,
      follow_up: "什么结果出现时，这个暂定结论需要被推翻？",
    };
  }

  function renderNote() {
    if (!el.noteTitle || !el.noteBody) return;
    const interpretation = state.interpretation;
    if (!interpretation) {
      el.noteTitle.textContent = "等待本次分析";
      el.noteBody.textContent = "分析完成后，这里会先给出本地解读，再在可用时请 DeepSeek 润色表达。";
      if (el.noteSource) {
        el.noteSource.textContent = "准备中";
        el.noteSource.className = "note-source";
      }
      if (el.noteFollowUpBtn) el.noteFollowUpBtn.hidden = true;
      return;
    }
    el.noteTitle.textContent = interpretation.note_title || "本次判断";
    el.noteBody.textContent = interpretation.note || "";
    const source = interpretation.source || "local";
    if (el.noteSource) {
      const pending = source === "pending";
      const deepseek = source === "deepseek";
      el.noteSource.textContent = pending ? "正在润色…" : deepseek ? "DeepSeek 辅助" : "本地规则";
      el.noteSource.className = `note-source ${pending ? "is-pending" : deepseek ? "is-deepseek" : ""}`.trim();
      el.noteSource.title = deepseek
        ? "由 DeepSeek 基于当前分析摘要辅助表达；数据与结论均来自本地分析引擎。"
        : pending
          ? "正在请 DeepSeek 在相同证据上润色表达。"
          : "当前由本地规则生成；配置 DeepSeek 后可优化表达。";
    }
    if (el.noteFollowUpBtn) {
      const followUp = interpretation.follow_up || "";
      el.noteFollowUpBtn.hidden = !followUp;
      el.noteFollowUpBtn.dataset.prompt = followUp;
    }
  }

  async function refreshNoteContent() {
    if (!el.researchNote || prefersReducedMotion()) {
      renderNote();
      updateExperimentReason();
      return;
    }
    el.researchNote.classList.add("is-refreshing");
    await wait(140);
    renderNote();
    updateExperimentReason();
    await wait(40);
    el.researchNote.classList.remove("is-refreshing");
  }

  function updateExperimentReason() {
    const reason = state.interpretation?.experiment_reason;
    if (reason && el.nextExperimentCopy) el.nextExperimentCopy.textContent = reason;
  }

  async function requestInterpretation(result, key, requestId) {
    const scenarioId = state.scenarioId;
    const prefetchPromise = scenarioId ? state.prewarmPromises.get(scenarioId) : null;
    if (prefetchPromise) {
      const prefetched = await prefetchPromise;
      if (requestId !== state.interpretationRequestId) return;
      if (prefetched && prefetched.note_title) {
        const next = {
          ...localInterpretation(result),
          ...prefetched,
          source: prefetched.source || "deepseek",
        };
        state.interpretation = next;
        state.interpretationPending = false;
        if (next.source === "deepseek") state.interpretationCache.set(key, deepClone(next));
        await refreshNoteContent();
        return;
      }
    }
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), 22000);
    try {
      const data = await postJson(
        "/api/interpret",
        { result, context: currentInterpretationContext() },
        { signal: controller.signal },
      );
      if (requestId !== state.interpretationRequestId) return;
      if (!data || !data.note_title || !data.note) throw new Error("解读接口返回内容不完整");
      const next = {
        ...localInterpretation(result),
        ...data,
        source: data.source || "deepseek",
      };
      state.interpretation = next;
      state.interpretationPending = false;
      if (next.source === "deepseek") {
        state.interpretationCache.set(key, deepClone(next));
      }
      await refreshNoteContent();
    } catch (error) {
      if (requestId !== state.interpretationRequestId) return;
      console.warn("Research interpretation unavailable:", error?.message || error);
      state.interpretationPending = false;
      state.interpretation = { ...localInterpretation(result), source: "local" };
      await refreshNoteContent();
    } finally {
      window.clearTimeout(timer);
      schedulePrewarm();
    }
  }

  function schedulePrewarm() {
    if (!state.llmEnabled || state.prewarmStarted || !state.scenarios.length) return;
    state.prewarmStarted = true;
    window.setTimeout(async () => {
      for (const scenario of state.scenarios.filter((item) => item.quick)) {
        if (!state.llmEnabled) return;
        if (scenario.id === state.scenarioId) continue;
        if (state.prefetchedInterpretations.has(scenario.id) || state.prewarmPromises.has(scenario.id)) continue;
        const promise = postJson("/api/interpret", {
          dataset: datasetForScenario(scenario),
          context: contextForScenario(scenario),
        })
          .then((data) => {
            if (data && data.note_title && data.note) {
              const payload = { ...data, source: data.source || "local_fallback" };
              state.prefetchedInterpretations.set(scenario.id, payload);
              return payload;
            }
            return null;
          })
          .catch((error) => {
            console.warn("Prewarm interpretation skipped:", error?.message || error);
            return null;
          })
          .finally(() => {
            state.prewarmPromises.delete(scenario.id);
          });
        state.prewarmPromises.set(scenario.id, promise);
        await promise;
      }
    }, 900);
  }

  function openFollowUpInAssistant() {
    const prompt = state.interpretation?.follow_up;
    if (!prompt) return;
    openAssistant();
    window.setTimeout(() => {
      if (!el.assistantInput) return;
      el.assistantInput.value = prompt;
      autosizeTextarea(el.assistantInput, 130);
      el.assistantInput.focus();
    }, 190);
  }

  // ---------------------------------------------------------------------------
  // Evidence chain
  // ---------------------------------------------------------------------------

  function renderEvidenceChain() {
    const result = state.result;
    const best = result.recommended_model || {};
    const gates = best.gates || {};
    const summary = result.summary || {};
    const physics = result.physics_constraints?.data_profile?.summary || {};
    const statistics = gates.statistics || {};
    const identifiability = gates.identifiability || {};
    const bootstrap = best.evidence?.bootstrap || {};
    const openSet = result.open_set_decision || {};
    const experiment = result.experiment_design?.recommended || {};

    const scienceStatus = gateStatus(gates, "science");
    const statisticsStatus = gateStatus(gates, "statistics");
    const stabilityStatus = gateStatus(gates, "identifiability");
    const openTone = openSet.abstain ? "warn" : "pass";
    const actionTone = experiment.feasible === false ? "fail" : "pass";
    const triggers = (openSet.triggers || []).map(triggerLabel);
    const projectionGap = Number(physics.projection_gap_max) || 0;
    const scienceNote = projectionGap > 0.01
      ? `投影最大修正 ${fmtNum(projectionGap, 3)}`
      : `${physics.boundary_violations ?? 0} 边界越界 · ${physics.trend_violation_count ?? 0} 单调违例`;

    const steps = [
      {
        key: "science",
        index: "01",
        name: "科学约束",
        tone: statusTone(scienceStatus),
        state: statusLabel(scienceStatus),
        value: `${formatScore(gates.science?.score ?? best.constraint_score, 1)} 分`,
        note: scienceNote,
      },
      {
        key: "statistics",
        index: "02",
        name: "统计证据",
        tone: statusTone(statisticsStatus),
        state: statusLabel(statisticsStatus),
        value: `AICc ${fmtNum(statistics.aicc, 1)}`,
        note: `ΔAICc ${fmtNum(statistics.delta_aicc, 1)} · CV RMSE ${fmtNum(statistics.cv_rmse, 4)}`,
      },
      {
        key: "stability",
        index: "03",
        name: "稳定性",
        tone: statusTone(stabilityStatus),
        state: statusLabel(stabilityStatus),
        value: `${fmtNum(identifiability.score, 1)} 分`,
        note: `Bootstrap ${bootstrap.samples ?? result.evidence_gates?.bootstrap_samples ?? "—"} 次 · 最大标准差 ${fmtNum(identifiability.max_prediction_std, 4)}`,
      },
      {
        key: "open-set",
        index: "04",
        name: "开放集",
        tone: openTone,
        state: openSet.abstain ? "需补证" : "通过",
        value: `H_other ${fmtPct(openSet.h_other_probability)}`,
        note: triggers.length ? triggers.join(" · ") : "未触发开放集风险信号",
      },
      {
        key: "experiment",
        index: "05",
        name: "行动价值",
        tone: actionTone,
        state: experiment.feasible === false ? "受约束" : "已生成",
        value: experiment.temperature !== undefined ? `${formatTemp(experiment.temperature)}°C` : "—",
        note: `增益 ${fmtNum(experiment.expected_information_gain, 3)} · 成本 ${fmtNum(experiment.estimated_cost, 2)}`,
      },
    ];

    el.evidenceChain.innerHTML = steps.map((step, index) => {
      return `
        <button class="chain-step tone-${step.tone}" type="button" data-step="${escapeHtml(step.key)}" style="--i:${index}" aria-label="${escapeHtml(`${step.name}，${step.state}，${step.value}。点击查看详情`)}" title="${escapeHtml(step.note)}">
          <span class="chain-top">
            <span class="chain-index">${escapeHtml(step.index)}</span>
            <span class="chain-state"><span>${escapeHtml(step.state)}</span></span>
          </span>
          <span class="chain-name">${escapeHtml(step.name)}</span>
          <strong class="chain-value">${escapeHtml(step.value)}</strong>
          <span class="chain-note">${escapeHtml(step.note)}</span>
          <span class="chain-link" aria-hidden="true">→</span>
        </button>`;
    }).join("");
    el.evidenceChain.classList.remove("is-fresh");
    void el.evidenceChain.offsetWidth;
    el.evidenceChain.classList.add("is-fresh");
  }

  // ---------------------------------------------------------------------------
  // Chart
  // ---------------------------------------------------------------------------

  function renderChart() {
    const result = state.result;
    if (!result || !el.chart) return;
    const models = result.models || [];
    const recommended = result.recommended_model || {};
    const selected = models.find((model) => model.key === state.selectedModelKey) || recommended;
    const isRecommended = selected.key === recommended.key;
    const rows = Array.isArray(result.rows) ? result.rows : [];
    const anomaliesByIndex = new Map((result.anomalies || []).map((item) => [item.index, item]));

    const observed = rows.map((row, index) => ({
      temperature: Number(row.temperature),
      conversion: Number(row.conversion),
      index,
      batch: row.batch,
      sample: row.source_id || row.sample_id,
    })).filter((row) => Number.isFinite(row.temperature) && Number.isFinite(row.conversion))
      .sort((a, b) => a.temperature - b.temperature);

    let modelPoints = [];
    if (Array.isArray(selected.predictions) && selected.predictions.length === rows.length) {
      modelPoints = rows.map((row, index) => ({
        temperature: Number(row.temperature),
        conversion: Number(selected.predictions[index]),
      })).filter((point) => Number.isFinite(point.temperature) && Number.isFinite(point.conversion))
        .sort((a, b) => a.temperature - b.temperature);
    }
    if (isRecommended && Array.isArray(result.curve) && result.curve.length) {
      modelPoints = result.curve.map((point) => ({
        temperature: Number(point.temperature),
        conversion: Number(point.conversion),
      })).filter((point) => Number.isFinite(point.temperature) && Number.isFinite(point.conversion))
        .sort((a, b) => a.temperature - b.temperature);
    }

    const intervals = isRecommended
      ? (recommended.evidence?.bootstrap?.prediction_intervals || []).map((item) => ({
          temperature: Number(item.temperature),
          lower: Number(item.lower_90),
          upper: Number(item.upper_90),
        })).filter((item) => Number.isFinite(item.temperature) && Number.isFinite(item.lower) && Number.isFinite(item.upper))
      : [];

    const experiment = result.experiment_design?.recommended;
    const experimentPoint = experiment && Number.isFinite(Number(experiment.temperature))
      ? {
          temperature: Number(experiment.temperature),
          conversion: Number(experiment.predicted_conversion),
          gain: experiment.expected_information_gain,
        }
      : null;

    el.chartModelChip.textContent = isRecommended ? `${selected.name} · 推荐` : `${selected.name} · 对比`;
    if (el.restoreRecommendedBtn) el.restoreRecommendedBtn.hidden = isRecommended;
    if (el.backToRankingBtn) el.backToRankingBtn.hidden = isRecommended;
    if (el.chartLegendBand) el.chartLegendBand.classList.toggle("is-muted", !isRecommended);
    el.formulaText.textContent = selected.equation || selected.formula_expression || "—";
    el.chartCaption.textContent = isRecommended
      ? "阴影带为推荐机制的 Bootstrap 90% 预测区间；菱形为受约束的下一实验点。"
      : `正在对比「${selected.name}」；仅推荐机制提供全区间 Bootstrap 90% 预测区间。`;

    if (!observed.length) {
      el.chart.innerHTML = `<div class="empty-state"><div><strong>暂无可绘制的观测数据</strong>请检查导入数据是否包含有效的温度与转化率。</div></div>`;
      el.chart.setAttribute("aria-label", "暂无可绘制的观测数据");
      return;
    }

    const xValues = [
      ...observed.map((point) => point.temperature),
      ...modelPoints.map((point) => point.temperature),
      ...intervals.map((item) => item.temperature),
      ...(experimentPoint && Number.isFinite(experimentPoint.temperature) ? [experimentPoint.temperature] : []),
    ];
    const xScale = niceScale(Math.min(...xValues), Math.max(...xValues), 7);
    const yScale = { min: 0, max: 1, ticks: [0, 0.25, 0.5, 0.75, 1] };
    const width = 840;
    const height = 330;
    const pad = { left: 62, right: 26, top: 42, bottom: 48 };
    const innerW = width - pad.left - pad.right;
    const innerH = height - pad.top - pad.bottom;
    const xPos = (value) => pad.left + ((value - xScale.min) / (xScale.max - xScale.min || 1)) * innerW;
    const yPos = (value) => pad.top + (1 - ((value - yScale.min) / (yScale.max - yScale.min || 1))) * innerH;
    const baseY = pad.top + innerH;

    const linePoints = modelPoints.map((point) => ({ x: xPos(point.temperature), y: yPos(clamp(point.conversion, 0, 1)) }));
    const linePath = linePoints.length > 1 ? smoothPath(linePoints) : "";
    const areaPath = linePoints.length > 1
      ? `${linePath} L ${linePoints[linePoints.length - 1].x.toFixed(2)} ${baseY.toFixed(2)} L ${linePoints[0].x.toFixed(2)} ${baseY.toFixed(2)} Z`
      : "";

    const bandPoints = intervals.map((item) => ({
      x: xPos(item.temperature),
      lower: yPos(clamp(item.lower, 0, 1)),
      upper: yPos(clamp(item.upper, 0, 1)),
    }));
    const bandPath = bandPoints.length > 1
      ? `M ${bandPoints.map((point) => `${point.x.toFixed(2)} ${point.upper.toFixed(2)}`).join(" L ")} L ${[...bandPoints].reverse().map((point) => `${point.x.toFixed(2)} ${point.lower.toFixed(2)}`).join(" L ")} Z`
      : "";

    const parts = [];
    parts.push(`<defs>
      <linearGradient id="fitArea" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#1d5a46" stop-opacity="0.14"/>
        <stop offset="100%" stop-color="#1d5a46" stop-opacity="0"/>
      </linearGradient>
      <clipPath id="chartPlotClip"><rect x="${pad.left}" y="${pad.top}" width="${innerW}" height="${innerH}" rx="2"/></clipPath>
    </defs>`);

    parts.push(`<title>${escapeHtml(`${selected.name} 对观测数据的拟合曲线`)}</title>`);
    parts.push(`<desc>${escapeHtml(`共 ${observed.length} 个观测点，${(result.anomalies || []).length} 个异常点，${modelPoints.length} 个拟合点，下一实验建议 ${experimentPoint ? `${formatTemp(experimentPoint.temperature)} 摄氏度` : "暂无"}。`)}</desc>`);

    yScale.ticks.forEach((tick) => {
      const y = yPos(tick);
      parts.push(`<line class="chart-grid-line ${tick === 0 ? "is-base" : ""}" x1="${pad.left}" y1="${y.toFixed(2)}" x2="${width - pad.right}" y2="${y.toFixed(2)}"/>`);
      parts.push(`<text class="chart-axis-label" x="${pad.left - 11}" y="${(y + 3.5).toFixed(2)}" text-anchor="end">${Math.round(tick * 100)}%</text>`);
    });
    xScale.ticks.forEach((tick) => {
      const x = xPos(tick);
      parts.push(`<line class="chart-grid-line" x1="${x.toFixed(2)}" y1="${pad.top}" x2="${x.toFixed(2)}" y2="${baseY}"/>`);
      parts.push(`<text class="chart-axis-label" x="${x.toFixed(2)}" y="${(baseY + 22).toFixed(2)}" text-anchor="middle">${formatTemp(tick)}°</text>`);
    });
    parts.push(`<text class="chart-axis-title" x="16" y="${(pad.top + innerH / 2).toFixed(2)}" text-anchor="middle" transform="rotate(-90 16 ${(pad.top + innerH / 2).toFixed(2)})">转化率</text>`);
    parts.push(`<text class="chart-axis-title" x="${width - pad.right}" y="${height - 9}" text-anchor="end">温度 / °C</text>`);

    parts.push(`<g clip-path="url(#chartPlotClip)">`);
    if (bandPath) parts.push(`<path class="chart-band" d="${bandPath}"/>`);
    if (areaPath) parts.push(`<path class="chart-model-area" d="${areaPath}"/>`);
    if (linePath) parts.push(`<path class="chart-model-line" pathLength="1" d="${linePath}"/>`);
    parts.push(`</g>`);

    if (experimentPoint) {
      parts.push(`<g class="chart-experiment">`);
      const expX = xPos(experimentPoint.temperature);
      parts.push(`<line class="chart-exp-line" x1="${expX.toFixed(2)}" y1="${pad.top}" x2="${expX.toFixed(2)}" y2="${baseY}"/>`);
      if (Number.isFinite(experimentPoint.conversion)) {
        const expY = yPos(clamp(experimentPoint.conversion, 0, 1));
        const tipTitle = `下一实验 ${formatTemp(experimentPoint.temperature)}°C`;
        const tipText = `预计转化率 ${fmtPct(experimentPoint.conversion, 2)} · 信息增益 ${fmtNum(experimentPoint.gain, 3)}`;
        parts.push(`<path class="chart-exp-point" d="M ${expX.toFixed(2)} ${(expY - 6.5).toFixed(2)} L ${(expX + 6.5).toFixed(2)} ${expY.toFixed(2)} L ${expX.toFixed(2)} ${(expY + 6.5).toFixed(2)} L ${(expX - 6.5).toFixed(2)} ${expY.toFixed(2)} Z"/>`);
        parts.push(`<circle class="chart-point-hit" cx="${expX.toFixed(2)}" cy="${expY.toFixed(2)}" r="14" data-tip-title="${escapeHtml(tipTitle)}" data-tip-text="${escapeHtml(tipText)}"><title>${escapeHtml(`${tipTitle}：${tipText}`)}</title></circle>`);
      }
      const pillText = `下一实验 ${formatTemp(experimentPoint.temperature)}°C`;
      const pillWidth = 116;
      let pillX = expX + 13;
      if (pillX + pillWidth > width - pad.right) pillX = expX - 13 - pillWidth;
      pillX = clamp(pillX, pad.left, width - pad.right - pillWidth);
      parts.push(`<rect class="chart-exp-pill" x="${pillX.toFixed(2)}" y="8" width="${pillWidth}" height="22" rx="7"/>`);
      parts.push(`<text class="chart-exp-pill-text" x="${(pillX + pillWidth / 2).toFixed(2)}" y="23" text-anchor="middle">${escapeHtml(pillText)}</text>`);
      parts.push(`</g>`);
    }

    parts.push(`<g class="chart-observations">`);
    observed.forEach((point) => {
      if (anomaliesByIndex.has(point.index)) {
        parts.push(`<circle class="chart-anomaly-ring" cx="${xPos(point.temperature).toFixed(2)}" cy="${yPos(point.conversion).toFixed(2)}" r="10.5"/>`);
      }
    });

    observed.forEach((point) => {
      const anomaly = anomaliesByIndex.get(point.index);
      const x = xPos(point.temperature);
      const y = yPos(point.conversion);
      const tipTitle = `${formatTemp(point.temperature)}°C${anomaly ? " · 异常点" : ""}`;
      const tipText = `观测转化率 ${fmtPct(point.conversion, 2)}${point.batch ? ` · 批次 ${point.batch}` : ""}${anomaly ? ` · 严重度${severityLabel(anomaly.severity)}` : ""}`;
      parts.push(`<circle class="chart-point ${anomaly ? "is-anomaly" : ""}" cx="${x.toFixed(2)}" cy="${y.toFixed(2)}" r="${anomaly ? 5 : 3.7}"/>`);
      parts.push(`<circle class="chart-point-hit" cx="${x.toFixed(2)}" cy="${y.toFixed(2)}" r="13" data-tip-title="${escapeHtml(tipTitle)}" data-tip-text="${escapeHtml(tipText)}"><title>${escapeHtml(`${tipTitle}：${tipText}`)}</title></circle>`);
    });
    parts.push(`</g>`);

    el.chart.innerHTML = `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${escapeHtml(`${selected.name} 拟合曲线：${observed.length} 个观测点，${(result.anomalies || []).length} 个异常点`)}">${parts.join("")}</svg>`;
    el.chart.setAttribute("aria-label", `${selected.name} 拟合曲线：${observed.length} 个观测点，${(result.anomalies || []).length} 个异常点`);
    if (el.chartFrame && el.chartFrame.scrollWidth > el.chartFrame.clientWidth + 4) {
      el.chartCaption.textContent += " 在小屏幕上可左右滑动查看完整曲线。";
    }
    hideChartTooltip();
  }

  function niceScale(min, max, targetTicks = 6) {
    if (!Number.isFinite(min) || !Number.isFinite(max)) return { min: 0, max: 1, ticks: [0, 1] };
    if (min === max) {
      min -= 1;
      max += 1;
    }
    const raw = (max - min) / Math.max(1, targetTicks - 1);
    const magnitude = Math.pow(10, Math.floor(Math.log10(raw)));
    const normalized = raw / magnitude;
    let step;
    if (normalized <= 1) step = 1;
    else if (normalized <= 2) step = 2;
    else if (normalized <= 2.5) step = 2.5;
    else if (normalized <= 5) step = 5;
    else step = 10;
    step *= magnitude;
    const start = Math.floor(min / step) * step;
    const end = Math.ceil(max / step) * step;
    const ticks = [];
    for (let value = start; value <= end + step * 1e-6; value += step) {
      ticks.push(Number(value.toFixed(8)));
    }
    return { min: start, max: end, ticks };
  }

  function smoothPath(points) {
    if (!points.length) return "";
    if (points.length === 1) return `M ${points[0].x.toFixed(2)} ${points[0].y.toFixed(2)}`;
    let path = `M ${points[0].x.toFixed(2)} ${points[0].y.toFixed(2)}`;
    for (let i = 0; i < points.length - 1; i += 1) {
      const p0 = points[i - 1] || points[i];
      const p1 = points[i];
      const p2 = points[i + 1];
      const p3 = points[i + 2] || p2;
      const cp1x = p1.x + (p2.x - p0.x) / 6;
      const cp1y = p1.y + (p2.y - p0.y) / 6;
      const cp2x = p2.x - (p3.x - p1.x) / 6;
      const cp2y = p2.y - (p3.y - p1.y) / 6;
      path += ` C ${cp1x.toFixed(2)} ${cp1y.toFixed(2)}, ${cp2x.toFixed(2)} ${cp2y.toFixed(2)}, ${p2.x.toFixed(2)} ${p2.y.toFixed(2)}`;
    }
    return path;
  }

  function handleChartPointer(event) {
    const target = event.target?.closest?.("[data-tip-title]");
    if (!target) {
      hideChartTooltip();
      return;
    }
    showChartTooltip(target, event);
  }

  function showChartTooltip(target, event) {
    if (!el.chartTooltip || !el.chartFrame) return;
    const title = target.dataset.tipTitle || "";
    const text = target.dataset.tipText || "";
    el.chartTooltip.innerHTML = `<strong>${escapeHtml(title)}</strong><span>${escapeHtml(text)}</span>`;
    el.chartTooltip.hidden = false;
    const frameRect = el.chartFrame.getBoundingClientRect();
    let x;
    let y;
    if (event && Number.isFinite(event.clientX) && event.clientX > 0) {
      x = event.clientX - frameRect.left;
      y = event.clientY - frameRect.top;
    } else {
      const rect = target.getBoundingClientRect();
      x = rect.left + rect.width / 2 - frameRect.left;
      y = rect.top - frameRect.top;
    }
    const half = Math.min(130, el.chartFrame.clientWidth / 2 - 8);
    x = clamp(x, half, Math.max(half, el.chartFrame.clientWidth - half));
    y = Math.max(38, y);
    el.chartTooltip.style.left = `${x}px`;
    el.chartTooltip.style.top = `${y}px`;
  }

  function hideChartTooltip() {
    if (el.chartTooltip) el.chartTooltip.hidden = true;
  }

  function selectModel(key, options = {}) {
    if (!state.result) return;
    const models = state.result.models || [];
    if (!models.some((model) => model.key === key)) return;
    state.selectedModelKey = key;
    renderChart();
    renderRanking();
    if (options.scroll !== false) {
      scrollToSection("chartPanel");
    }
  }

  // ---------------------------------------------------------------------------
  // Ranking
  // ---------------------------------------------------------------------------

  function renderRanking() {
    const result = state.result;
    if (!result || !el.rankingBody) return;
    const items = result.hypothesis_ranking?.items || result.models || [];
    const models = result.models || [];
    const modelMap = new Map(models.map((model) => [model.key, model]));
    const passCount = Number(result.summary?.models_passing_all_gates || 0);
    const recommendedKey = result.recommended_model?.key;
    const selectedKey = state.selectedModelKey || recommendedKey;
    const visibleItems = state.showAllModels ? items : items.slice(0, 5);

    el.rankingCount.textContent = `${items.length} 个候选 · ${passCount} 个通过全部门控`;
    if (el.toggleAllModelsBtn) {
      el.toggleAllModelsBtn.hidden = items.length <= 5;
      el.toggleAllModelsBtn.textContent = state.showAllModels ? "收起列表" : `展开全部 ${items.length} 个`;
    }

    if (!visibleItems.length) {
      el.rankingBody.innerHTML = `<tr><td colspan="6" class="table-empty">当前没有可用的候选机制。</td></tr>`;
      return;
    }

    el.rankingBody.innerHTML = visibleItems.map((item, index) => {
      const model = modelMap.get(item.key) || item;
      const gates = model.gates || {};
      const status = model.gate_status || item.gate_status || (gates.science?.status === "pass" ? "pass" : "caution");
      const gateItems = ["science", "statistics", "identifiability"].map((gateKey) => {
        const gStatus = gates[gateKey]?.status || (gateKey === "science" ? status : "caution");
        return `<span class="gate-dot is-${statusTone(gStatus)}" title="${escapeHtml(`${gateLabel(gateKey)}：${statusLabel(gStatus)}`)}"></span>`;
      }).join("");
      const score = clamp(Number(item.evidence_score ?? model.evidence_score) || 0, 0, 100);
      const selected = item.key === selectedKey;
      const rank = String(item.rank ?? index + 1).padStart(2, "0");
      return `
        <tr class="ranking-row ${selected ? "is-selected" : ""}" data-model-key="${escapeHtml(item.key)}" tabindex="0" aria-pressed="${selected}" aria-label="${escapeHtml(`${item.name || model.name}，证据分 ${fmtNum(item.evidence_score ?? model.evidence_score, 1)}，点击对比拟合曲线`)}">
          <td><span class="rank-badge">${escapeHtml(rank)}</span></td>
          <td>
            <div class="candidate">
              <strong>${escapeHtml(item.name || model.name || item.key)}</strong>
              <small>${escapeHtml(familyLabel(model, item))}</small>
            </div>
          </td>
          <td class="col-score">
            <div class="score-cell">
              <span class="score-number">${fmtNum(item.evidence_score ?? model.evidence_score, 1)}</span>
              <span class="score-track"><i class="score-fill ${status === "fail" ? "is-fail" : status === "caution" ? "is-caution" : ""}" style="width:${score.toFixed(1)}%"></i></span>
            </div>
          </td>
          <td class="col-gates"><span class="gate-dots" aria-label="三道门控">${gateItems}</span></td>
          <td class="col-num"><span class="numeric">${fmtNum(item.r2 ?? model.r2, 4)}</span></td>
          <td class="col-num"><span class="numeric is-muted">${fmtNum(item.cv_rmse ?? model.evidence?.cv_rmse, 4)}</span></td>
        </tr>`;
    }).join("");

    if (el.rankingFoot) {
      const selectedModel = modelMap.get(selectedKey);
      const tableScroll = el.rankingBody.closest(".table-scroll");
      const tableHint = tableScroll && tableScroll.scrollWidth > tableScroll.clientWidth + 4
        ? " 在小屏幕上可左右滑动表格查看完整列。"
        : "";
      if (selectedKey !== recommendedKey && selectedModel) {
        el.rankingFoot.textContent = `正在对比「${selectedModel.name}」；点击其他候选切换，或在上方恢复推荐模型。${tableHint}`;
      } else {
        el.rankingFoot.textContent = `点击任一候选，可切换上方拟合曲线进行对比。三道圆点依次代表科学约束、统计证据与稳定性门控。${tableHint}`;
      }
    }
  }

  function gateLabel(key) {
    return key === "science" ? "科学约束" : key === "statistics" ? "统计证据" : "稳定性";
  }

  // ---------------------------------------------------------------------------
  // Anomalies
  // ---------------------------------------------------------------------------

  function renderAnomalies() {
    const result = state.result;
    const anomalies = result.anomalies || [];
    const attribution = result.anomaly_attribution || {};
    const causeLabels = attribution.cause_labels || {};
    const highest = highestSeverity(anomalies);
    const tone = anomalies.length ? (highest === "high" || highest === "critical" ? "red" : "amber") : "green";
    if (el.anomalyBadge) {
      el.anomalyBadge.className = `soft-tag tone-${tone}`;
      el.anomalyBadge.textContent = anomalies.length ? `${anomalies.length} 个待复核` : "未发现异常";
    }
    if (!anomalies.length) {
      el.anomalyList.innerHTML = `<div class="empty-state"><div><strong>本次数据未发现需要标记的异常点</strong>系统仍保留原始值、单位和来源字段，后续可继续追溯与复核。</div></div>`;
      return;
    }

    el.anomalyList.innerHTML = anomalies.map((anomaly) => {
      const severity = String(anomaly.severity || "medium").toLowerCase();
      const sevTone = severity === "high" || severity === "critical" ? "red" : severity === "low" ? "green" : "amber";
      const posterior = anomaly.posterior || {};
      const entries = Object.entries(posterior)
        .map(([key, value]) => [key, Number(value) || 0])
        .sort((a, b) => b[1] - a[1]);
      const top = entries[0] || ["model_mismatch", 0];
      const topLabel = causeLabels[top[0]] || top[0];
      const bars = CAUSE_ORDER.map((key) => {
        const probability = Number(posterior[key]) || 0;
        return `<span class="${CAUSE_CLASSES[key] || ""}" style="width:${clamp(probability * 100, 0, 100).toFixed(1)}%" title="${escapeHtml(`${causeLabels[key] || key} ${fmtPct(probability, 1)}`)}"></span>`;
      }).join("");
      const description = anomaly.action
        ? `${anomaly.reason || "建议先复核该记录。"} 建议动作：${anomaly.action}`
        : anomaly.reason || "建议先复核对应批次、原始记录与仪器校准。";
      return `
        <article class="anomaly-item">
          <div class="anomaly-head">
            <span class="severity-tag tone-${sevTone}">${escapeHtml(severityLabel(severity))}严重度</span>
            <span class="anomaly-temp">${formatTemp(anomaly.temperature)}°C</span>
            <span class="anomaly-batch">批次 ${escapeHtml(anomaly.batch || "—")} · 样本 ${escapeHtml(String((anomaly.index ?? 0) + 1))}</span>
            <span class="anomaly-retained">${anomaly.raw_value_retained === false ? "原始值待核对" : "原始值已保留"}</span>
          </div>
          <div class="anomaly-grid">
            <div><span>观测转化率</span><strong>${fmtPct(anomaly.conversion, 2)}</strong></div>
            <div><span>模型残差</span><strong>${fmtSigned(anomaly.residual, 4)}</strong></div>
            <div><span>主要后验倾向</span><strong>${escapeHtml(topLabel)} ${fmtPct(top[1], 0)}</strong></div>
          </div>
          <div class="posterior-mini" aria-label="异常原因后验分布">${bars}</div>
          <p class="anomaly-action"><span class="anomaly-arrow" aria-hidden="true">→</span><span>${escapeHtml(description)}</span></p>
        </article>`;
    }).join("");
  }

  // ---------------------------------------------------------------------------
  // Experiment design
  // ---------------------------------------------------------------------------

  function renderExperiment() {
    const result = state.result;
    const design = result.experiment_design || {};
    const recommended = design.recommended || {};
    const candidates = design.candidates || [];
    const hasPoint = Number.isFinite(Number(recommended.temperature));

    if (el.experimentConfirmBadge) {
      el.experimentConfirmBadge.textContent = design.human_confirmation_required ? "需人工确认" : "满足约束";
    }
    el.nextTemp.textContent = hasPoint ? formatTemp(recommended.temperature) : "—";
    if (hasPoint) {
      const region = regionLabel(recommended.region);
      const fallbackCopy = decisionInfo(result).abstain
        ? `用于区分候选机制、降低开放集不确定性；该点位于${region}，满足当前温度、安全与预算约束。`
        : `用于验证推荐机制的${region === "外推区间" ? "外推边界" : "预测稳定性"}；该点位于${region}，满足当前温度、安全与预算约束。`;
      el.nextExperimentCopy.textContent = state.interpretation?.experiment_reason || fallbackCopy;
    } else {
      el.nextExperimentCopy.textContent = "当前未生成满足约束的实验点，请检查实验约束配置或重新运行分析。";
    }
    el.expPredicted.textContent = fmtPct(recommended.predicted_conversion, 1);
    el.expGain.textContent = fmtNum(recommended.expected_information_gain, 3);
    el.expCost.textContent = fmtNum(recommended.estimated_cost, 2);
    el.expRegion.textContent = regionLabel(recommended.region);

    const maxUtility = Math.max(1e-9, ...candidates.slice(0, 3).map((item) => Number(item.utility) || 0));
    el.experimentCandidates.innerHTML = candidates.slice(0, 3).map((item, index) => {
      const utility = Number(item.utility) || 0;
      const width = clamp((utility / maxUtility) * 100, 4, 100);
      return `
        <div class="candidate-row ${index === 0 ? "is-top" : ""}" title="${escapeHtml(`效用 ${fmtNum(item.utility, 3)} · 成本 ${fmtNum(item.estimated_cost, 2)}`)}">
          <span class="candidate-rank">${String(index + 1).padStart(2, "0")}</span>
          <span class="candidate-temp">${formatTemp(item.temperature)}°C</span>
          <span class="candidate-bar"><i style="width:${width.toFixed(1)}%"></i></span>
          <span class="candidate-eig">${fmtNum(item.expected_information_gain, 3)}</span>
        </div>`;
    }).join("");

    if (el.exportExperimentBtn) el.exportExperimentBtn.disabled = !candidates.length;
    if (el.openExperimentDetailBtn) el.openExperimentDetailBtn.disabled = !candidates.length;
  }

  function openExperimentDialog() {
    const result = state.result;
    const design = result?.experiment_design;
    if (!design || !(design.candidates || []).length) {
      showToast("当前没有可查看的实验候选", "error");
      return;
    }
    const recommended = design.recommended || {};
    const candidates = design.candidates || [];
    const constraints = design.constraints || {};
    const rows = candidates.map((item, index) => `
      <tr class="${index === 0 ? "is-recommended-row" : ""}">
        <td class="mono">${String(index + 1).padStart(2, "0")}</td>
        <td class="mono">${formatTemp(item.temperature)} °C</td>
        <td class="mono">${fmtPct(item.predicted_conversion, 2)}</td>
        <td class="mono">${fmtNum(item.expected_information_gain, 3)}</td>
        <td class="mono">${fmtNum(item.estimated_cost, 2)}</td>
        <td class="mono">${fmtNum(item.utility, 3)}</td>
        <td>${escapeHtml(regionLabel(item.region))}</td>
        <td><span class="row-flag ${item.feasible === false ? "is-anomaly" : "is-normal"}">${item.feasible === false ? "不可行" : "可行"}</span></td>
      </tr>`).join("");
    const constraintChips = [
      ["温度下限", `${formatTemp(constraints.temperature_min)}°C`],
      ["温度上限", `${formatTemp(constraints.temperature_max)}°C`],
      ["安全上限", `${formatTemp(constraints.safety_max_temperature)}°C`],
      ["预算", fmtNum(constraints.budget, 2)],
      ["成本权重", fmtNum(constraints.cost_weight, 2)],
    ].map(([label, value]) => `<span class="constraint-chip">${escapeHtml(label)} ${escapeHtml(value)}</span>`).join("");

    el.experimentDialogBody.innerHTML = `
      <div class="experiment-summary-strip">
        <div><span>建议温度</span><strong>${formatTemp(recommended.temperature)}°C</strong></div>
        <div><span>期望信息增益</span><strong>${fmtNum(recommended.expected_information_gain, 3)}</strong></div>
        <div><span>估算成本</span><strong>${fmtNum(recommended.estimated_cost, 2)}</strong></div>
        <div><span>实验区域</span><strong>${escapeHtml(regionLabel(recommended.region))}</strong></div>
      </div>
      <div class="audit-table-wrap experiment-dialog-table">
        <table class="data-table">
          <thead><tr><th>排名</th><th>温度</th><th>预计转化率</th><th>信息增益</th><th>估算成本</th><th>效用</th><th>区域</th><th>状态</th></tr></thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
      <div class="experiment-constraints">${constraintChips}</div>
      <p class="block-note">${design.rejected_count ? `另有 ${design.rejected_count} 个候选因约束被剔除。` : "以上候选均通过当前温度、安全与预算约束。"} 系统只提供决策建议，不直接控制设备。</p>`;
    showDialog(el.experimentDialog);
  }

  function exportExperimentCsv() {
    const result = state.result;
    const design = result?.experiment_design;
    const candidates = design?.candidates || [];
    if (!candidates.length) {
      showToast("当前没有可导出的实验候选", "error");
      return;
    }
    const headers = ["排名", "温度(°C)", "预计转化率", "期望信息增益", "估算成本", "效用", "实验区域", "是否可行"];
    const lines = [headers.map(csvCell).join(",")];
    candidates.forEach((item, index) => {
      lines.push([
        index + 1,
        item.temperature,
        item.predicted_conversion,
        item.expected_information_gain,
        item.estimated_cost,
        item.utility,
        regionLabel(item.region),
        item.feasible === false ? "否" : "是",
      ].map(csvCell).join(","));
    });
    const filename = `zhigou-experiment-plan-${state.scenarioId || "custom"}.csv`;
    downloadBlob(new Blob(["\uFEFF" + lines.join("\r\n")], { type: "text/csv;charset=utf-8" }), filename);
    showToast("实验计划 CSV 已开始下载", "ok");
  }

  // ---------------------------------------------------------------------------
  // Open-set decision
  // ---------------------------------------------------------------------------

  function renderOpenSet() {
    const result = state.result;
    const openSet = result.open_set_decision || {};
    const abstain = Boolean(result.summary?.abstained || openSet.abstain);
    const hOther = Number(openSet.h_other_probability) || 0;
    const tone = abstain ? "amber" : "green";
    const models = result.models || [];
    const modelNames = new Map(models.map((model) => [model.key, model.name]));

    el.hotherValue.textContent = fmtPct(hOther);
    if (el.hotherMeter) {
      el.hotherMeter.style.width = `${clamp(hOther * 100, 0, 100).toFixed(1)}%`;
      el.hotherMeter.style.background = tone === "amber" ? "var(--amber)" : "var(--green)";
    }
    el.openSetVerdict.className = `open-set-verdict tone-${tone}`;
    el.openSetVerdict.textContent = abstain ? "触发开放集拒答" : "未触发开放集拒答";
    el.openSetSummary.textContent = abstain
      ? `库外解释力仍有 ${fmtPct(hOther)}，高于 35% 门槛。系统保留 H_other，不强制形成唯一结论。`
      : `H_other 为 ${fmtPct(hOther)}，低于 35% 门槛；候选机制库足以解释当前数据，可以形成暂定结论。`;
    el.posteriorTotal.textContent = `后验熵 ${fmtNum(openSet.posterior_entropy, 3)}`;

    const hypotheses = openSet.hypotheses || {};
    const nonOther = Object.entries(hypotheses)
      .filter(([key]) => key !== "H_other")
      .map(([key, value]) => ({ key, value: Number(value) || 0 }))
      .sort((a, b) => b.value - a.value);
    const segments = [];
    const legend = [];
    const top = nonOther[0];
    const second = nonOther[1];
    if (top && top.value > 0.0005) {
      const label = modelNames.get(top.key) || top.key;
      segments.push({ label, value: top.value, cls: "is-top", dot: "is-top" });
      legend.push({ label, value: top.value, dot: "is-top" });
    }
    if (second && second.value > 0.005) {
      const label = modelNames.get(second.key) || second.key;
      segments.push({ label, value: second.value, cls: "is-rest", dot: "is-rest" });
      legend.push({ label, value: second.value, dot: "is-rest" });
    }
    const shownValue = segments.reduce((sum, item) => sum + item.value, 0);
    const rest = Math.max(0, 1 - shownValue - hOther);
    if (rest > 0.005) {
      segments.push({ label: "其他候选", value: rest, cls: "is-rest", dot: "is-rest" });
      legend.push({ label: "其他候选", value: rest, dot: "is-rest" });
    }
    segments.push({ label: "H_other", value: hOther, cls: "is-hother", dot: "is-hother" });
    legend.push({ label: "H_other", value: hOther, dot: "is-hother" });

    el.posteriorStack.innerHTML = segments.map((segment) => `<span class="posterior-seg ${segment.cls}" style="width:${(segment.value * 100).toFixed(2)}%" title="${escapeHtml(`${segment.label} ${fmtPct(segment.value)}`)}"></span>`).join("");
    el.posteriorLegend.innerHTML = legend.map((item) => `<span><i class="${item.dot}"></i>${escapeHtml(item.label)} <strong>${fmtPct(item.value)}</strong></span>`).join("");

    const triggers = openSet.triggers || [];
    el.openSetTriggers.innerHTML = triggers.length
      ? triggers.map((trigger) => `<span class="trigger-chip">${escapeHtml(triggerLabel(trigger))}</span>`).join("")
      : `<span class="trigger-chip ok">未触发开放集风险信号</span>`;
  }

  // ---------------------------------------------------------------------------
  // Audit
  // ---------------------------------------------------------------------------

  function renderAudit() {
    setAuditTab(state.auditTab, false);
    const result = state.result;
    const rows = result.rows || [];
    const anomalies = new Map((result.anomalies || []).map((item) => [item.index, item]));
    const shownRows = rows.slice(0, 50);
    const tableRows = shownRows.map((row, index) => {
      const anomaly = anomalies.get(index);
      const sourceLabel = row.instrument || row.source || row.provenance?.source || "—";
      return `
        <tr class="${anomaly ? "is-anomaly-row" : ""}">
          <td class="mono">${escapeHtml(row.source_id || row.sample_id || `#${index + 1}`)}</td>
          <td class="mono">${formatTemp(row.temperature)} °C</td>
          <td class="mono">${fmtPct(row.conversion, 2)}</td>
          <td>${escapeHtml(row.batch || "—")}</td>
          <td>${escapeHtml(sourceLabel)}</td>
          <td><span class="row-flag ${anomaly ? "is-anomaly" : "is-normal"}">${anomaly ? "待复核" : "正常"}</span></td>
        </tr>`;
    }).join("");
    el.auditRows.innerHTML = `
      <div class="audit-table-wrap">
        <table class="data-table">
          <thead><tr><th>样本号</th><th>温度</th><th>转化率</th><th>批次</th><th>仪器 / 来源</th><th>状态</th></tr></thead>
          <tbody>${tableRows || `<tr><td colspan="6" class="table-empty">暂无标准化数据</td></tr>`}</tbody>
        </table>
      </div>
      <p class="audit-caption">显示 ${shownRows.length} / ${rows.length} 行 · 原始值与标准化值均保留${rows.length > 50 ? "（仅显示前 50 行）" : ""}</p>`;

    const contract = result.data_contract || {};
    const unitMap = { C: "摄氏度 °C", K: "开尔文 K", F: "华氏度 °F" };
    const convMap = { fraction: "0–1 比例", percent: "百分比" };
    const provenance = Array.isArray(contract.provenance_fields) ? contract.provenance_fields : [];
    el.auditContract.innerHTML = `
      <div class="contract-grid">
        <div class="contract-card"><span>温度标准单位</span><strong>${escapeHtml(unitMap[contract.normalized_temperature_unit] || contract.normalized_temperature_unit || "—")}</strong></div>
        <div class="contract-card"><span>响应标准单位</span><strong>${escapeHtml(convMap[contract.normalized_conversion_unit] || contract.normalized_conversion_unit || "—")}</strong></div>
        <div class="contract-card"><span>原始值保留</span><strong>${contract.raw_values_retained ? "是 · 只读" : "否"}</strong></div>
      </div>
      <div class="contract-provenance">
        <span>可追溯来源字段</span>
        <div class="chip-row">${provenance.length ? provenance.map((field) => `<span class="data-chip">${escapeHtml(field)}</span>`).join("") : `<span class="data-chip">未提供额外追溯字段</span>`}</div>
      </div>
      <p class="audit-caption">系统内部统一使用摄氏度与 [0, 1] 比例计算，同时在 rows[].raw 中保留原始输入；异常点只标记，不删除。</p>`;

    const audit = result.audit || {};
    const trace = Array.isArray(audit.decision_trace) ? audit.decision_trace : [];
    const traceItems = trace.map((key) => {
      const label = TRACE_LABELS[key] || [String(key).replace(/_/g, " "), "审计步骤"];
      return `<li class="trace-item"><span class="trace-dot"></span><span class="trace-copy"><strong>${escapeHtml(label[0])}</strong><small>${escapeHtml(label[1])} · ${escapeHtml(key)}</small></span></li>`;
    }).join("");
    const evidenceGates = result.evidence_gates || {};
    const config = result.config || {};
    el.auditTrace.innerHTML = `
      <ol class="trace-list">${traceItems || `<li class="trace-item"><span class="trace-dot"></span><span class="trace-copy"><strong>暂无决策轨迹</strong><small>请重新运行分析</small></span></li>`}</ol>
      <div class="chip-row" style="margin-top:12px">
        <span class="data-chip">随机种子 ${escapeHtml(String(audit.random_seed ?? "—"))}</span>
        <span class="data-chip">Bootstrap ${escapeHtml(String(evidenceGates.bootstrap_samples ?? "—"))}</span>
        <span class="data-chip">CV Folds ${escapeHtml(String(evidenceGates.cv_folds ?? "—"))}</span>
        <span class="data-chip">求解器 ${escapeHtml(String(config.solver || "—"))}</span>
        <span class="data-chip">最大迭代 ${escapeHtml(String(config.max_iter ?? "—"))}</span>
      </div>`;

    const best = result.recommended_model || {};
    const openSet = result.open_set_decision || {};
    const hash = audit.data_sha256 || "";
    el.auditHash.textContent = hash || "—";
    el.auditHash.title = hash;
    const facts = [
      ["引擎版本", audit.engine_version || "—"],
      ["随机种子", String(audit.random_seed ?? "—")],
      ["推荐机制", best.name || "—"],
      ["开放集决策", openSet.abstain ? "补证后再决策" : "暂定结论"],
      ["候选机制", `${(result.models || []).length} 个`],
    ];
    el.auditFacts.innerHTML = facts.map(([label, value]) => `<div><dt>${escapeHtml(label)}</dt><dd>${escapeHtml(value)}</dd></div>`).join("");
  }

  function setAuditTab(tab, focus = false) {
    if (!AUDIT_TAB_NAMES.includes(tab)) return;
    state.auditTab = tab;
    document.querySelectorAll(".audit-tab").forEach((button) => {
      const active = button.dataset.auditTab === tab;
      button.classList.toggle("is-active", active);
      button.setAttribute("aria-selected", active ? "true" : "false");
      if (active && focus) button.focus();
    });
    document.querySelectorAll(".audit-pane").forEach((pane) => {
      pane.classList.toggle("is-active", pane.dataset.auditPane === tab);
    });
  }

  function applyDetailsTabState() {
    const active = DETAILS_TABS.includes(state.detailsTab) ? state.detailsTab : "models";
    document.querySelectorAll(".details-tab").forEach((button) => {
      const isActive = button.dataset.detailsTab === active;
      button.classList.toggle("is-active", isActive);
      button.setAttribute("aria-selected", isActive ? "true" : "false");
    });
    document.querySelectorAll(".details-pane").forEach((pane) => {
      pane.classList.toggle("is-active", pane.dataset.detailsPane === active);
    });
    positionDetailsIndicator();
  }

  function setDetailsTab(tab, options = {}) {
    if (!DETAILS_TABS.includes(tab) || tab === state.detailsTab) return;
    const update = () => {
      state.detailsTab = tab;
      applyDetailsTabState();
    };
    if (options.instant || prefersReducedMotion() || typeof document.startViewTransition !== "function") {
      update();
      return;
    }
    try {
      const transition = document.startViewTransition(update);
      transition.finished.catch(() => {});
    } catch (error) {
      update();
    }
  }

  function positionScenarioIndicator() {
    if (!el.scenarioTabs) return;
    const indicator = el.scenarioTabs.querySelector(".tab-indicator");
    const active = el.scenarioTabs.querySelector(".scenario-tab.is-active");
    if (!indicator) return;
    if (!active) {
      indicator.classList.remove("is-ready");
      return;
    }
    const gutter = 8;
    indicator.style.width = `${Math.max(10, active.offsetWidth - gutter * 2)}px`;
    indicator.style.transform = `translateX(${active.offsetLeft + gutter}px)`;
    indicator.classList.add("is-ready");
  }

  function positionDetailsIndicator() {
    if (!el.detailsTabs || !el.detailsIndicator) return;
    const active = el.detailsTabs.querySelector(".details-tab.is-active");
    if (!active) {
      el.detailsIndicator.classList.remove("is-ready");
      return;
    }
    const gutter = 8;
    el.detailsIndicator.style.width = `${Math.max(10, active.offsetWidth - gutter * 2)}px`;
    el.detailsIndicator.style.transform = `translateX(${active.offsetLeft + gutter}px)`;
    el.detailsIndicator.classList.add("is-ready");
  }

  function syncTopbarHeight() {
    if (!el.topbar) return;
    document.documentElement.style.setProperty("--topbar-height", `${el.topbar.offsetHeight}px`);
  }

  async function copyAuditSummary() {
    const result = state.result;
    if (!result) return;
    const audit = result.audit || {};
    const best = result.recommended_model || {};
    const openSet = result.open_set_decision || {};
    const lines = [
      "知构引擎 SCIG · 分析审计摘要",
      `项目：${state.currentTitle}`,
      `样本数：${result.summary?.sample_count ?? (result.rows || []).length}`,
      `推荐机制：${best.name || "—"}`,
      `开放集判断：${openSet.abstain ? "建议补证" : "暂定结论"}（H_other ${fmtPct(openSet.h_other_probability)}）`,
      `数据 SHA-256：${audit.data_sha256 || "—"}`,
      `引擎版本：${audit.engine_version || "—"}`,
      `随机种子：${audit.random_seed ?? "—"}`,
      `生成时间：${new Date().toLocaleString("zh-CN", { hour12: false })}`,
    ];
    await copyText(lines.join("\n"), "审计摘要已复制");
  }

  // ---------------------------------------------------------------------------
  // Evidence detail / demo guide dialogs
  // ---------------------------------------------------------------------------

  function renderMetrics(items) {
    return `<div class="info-metrics">${items.map(([label, value]) => `<div class="info-metric"><span>${escapeHtml(label)}</span><strong>${escapeHtml(String(value))}</strong></div>`).join("")}</div>`;
  }

  function openInfoDialog({ kicker, title, body }) {
    el.infoDialogKicker.textContent = kicker;
    el.infoDialogTitle.textContent = title;
    el.infoDialogBody.innerHTML = body;
    showDialog(el.infoDialog);
  }

  function openEvidenceStep(stepKey) {
    const result = state.result;
    if (!result) return;
    const best = result.recommended_model || {};
    const gates = best.gates || {};
    const evidence = best.evidence || {};
    const summary = result.summary || {};
    const physics = result.physics_constraints || {};
    const physical = physics.data_profile?.summary || {};
    const openSet = result.open_set_decision || {};
    const design = result.experiment_design || {};
    const recommended = design.recommended || {};
    const bootstrap = evidence.bootstrap || {};

    if (stepKey === "science") {
      const rules = (physics.rules || []).map((rule) => `<li><strong>${escapeHtml(rule.title)}</strong>：${escapeHtml(rule.detail)}</li>`).join("");
      openInfoDialog({
        kicker: "论证 · 01 / 科学约束",
        title: "科学约束：先看物理上是否可行",
        body: `
          <p class="info-lead">科学约束是证据链的第一道门：系统先检查边界、单调性、可行域投影与参数可行性，而不是直接把“拟合最好”当成机制成立。</p>
          ${renderMetrics([
            ["数据物理评分", `${fmtNum(physical.score ?? summary.physics_score, 1)} / 100`],
            ["边界越界", `${physical.boundary_violations ?? 0} 个`],
            ["单调违例", `${physical.trend_violation_count ?? 0} 个`],
            ["投影最大修正", fmtNum(physical.projection_gap_max, 3)],
            ["推荐机制约束评分", `${formatScore(best.constraint?.score ?? best.constraint_score, 1)} / 100`],
            ["通过门控的机制", `${summary.models_passing_all_gates ?? 0} 个`],
          ])}
          <h3 class="info-section-title">这一步在检查什么</h3>
          <ul class="info-list">${rules || "<li>检查边界、单调性与可行域投影。</li>"}</ul>
          <div class="info-note">推荐机制“${escapeHtml(best.name || "—")}”的科学约束状态为“${escapeHtml(statusLabel(gateStatus(gates, "science")))}”。原始值不会因投影而被覆盖，投影结果只用于诊断。</div>`,
      });
      return;
    }
    if (stepKey === "statistics") {
      const statistics = gates.statistics || {};
      openInfoDialog({
        kicker: "论证 · 02 / 统计证据",
        title: "统计证据：拟合好，不等于能泛化",
        body: `
          <p class="info-lead">统计证据门控同时查看信息准则与交叉验证，避免参数更多的候选机制仅凭样本内拟合取胜。</p>
          ${renderMetrics([
            ["AICc", fmtNum(statistics.aicc ?? evidence.aicc, 3)],
            ["BIC", fmtNum(best.bic, 3)],
            ["ΔAICc", fmtNum(statistics.delta_aicc ?? evidence.delta_aicc, 3)],
            ["CV RMSE", fmtNum(statistics.cv_rmse ?? evidence.cv_rmse, 4)],
            ["CV 误差比", fmtNum(evidence.cv_error_ratio, 3)],
            ["CV 失败次数", evidence.cv_failures ?? 0],
          ])}
          <h3 class="info-section-title">如何理解这些数值</h3>
          <ul class="info-list">
            <li><strong>AICc / BIC</strong>：在拟合误差基础上惩罚模型复杂度，适合小样本模型比较。</li>
            <li><strong>ΔAICc</strong>：相对当前最优候选的差距；系统会结合门控规则决定候选是否被保留。</li>
            <li><strong>CV RMSE</strong>：留出折的均方根误差，用来检查模型在未见样本上的泛化表现。</li>
          </ul>
          <div class="info-note">门控状态：${escapeHtml(statusLabel(gateStatus(gates, "statistics")))}。统计支持只是证据链的一环，仍需要稳定性和开放集判断。</div>`,
      });
      return;
    }
    if (stepKey === "stability") {
      openInfoDialog({
        kicker: "论证 · 03 / 稳定性",
        title: "稳定性：结论经得起重采样吗",
        body: `
          <p class="info-lead">系统通过 Bootstrap 重采样检查参数可识别性、预测区间和机制排序稳定性，避免结论依赖少数几个样本。</p>
          ${renderMetrics([
            ["稳定性评分", `${fmtNum(gates.identifiability?.score ?? bootstrap.score, 1)} / 100`],
            ["Bootstrap 次数", bootstrap.samples ?? result.evidence_gates?.bootstrap_samples ?? "—"],
            ["成功重拟合", bootstrap.successful_refits ?? "—"],
            ["失败率", fmtPct(bootstrap.failure_rate, 1)],
            ["参数 CV 中位数", fmtNum(bootstrap.median_parameter_cv, 3)],
            ["最大预测标准差", fmtNum(gates.identifiability?.max_prediction_std ?? bootstrap.max_prediction_std, 4)],
          ])}
          <h3 class="info-section-title">这一步回答什么问题</h3>
          <ul class="info-list">
            <li>参数是否稳定可识别，还是在不同重采样下剧烈变化？</li>
            <li>预测区间是否足够窄，能够支撑下一步实验决策？</li>
            <li>候选机制排序是否稳定，还是只在当前样本上偶然领先？</li>
          </ul>
          <div class="info-note">稳定性评分：${fmtNum(gates.identifiability?.score ?? bootstrap.score, 1)}；状态：${escapeHtml(statusLabel(gateStatus(gates, "identifiability")))}。置信带在拟合曲线图中以浅色阴影展示。</div>`,
      });
      return;
    }
    if (stepKey === "open-set") {
      const triggers = (openSet.triggers || []).map(triggerLabel);
      openInfoDialog({
        kicker: "论证 · 04 / 开放集",
        title: "开放集：什么时候不该下结论",
        body: `
          <p class="info-lead">如果候选机制库无法解释当前数据，系统会把剩余解释力留给 H_other，而不是强行在已有机制中选一个“最不差”的答案。</p>
          ${renderMetrics([
            ["H_other", fmtPct(openSet.h_other_probability)],
            ["拒答门槛", "35%"],
            ["后验熵", fmtNum(openSet.posterior_entropy, 3)],
            ["当前决策", openSet.abstain ? "建议补证" : "可形成暂定结论"],
            ["触发信号数", `${(openSet.triggers || []).length} 个`],
          ])}
          <h3 class="info-section-title">本次触发因素</h3>
          <ul class="info-list">${triggers.length ? triggers.map((item) => `<li>${escapeHtml(item)}</li>`).join("") : "<li>当前没有额外触发信号。</li>"}</ul>
          <div class="info-note">H_other 是可解释的启发式概率，用于提示“库外机制仍可能存在”，不是经领域校准的真实因果概率。当前状态：${openSet.abstain ? "高于门槛，触发拒答并建议补证" : "低于门槛，允许暂定结论"}。</div>`,
      });
      return;
    }
    if (stepKey === "experiment") {
      const constraints = design.constraints || {};
      openInfoDialog({
        kicker: "论证 · 05 / 行动价值",
        title: "行动价值：下一次实验选在哪里",
        body: `
          <p class="info-lead">下一实验点不是“离最大值最近”的点，而是在温度、安全、预算和成本权重约束下，信息价值最高的可行点。</p>
          ${renderMetrics([
            ["建议温度", `${formatTemp(recommended.temperature)}°C`],
            ["预计转化率", fmtPct(recommended.predicted_conversion, 2)],
            ["期望信息增益", fmtNum(recommended.expected_information_gain, 3)],
            ["估算成本", fmtNum(recommended.estimated_cost, 2)],
            ["效用", fmtNum(recommended.utility, 3)],
            ["实验区域", regionLabel(recommended.region)],
          ])}
          <h3 class="info-section-title">当前约束</h3>
          <div class="experiment-constraints">
            <span class="constraint-chip">温度 ${formatTemp(constraints.temperature_min)}–${formatTemp(constraints.temperature_max)}°C</span>
            <span class="constraint-chip">安全上限 ${formatTemp(constraints.safety_max_temperature)}°C</span>
            <span class="constraint-chip">预算 ${fmtNum(constraints.budget, 2)}</span>
            <span class="constraint-chip">成本权重 ${fmtNum(constraints.cost_weight, 2)}</span>
          </div>
          <div class="info-note">系统只给出受约束的决策建议，不直接控制实验设备。执行前必须由研究人员与安全负责人确认；当前候选共 ${(design.candidates || []).length} 个，剔除 ${design.rejected_count ?? 0} 个。</div>`,
      });
      return;
    }
    showToast("暂无该证据节点的详情", "error");
  }

  function openGuide() {
    const libraryCount = state.scenarios.filter((scenario) => !scenario.quick).length;
    openInfoDialog({
      kicker: "演示路线",
      title: "3 分钟演示路线",
      body: `
        <p class="info-lead">一条为演示设计的路线：先给结论，再拆证据，最后落到行动与交付。默认案例已经预置一条“拟合很好、但还需要补证”的真实判断。</p>
        <ol class="guide-steps">
          <li class="guide-step"><div><strong>先讲结论</strong><p>停留在“证据补全”案例，用决策简报说明：拟合好不等于机制成立，所以系统建议先补一次关键证据。</p></div></li>
          <li class="guide-step"><div><strong>拆开论证</strong><p>点击“论证路径”任一节点查看检查口径，重点讲开放集 H_other = 39.8% 与 35% 拒答门槛。</p></div></li>
          <li class="guide-step"><div><strong>验证候选机制</strong><p>在下方“证据与记录 → 候选机制”点击另一行，观察上方曲线、公式与证据分同步变化；再点“查看候选机制”返回。</p></div></li>
          <li class="guide-step"><div><strong>从判断到行动</strong><p>打开“查看候选点”，导出实验计划，并说明系统不直接控制设备、需要人工确认的安全边界。</p></div></li>
          <li class="guide-step"><div><strong>交付与追问</strong><p>生成报告预览并下载 DOCX；用研究助手追问“为什么触发拒答？”或“下一步实验怎么做？”。配置 DeepSeek 后，可直接点“研究解读”下的“继续追问”。</p></div></li>
        </ol>
        <div class="guide-actions">
          <button class="btn btn-primary" id="guideStartBtn" type="button"><span>从案例 01 开始</span><span class="btn-arrow" aria-hidden="true">→</span></button>
          <button class="btn btn-outline" type="button" data-close-dialog>进入工作台</button>
        </div>
        <div class="info-note">切换顶部三个案例，可以用同一套界面展示“建议补证”“证据闭环”“异常复核”三种状态。顶部的“案例库”另外载入 ${libraryCount} 组化学、材料、热电、能源、环境与高分子实验数据，可用于现场切换不同领域。</div>`,
    });
    const startButton = document.getElementById("guideStartBtn");
    if (startButton) {
      startButton.addEventListener("click", () => {
        el.infoDialog.close();
        const first = state.scenarios[0];
        if (first) selectScenario(first.id, { scrollTop: true });
      });
    }
  }

  // ---------------------------------------------------------------------------
  // Data import
  // ---------------------------------------------------------------------------

  function openDataDialog() {
    if (state.loading) return;
    clearImportError();
    el.fileInput.value = "";
    fillImportFromCurrent();
    showDialog(el.dataDialog);
    window.setTimeout(() => el.datasetInput?.focus(), 120);
  }

  function fillImportFromCurrent() {
    clearImportError();
    let text = state.currentSourceText || "";
    if (!text && state.currentDataset?.data?.length) text = datasetToCsv(state.currentDataset.data);
    if (!text && state.scenarios[0]) text = datasetToCsv(datasetForScenario(state.scenarios[0]).data);
    el.datasetInput.value = text;
    el.tempUnitInput.value = "";
    el.convUnitInput.value = "";
    el.fileHint.textContent = state.customMode
      ? state.currentSourceName
        ? `当前数据：${state.currentSourceName} · 可直接编辑后重新分析`
        : "当前为自定义数据 · 可直接编辑后重新分析"
      : "当前为演示场景数据 · 可修改后再运行分析";
  }

  async function readImportFile(file) {
    clearImportError();
    if (!file) return;
    if (file.size > 2 * 1024 * 1024) {
      showImportError("文件超过 2 MB，请精简后重试。");
      return;
    }
    try {
      const text = await file.text();
      if (!text.trim()) {
        showImportError("文件内容为空，请选择包含数据的 CSV / JSON 文件。");
        return;
      }
      el.datasetInput.value = text;
      el.fileHint.textContent = `已载入 ${file.name} · ${(file.size / 1024).toFixed(1)} KB`;
    } catch (error) {
      showImportError("无法读取该文件，请确认它是 UTF-8 文本格式的 CSV / JSON。");
    }
  }

  async function submitImport() {
    clearImportError();
    let parsed;
    try {
      parsed = parseImportText(el.datasetInput.value);
    } catch (error) {
      showImportError(error.message);
      return;
    }
    if (!Array.isArray(parsed.data) || parsed.data.length < 4) {
      showImportError("至少需要 4 行有效数据，每行必须包含温度和转化率。");
      return;
    }
    const override = deepClone(parsed.config || {});
    if (el.tempUnitInput.value) override.temperature_unit = el.tempUnitInput.value;
    if (el.convUnitInput.value) override.conversion_unit = el.convUnitInput.value;
    const config = mergeConfig(DEFAULT_CONFIG, override);
    const dataset = { data: parsed.data, config };
    const inputText = el.datasetInput.value;
    const originalButtonHtml = el.runImportBtn.innerHTML;
    el.runImportBtn.disabled = true;
    el.runImportBtn.classList.add("is-loading");
    el.runImportBtn.innerHTML = `<span class="spinner"></span><span>正在运行五步证据链…</span>`;
    try {
      const recentId = `custom-${Date.now()}`;
      await runAnalysis(dataset, {
        title: "自定义数据 · 临时分析",
        sourceText: inputText,
        sourceName: el.fileHint.textContent.startsWith("已载入") ? el.fileHint.textContent.replace(/^已载入\s*/, "").split(" · ")[0] : "",
        recentId,
      });
      el.dataDialog.close();
      showToast("自定义数据分析完成，原始值已保留", "ok");
    } catch (error) {
      console.error("Import analysis failed:", error);
      showImportError(error.message || "分析失败，请检查数据字段与单位后重试。");
    } finally {
      el.runImportBtn.disabled = false;
      el.runImportBtn.classList.remove("is-loading");
      el.runImportBtn.innerHTML = originalButtonHtml;
    }
  }

  function showImportError(message) {
    if (!el.importError) return;
    el.importError.textContent = message;
    el.importError.hidden = false;
  }

  function clearImportError() {
    if (el.importError) {
      el.importError.hidden = true;
      el.importError.textContent = "";
    }
  }

  function parseImportText(text) {
    const trimmed = String(text || "").trim();
    if (!trimmed) throw new Error("请粘贴或上传 CSV / JSON 数据。");
    let data;
    let config = {};
    if (trimmed.startsWith("[") || trimmed.startsWith("{")) {
      let parsed;
      try {
        parsed = JSON.parse(trimmed);
      } catch (error) {
        throw new Error("JSON 格式无法解析，请检查括号、引号与逗号。");
      }
      if (Array.isArray(parsed)) {
        data = parsed;
      } else if (parsed && Array.isArray(parsed.data)) {
        data = parsed.data;
        config = parsed.config || {};
      } else if (parsed && Array.isArray(parsed.rows)) {
        data = parsed.rows;
        config = parsed.config || {};
      } else {
        throw new Error("JSON 需要是行数组，或包含 data 数组的对象。");
      }
    } else {
      data = parseCsvText(trimmed);
    }
    if (!Array.isArray(data) || !data.length) throw new Error("没有解析到有效数据行。");
    return { data, config };
  }

  function parseCsvText(text) {
    const source = String(text || "").replace(/^\uFEFF/, "");
    const rows = [];
    let row = [];
    let field = "";
    let inQuotes = false;
    for (let index = 0; index < source.length; index += 1) {
      const char = source[index];
      if (inQuotes) {
        if (char === '"') {
          if (source[index + 1] === '"') {
            field += '"';
            index += 1;
          } else {
            inQuotes = false;
          }
        } else {
          field += char;
        }
      } else if (char === '"') {
        inQuotes = true;
      } else if (char === ",") {
        row.push(field);
        field = "";
      } else if (char === "\n") {
        row.push(field);
        rows.push(row);
        row = [];
        field = "";
      } else if (char !== "\r") {
        field += char;
      }
    }
    if (field.length || row.length) {
      row.push(field);
      rows.push(row);
    }
    const nonEmpty = rows.filter((cells) => cells.some((cell) => String(cell).trim() !== ""));
    if (nonEmpty.length < 2) throw new Error("CSV 至少需要一行表头和一行数据。");
    const headers = nonEmpty.shift().map((cell) => String(cell).trim().replace(/^\uFEFF/, ""));
    const numericKeys = new Set([
      "temperature", "temp", "t", "x", "温度",
      "conversion", "response", "yield", "y", "转化率",
      "uncertainty", "error", "sigma", "测量误差",
      "replicate", "repeat", "重复编号",
    ]);
    return nonEmpty.map((cells, rowIndex) => {
      const record = {};
      headers.forEach((header, columnIndex) => {
        if (!header) return;
        const raw = cells[columnIndex] === undefined ? "" : String(cells[columnIndex]).trim();
        if (numericKeys.has(header) && raw !== "" && Number.isFinite(Number(raw))) {
          record[header] = Number(raw);
        } else {
          record[header] = raw;
        }
      });
      if (!Object.keys(record).length) {
        throw new Error(`第 ${rowIndex + 2} 行没有可用字段。`);
      }
      return record;
    }).filter((record) => Object.values(record).some((value) => value !== ""));
  }

  // ---------------------------------------------------------------------------
  // Report
  // ---------------------------------------------------------------------------

  async function openReportDialog() {
    if (!state.result) {
      showToast("请先完成一次分析，再生成报告", "error");
      return;
    }
    if (state.loading) {
      showToast("分析正在进行，请稍候再生成报告", "error");
      return;
    }
    el.reportMetaTitle.textContent = state.currentTitle;
    el.reportPreview.innerHTML = `<div class="report-loading"><i class="spinner"></i><span>正在生成报告预览…</span></div>`;
    showDialog(el.reportDialog);
    const title = "知构引擎科研分析报告";
    try {
      const response = await fetch("/api/report", {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "text/markdown" },
        body: JSON.stringify({
          title,
          result: state.result,
          format: "markdown",
          ...(state.conversationId ? { conversationId: state.conversationId } : {}),
        }),
      });
      if (!response.ok) {
        let message = `报告服务异常（HTTP ${response.status}）`;
        try {
          const payload = await response.json();
          message = payload.error || payload.detail?.error || payload.detail || message;
        } catch (error) {
          // Keep the generic message.
        }
        throw new Error(message);
      }
      const markdown = await response.text();
      state.reportMarkdown = markdown;
      el.reportPreview.innerHTML = renderMarkdown(markdown);
    } catch (error) {
      console.error("Report preview failed:", error);
      state.reportMarkdown = "";
      el.reportPreview.innerHTML = buildLocalReportHtml(state.result);
      showToast("报告服务暂不可用，已切换为本地预览", "error");
    }
  }

  async function downloadReport(format) {
    if (!state.result) {
      showToast("请先完成一次分析，再下载报告", "error");
      return;
    }
    const button = format === "docx" ? el.downloadDocxBtn : el.downloadMarkdownBtn;
    if (!button || button.disabled) return;
    button.disabled = true;
    button.classList.add("is-loading");
    button.setAttribute("aria-busy", "true");
    try {
      const response = await fetch("/api/report", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: "知构引擎科研分析报告",
          result: state.result,
          format,
          ...(state.conversationId ? { conversationId: state.conversationId } : {}),
        }),
      });
      if (!response.ok) {
        let message = `报告生成失败（HTTP ${response.status}）`;
        try {
          const payload = await response.json();
          message = payload.error || payload.detail?.error || payload.detail || message;
        } catch (error) {
          // Keep the generic message.
        }
        throw new Error(message);
      }
      const blob = await response.blob();
      downloadBlob(blob, format === "docx" ? "zhigou-analysis-report.docx" : "zhigou-analysis-report.md");
      showToast(format === "docx" ? "DOCX 报告已开始下载" : "Markdown 报告已开始下载", "ok");
    } catch (error) {
      console.error("Report download failed:", error);
      showToast(error.message || "报告生成失败，请稍后重试", "error");
    } finally {
      button.disabled = false;
      button.classList.remove("is-loading");
      button.removeAttribute("aria-busy");
    }
  }

  function buildLocalReportHtml(result) {
    const summary = result.summary || {};
    const best = result.recommended_model || {};
    const openSet = result.open_set_decision || {};
    const experiment = result.experiment_design?.recommended || {};
    const audit = result.audit || {};
    const anomalies = result.anomalies || [];
    const items = result.hypothesis_ranking?.items || [];
    return [
      "<h1>知构引擎科研分析报告</h1>",
      "<blockquote><p>当前为本地预览。在线报告服务暂不可用，以下内容由当前分析结果直接生成。</p></blockquote>",
      "<h2>一、分析摘要</h2>",
      `<ul><li>样本数：${escapeHtml(String(summary.sample_count ?? (result.rows || []).length))}</li>`,
      `<li>推荐机制：${escapeHtml(best.name || "—")}</li>`,
      `<li>拟合优度：R² ${fmtNum(best.r2, 5)}，RMSE ${fmtNum(best.rmse, 4)}</li>`,
      `<li>异常点：${anomalies.length} 个</li>`,
      `<li>开放集判断：${openSet.abstain ? "建议补证，暂不形成唯一结论" : "可形成暂定结论"}（H_other ${fmtPct(openSet.h_other_probability)}）</li></ul>`,
      "<h2>二、推荐机制与证据</h2>",
      `<p><code>${escapeHtml(best.equation || "—")}</code></p>`,
      `<ul><li>AICc：${fmtNum(best.evidence?.aicc, 3)}</li><li>交叉验证 RMSE：${fmtNum(best.evidence?.cv_rmse, 4)}</li><li>稳定性评分：${fmtNum(best.evidence?.bootstrap?.score, 1)}</li><li>物理约束评分：${fmtNum(best.constraint?.score ?? best.constraint_score, 1)}</li></ul>`,
      "<h2>三、候选机制排行</h2>",
      `<ol>${items.slice(0, 5).map((item) => `<li>${escapeHtml(item.name || item.key)} · 证据分 ${fmtNum(item.evidence_score, 1)} · R² ${fmtNum(item.r2, 4)}</li>`).join("")}</ol>`,
      "<h2>四、异常记录</h2>",
      anomalies.length
        ? `<ul>${anomalies.map((item) => `<li>${formatTemp(item.temperature)}°C · 转化率 ${fmtPct(item.conversion, 2)} · 严重度${severityLabel(item.severity)} · 建议：${escapeHtml(item.action || item.reason || "复核记录")}</li>`).join("")}</ul>`
        : "<p>本次数据未发现需要标记的异常点，原始值仍完整保留。</p>",
      "<h2>五、下一步实验建议</h2>",
      `<ul><li>推荐温度：${formatTemp(experiment.temperature)}°C</li><li>预计转化率：${fmtPct(experiment.predicted_conversion, 2)}</li><li>期望信息增益：${fmtNum(experiment.expected_information_gain, 3)}</li><li>估算成本：${fmtNum(experiment.estimated_cost, 2)}</li><li>实验区域：${escapeHtml(regionLabel(experiment.region))}</li></ul>`,
      "<p><strong>人工确认要求：</strong>系统只提供决策建议，不直接控制实验设备；执行前需研究人员与安全负责人确认。</p>",
      "<h2>六、审计信息</h2>",
      `<ul><li>数据 SHA-256：<code>${escapeHtml(audit.data_sha256 || "—")}</code></li><li>引擎版本：${escapeHtml(audit.engine_version || "—")}</li><li>随机种子：${escapeHtml(String(audit.random_seed ?? "—"))}</li></ul>`,
      "<blockquote><p>本报告用于科研分析辅助，不替代研究者判断。</p></blockquote>",
    ].join("");
  }

  function renderMarkdown(markdown) {
    const lines = String(markdown || "").replace(/\r\n/g, "\n").split("\n");
    const output = [];
    let index = 0;
    const inline = (text) => escapeHtml(text)
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    while (index < lines.length) {
      let line = lines[index];
      if (!line.trim()) {
        index += 1;
        continue;
      }
      if (/^###\s+/.test(line)) {
        output.push(`<h3>${inline(line.replace(/^###\s+/, ""))}</h3>`);
        index += 1;
        continue;
      }
      if (/^##\s+/.test(line)) {
        output.push(`<h2>${inline(line.replace(/^##\s+/, ""))}</h2>`);
        index += 1;
        continue;
      }
      if (/^#\s+/.test(line)) {
        output.push(`<h1>${inline(line.replace(/^#\s+/, ""))}</h1>`);
        index += 1;
        continue;
      }
      if (/^>\s?/.test(line)) {
        const quote = [];
        while (index < lines.length && /^>\s?/.test(lines[index])) {
          quote.push(lines[index].replace(/^>\s?/, ""));
          index += 1;
        }
        output.push(`<blockquote><p>${inline(quote.join(" "))}</p></blockquote>`);
        continue;
      }
      if (isMarkdownTableStart(lines, index)) {
        const header = splitTableRow(lines[index]);
        index += 2;
        const bodyRows = [];
        while (index < lines.length && /^\s*\|/.test(lines[index])) {
          bodyRows.push(splitTableRow(lines[index]));
          index += 1;
        }
        output.push(`<table><thead><tr>${header.map((cell) => `<th>${inline(cell)}</th>`).join("")}</tr></thead><tbody>${bodyRows.map((cells) => `<tr>${cells.map((cell) => `<td>${inline(cell)}</td>`).join("")}</tr>`).join("")}</tbody></table>`);
        continue;
      }
      if (/^\s*[-*]\s+/.test(line)) {
        const items = [];
        while (index < lines.length && /^\s*[-*]\s+/.test(lines[index])) {
          items.push(lines[index].replace(/^\s*[-*]\s+/, ""));
          index += 1;
        }
        output.push(`<ul>${items.map((item) => `<li>${inline(item)}</li>`).join("")}</ul>`);
        continue;
      }
      if (/^\s*\d+\.\s+/.test(line)) {
        const items = [];
        while (index < lines.length && /^\s*\d+\.\s+/.test(lines[index])) {
          items.push(lines[index].replace(/^\s*\d+\.\s+/, ""));
          index += 1;
        }
        output.push(`<ol>${items.map((item) => `<li>${inline(item)}</li>`).join("")}</ol>`);
        continue;
      }
      const paragraph = [line];
      index += 1;
      while (index < lines.length && lines[index].trim() && !/^(#{1,3}\s|>\s?|\s*[-*]\s+|\s*\d+\.\s+)/.test(lines[index]) && !isMarkdownTableStart(lines, index)) {
        paragraph.push(lines[index]);
        index += 1;
      }
      output.push(`<p>${paragraph.map(inline).join("<br>")}</p>`);
    }
    return output.join("\n");
  }

  function isMarkdownTableStart(lines, index) {
    return /^\s*\|.*\|\s*$/.test(lines[index] || "")
      && /^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$/.test(lines[index + 1] || "");
  }

  function splitTableRow(line) {
    return line.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((cell) => cell.trim());
  }

  // ---------------------------------------------------------------------------
  // Assistant drawer
  // ---------------------------------------------------------------------------

  function initializeAssistant() {
    state.assistantMessages = [{
      role: "assistant",
      content: "你好，我是知构研究助手。完成一次分析后，我可以解释拒答依据、拟合公式、物理约束和下一步实验设计。",
      local: true,
    }];
    renderAssistantMessages();
    renderAssistantContext();
  }

  function resetAssistant() {
    state.conversationId = null;
    state.assistantMessages = [{
      role: "assistant",
      content: buildAssistantGreeting(),
      local: true,
    }];
    renderAssistantMessages();
    renderAssistantContext();
  }

  function buildAssistantGreeting() {
    if (!state.result) return "你好，我是知构研究助手。请先完成一次分析。";
    const info = decisionInfo(state.result);
    const best = state.result.recommended_model || {};
    const openSet = state.result.open_set_decision || {};
    return `你好，我是知构研究助手。我已同步「${state.currentTitle}」的完整证据链。\n\n当前判断：**${info.badge}** · 推荐机制「${best.name || "—"}」，H_other = ${fmtPct(openSet.h_other_probability)}。\n\n你可以让我解释拒答原因、当前公式、物理约束，或下一步实验设计。`;
  }

  function renderAssistantContext() {
    if (!el.assistantContext) return;
    el.assistantContext.textContent = state.result
      ? `当前场景 · ${state.currentTitle} · 已同步 5 步证据链`
      : "当前尚未载入证据链";
  }

  function renderAssistantMessages() {
    if (!el.assistantMessages) return;
    if (!state.assistantMessages.length) {
      state.assistantMessages = [{ role: "assistant", content: "请先完成一次分析。" }];
    }
    el.assistantMessages.innerHTML = state.assistantMessages.map((message) => {
      if (message.role === "user") {
        return `<div class="assistant-message user"><div class="assistant-bubble">${renderChatText(message.content)}</div></div>`;
      }
      const pending = message.pending;
      const content = pending ? "正在结合当前证据链作答…" : renderChatText(message.content);
      return `<div class="assistant-message assistant"><span class="assistant-avatar" aria-hidden="true">知</span><div class="assistant-bubble ${pending ? "is-pending" : ""}">${content}</div></div>`;
    }).join("");
    el.assistantMessages.scrollTop = el.assistantMessages.scrollHeight;
  }

  function renderChatText(text) {
    const escaped = escapeHtml(text || "");
    const inline = (value) => value
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    return escaped
      .split(/\n{2,}/)
      .map((block) => {
        const lines = block.split("\n").filter((line) => line.length > 0);
        if (!lines.length) return "";
        if (lines.every((line) => /^\s*[-*]\s+/.test(line))) {
          return `<ul>${lines.map((line) => `<li>${inline(line.replace(/^\s*[-*]\s+/, ""))}</li>`).join("")}</ul>`;
        }
        return `<p>${lines.map((line) => inline(line)).join("<br>")}</p>`;
      })
      .join("");
  }

  function openAssistant() {
    document.body.classList.add("assistant-open");
    updateAssistantOpenState();
    window.setTimeout(() => el.assistantInput?.focus(), 180);
  }

  function closeAssistant() {
    document.body.classList.remove("assistant-open");
    updateAssistantOpenState();
    el.openAssistantBtn?.focus();
  }

  function updateAssistantOpenState() {
    const open = document.body.classList.contains("assistant-open");
    if (el.assistantDrawer) el.assistantDrawer.setAttribute("aria-hidden", open ? "false" : "true");
    if (el.assistantScrim) el.assistantScrim.tabIndex = open ? 0 : -1;
  }

  async function sendAssistant(rawMessage) {
    const message = String(rawMessage || "").trim();
    if (!message) {
      showToast("先输入一个问题", "error");
      return;
    }
    if (!state.result) {
      showToast("请先完成一次分析，再向研究助手提问", "error");
      return;
    }
    if (state.assistantLoading) return;

    const history = state.assistantMessages
      .filter((item) => !item.pending && item.content && !item.local && item.role)
      .slice(-20)
      .map((item) => ({ role: item.role, content: item.content }));

    el.assistantInput.value = "";
    autosizeTextarea(el.assistantInput, 130);
    state.assistantLoading = true;
    state.assistantMessages.push({ role: "user", content: message, local: true });
    state.assistantMessages.push({ role: "assistant", content: "", pending: true });
    renderAssistantMessages();
    updateAssistantControls();

    try {
      const data = await postJson("/api/chat", {
        message,
        dataset: state.currentDataset,
        ...(state.conversationId ? { conversationId: state.conversationId } : {}),
        history,
        plan: "商业演示",
        theme: "light",
      });
      if (data.conversation?.id) state.conversationId = data.conversation.id;
      if (Array.isArray(data.conversation?.messages) && data.conversation.messages.length) {
        state.assistantMessages = data.conversation.messages.map((item) => ({
          role: item.role,
          content: item.content,
          time: item.time,
        }));
      } else if (data.answer) {
        state.assistantMessages = state.assistantMessages.filter((item) => !item.pending);
        state.assistantMessages.push({ role: "assistant", content: String(data.answer) });
      } else {
        throw new Error("助手没有返回有效内容");
      }
      renderAssistantMessages();
    } catch (error) {
      console.error("Assistant request failed:", error);
      state.assistantMessages = state.assistantMessages.filter((item) => !item.pending);
      state.assistantMessages.push({
        role: "assistant",
        content: `抱歉，暂时无法完成这次追问。请稍后重试。\n\n${error.message || ""}`.trim(),
      });
      renderAssistantMessages();
      showToast(error.message || "助手回复失败，请稍后重试", "error");
    } finally {
      state.assistantLoading = false;
      updateAssistantControls();
    }
  }

  function updateAssistantControls() {
    if (el.assistantSendBtn) {
      el.assistantSendBtn.disabled = state.assistantLoading;
      el.assistantSendBtn.textContent = state.assistantLoading ? "发送中" : "发送";
    }
    if (el.assistantInput) el.assistantInput.disabled = state.assistantLoading;
    if (el.assistantPrompts) {
      el.assistantPrompts.querySelectorAll("button").forEach((button) => {
        button.disabled = state.assistantLoading;
      });
    }
  }

  // ---------------------------------------------------------------------------
  // Recent analyses
  // ---------------------------------------------------------------------------

  function recentStorageKey() {
    const userId = state.auth?.user?.id;
    return userId ? `${RECENT_KEY}.${userId}` : RECENT_KEY;
  }

  function loadRecent() {
    try {
      const raw = localStorage.getItem(recentStorageKey());
      const parsed = raw ? JSON.parse(raw) : [];
      state.recent = Array.isArray(parsed)
        ? parsed.filter((item) => item && item.id && item.title).slice(0, 6)
        : [];
    } catch (error) {
      state.recent = [];
    }
  }

  function persistRecent() {
    try {
      const safe = state.recent
        .filter((item) => !item.custom && item.scenarioId)
        .map((item) => ({
          id: item.id,
          scenarioId: item.scenarioId,
          title: item.title,
          meta: item.meta,
          timestamp: item.timestamp,
        }));
      localStorage.setItem(recentStorageKey(), JSON.stringify(safe));
    } catch (error) {
      // localStorage may be unavailable in private or embedded contexts.
    }
  }

  function addRecent(record) {
    state.recent = [record, ...state.recent.filter((item) => item.id !== record.id)].slice(0, 6);
    persistRecent();
    renderRecent();
  }

  function renderRecent() {
    if (!el.recentList) return;
    el.recentList.scrollTop = 0;
    if (!state.recent.length) {
      el.recentList.innerHTML = `<div class="recent-empty">暂无最近分析</div>`;
      if (el.clearRecentBtn) el.clearRecentBtn.hidden = true;
      window.requestAnimationFrame(updateRecentWindow);
      return;
    }
    if (el.clearRecentBtn) el.clearRecentBtn.hidden = false;
    const activeId = state.currentRecentId;
    el.recentList.innerHTML = state.recent.map((record) => {
      const meta = record.meta || "分析记录";
      const time = formatClock(record.timestamp);
      return `
      <button class="recent-item ${record.id === activeId ? "is-current" : ""}" type="button" data-recent-id="${escapeHtml(record.id)}" title="${escapeHtml(`${meta} · ${time}`)}" aria-label="${escapeHtml(`${record.title}，${meta}，${time}`)}">
        <span class="recent-item-dot" aria-hidden="true"></span>
        <strong class="recent-item-title">${escapeHtml(record.title)}</strong>
      </button>`;
    }).join("");
    window.requestAnimationFrame(updateRecentWindow);
  }

  function updateRecentWindow() {
    if (!el.recentList || !el.recentWindow) return;
    const list = el.recentList;
    const scrollable = list.scrollHeight > list.clientHeight + 1;
    el.recentWindow.classList.toggle("is-scrollable", scrollable);
    el.recentWindow.classList.toggle("can-scroll-up", scrollable && list.scrollTop > 2);
    el.recentWindow.classList.toggle(
      "can-scroll-down",
      scrollable && list.scrollTop + list.clientHeight < list.scrollHeight - 2,
    );
  }

  function clearRecent() {
    state.recent = [];
    state.currentRecentId = null;
    try {
      localStorage.removeItem(recentStorageKey());
    } catch (error) {
      // Ignore storage failures.
    }
    renderRecent();
    showToast("演示记录已清空", "ok");
  }

  // ---------------------------------------------------------------------------
  // Navigation, dialogs, toasts, utilities
  // ---------------------------------------------------------------------------

  function openNav() {
    document.body.classList.add("nav-open");
    if (el.sidebarScrim) el.sidebarScrim.tabIndex = 0;
    window.requestAnimationFrame(updateRecentWindow);
  }

  function closeNav() {
    document.body.classList.remove("nav-open");
    if (el.sidebarScrim) el.sidebarScrim.tabIndex = -1;
  }

  function navSectionFor(id) {
    if (SECTION_IDS.includes(id)) return id;
    return SECTION_ALIASES[id] || null;
  }

  function setActiveSection(id) {
    if (!SECTION_IDS.includes(id)) return;
    document.querySelectorAll("[data-section-link]").forEach((link) => {
      const active = link.dataset.sectionLink === id;
      link.classList.toggle("is-active", active);
      if (active) {
        link.setAttribute("aria-current", "location");
      } else {
        link.removeAttribute("aria-current");
      }
    });
  }

  function scrollTargetTop(target) {
    const main = el.mainContent;
    if (!main) return 0;
    const offset =
      Number.parseFloat(window.getComputedStyle(target).scrollMarginTop) ||
      (el.topbar?.offsetHeight || 64) + 20;
    const top =
      main.scrollTop + target.getBoundingClientRect().top - main.getBoundingClientRect().top - offset;
    const maxScroll = Math.max(0, main.scrollHeight - main.clientHeight);
    return Math.max(0, Math.min(Math.round(top), maxScroll));
  }

  function beginNavLock(delay = 900) {
    navLockUntil = window.performance.now() + delay;
    window.clearTimeout(navLockTimer);
    navLockTimer = window.setTimeout(
      () => {
        navLockUntil = 0;
        updateSectionSpy();
      },
      delay + 80,
    );
  }

  function scrollToSection(id) {
    const main = el.mainContent;
    const target = document.getElementById(id);
    if (!main || !target) return;
    const reduced = prefersReducedMotion();
    const navId = navSectionFor(id);
    const top = id === "brief" ? 0 : scrollTargetTop(target);
    if (navId) {
      setActiveSection(navId);
      navPinned = { id: navId, top };
    } else {
      navPinned = null;
    }
    beginNavLock(reduced ? 120 : 900);
    main.scrollTo({ top, behavior: reduced ? "auto" : "smooth" });
  }

  function scrollToTop() {
    const main = el.mainContent;
    if (!main) return;
    const reduced = prefersReducedMotion();
    setActiveSection("brief");
    navPinned = { id: "brief", top: 0 };
    beginNavLock(reduced ? 120 : 900);
    main.scrollTo({ top: 0, behavior: reduced ? "auto" : "smooth" });
    if (window.location.hash) {
      window.history.replaceState(null, "", `${window.location.pathname}${window.location.search}`);
    }
  }

  function prefersReducedMotion() {
    return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }

  function wait(ms) {
    return new Promise((resolve) => window.setTimeout(resolve, ms));
  }

  async function transitionContent(update) {
    if (!el.content || prefersReducedMotion()) {
      update();
      return;
    }
    el.content.classList.add("is-leaving");
    await wait(150);
    try {
      update();
    } finally {
      el.content.classList.remove("is-leaving");
      el.content.classList.add("is-entering");
      window.setTimeout(() => el.content?.classList.remove("is-entering"), 460);
    }
  }

  function scheduleScrollSpy() {
    if (scrollSpyFrame) return;
    scrollSpyFrame = window.requestAnimationFrame(() => {
      scrollSpyFrame = null;
      updateSectionSpy();
    });
  }

  function updateSectionSpy() {
    const main = el.mainContent;
    if (!main) return;
    if (window.performance.now() < navLockUntil) return;
    if (navPinned) {
      if (Math.abs(main.scrollTop - navPinned.top) <= 2) {
        setActiveSection(navPinned.id);
        return;
      }
      navPinned = null;
    }
    const maxScroll = main.scrollHeight - main.clientHeight;
    if (maxScroll <= 1) return;
    if (main.scrollTop >= maxScroll - 6) {
      setActiveSection(SECTION_IDS[SECTION_IDS.length - 1]);
      return;
    }
    const threshold = main.getBoundingClientRect().top + (el.topbar?.offsetHeight || 64) + 86;
    let active = SECTION_IDS[0];
    SECTION_IDS.forEach((id) => {
      const node = document.getElementById(id);
      if (node && node.getBoundingClientRect().top <= threshold) active = id;
    });
    setActiveSection(active);
  }

  function showDialog(dialog) {
    if (!dialog) return;
    document.body.classList.add("dialog-open");
    if (!dialog.open) dialog.showModal();
  }

  function showToast(message, tone = "ok") {
    if (!el.toastRegion) return;
    while (el.toastRegion.children.length >= 3) {
      el.toastRegion.firstElementChild?.remove();
    }
    const toast = document.createElement("div");
    toast.className = `toast ${tone === "error" ? "is-error" : ""}`;
    toast.innerHTML = `<span>${escapeHtml(message)}</span>`;
    el.toastRegion.appendChild(toast);
    window.setTimeout(() => {
      toast.classList.add("is-leaving");
      window.setTimeout(() => toast.remove(), 220);
    }, 3400);
  }

  async function copyText(text, successMessage = "已复制") {
    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(text);
      } else {
        throw new Error("clipboard unavailable");
      }
    } catch (error) {
      const textarea = document.createElement("textarea");
      textarea.value = text;
      textarea.setAttribute("readonly", "");
      textarea.style.position = "fixed";
      textarea.style.left = "-9999px";
      document.body.appendChild(textarea);
      textarea.select();
      try {
        document.execCommand("copy");
      } catch (fallbackError) {
        showToast("当前环境不支持自动复制，请手动选择文本", "error");
        textarea.remove();
        return;
      }
      textarea.remove();
    }
    showToast(successMessage, "ok");
  }

  function autosizeTextarea(node, maxHeight = 160) {
    if (!node) return;
    node.style.height = "auto";
    node.style.height = `${Math.min(node.scrollHeight, maxHeight)}px`;
  }

  async function postJson(url, payload, options = {}) {
    let response;
    try {
      response = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify(payload),
        ...(options.signal ? { signal: options.signal } : {}),
      });
    } catch (error) {
      if (error?.name === "AbortError") throw new Error("请求超时，请稍后重试。");
      throw new Error("无法连接分析服务，请稍后重试。");
    }
    let data = null;
    try {
      data = await response.json();
    } catch (error) {
      data = null;
    }
    if (!response.ok) {
      const detail = data?.detail;
      const message = typeof detail === "string"
        ? detail
        : detail?.error || data?.error || `请求失败（HTTP ${response.status}）`;
      throw new Error(message);
    }
    return data;
  }

  function downloadBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1500);
  }

  function csvCell(value) {
    const text = String(value ?? "");
    return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
  }

  function datasetToCsv(rows) {
    if (!Array.isArray(rows) || !rows.length) return "";
    const preferred = [
      "temperature", "conversion", "temperature_unit", "conversion_unit", "uncertainty", "batch",
      "sample_id", "instrument", "operator", "replicate", "recorded_at", "source",
    ];
    if (rows.every((row) => Array.isArray(row))) {
      return rows.map((row) => row.map(csvCell).join(",")).join("\n");
    }
    const keys = [];
    preferred.forEach((key) => {
      if (rows.some((row) => row && Object.prototype.hasOwnProperty.call(row, key))) keys.push(key);
    });
    rows.forEach((row) => {
      if (!row || typeof row !== "object") return;
      Object.keys(row).forEach((key) => {
        if (!keys.includes(key) && !["raw", "provenance", "features"].includes(key)) keys.push(key);
      });
    });
    if (!keys.length) return "";
    const lines = [keys.map(csvCell).join(",")];
    rows.forEach((row) => {
      lines.push(keys.map((key) => {
        const value = row && typeof row === "object" ? row[key] : "";
        if (value === null || value === undefined) return "";
        if (typeof value === "object") return JSON.stringify(value);
        return csvCell(value);
      }).join(","));
    });
    return lines.join("\n");
  }

  function mergeConfig(base, override) {
    const next = {
      ...deepClone(base || {}),
      ...deepClone(override || {}),
    };
    next.experiment_constraints = {
      ...((base && base.experiment_constraints) || {}),
      ...((override && override.experiment_constraints) || {}),
    };
    return next;
  }

  function deepClone(value) {
    if (value === undefined || value === null) return value;
    try {
      return JSON.parse(JSON.stringify(value));
    } catch (error) {
      return value;
    }
  }

  function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, (char) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    }[char]));
  }

  function clamp(value, min, max) {
    return Math.min(max, Math.max(min, value));
  }

  function fmtNum(value, digits = 2) {
    const number = Number(value);
    if (value === null || value === undefined || value === "" || !Number.isFinite(number)) return "—";
    return number.toFixed(digits);
  }

  function fmtPct(value, digits = 1) {
    const number = Number(value);
    if (value === null || value === undefined || value === "" || !Number.isFinite(number)) return "—";
    return `${(number * 100).toFixed(digits)}%`;
  }

  function fmtSigned(value, digits = 4) {
    const number = Number(value);
    if (value === null || value === undefined || value === "" || !Number.isFinite(number)) return "—";
    return `${number > 0 ? "+" : ""}${number.toFixed(digits)}`;
  }

  function formatTemp(value) {
    const number = Number(value);
    if (value === null || value === undefined || value === "" || !Number.isFinite(number)) return "—";
    const rounded = Math.round(number * 10) / 10;
    return Number.isInteger(rounded) ? String(rounded) : rounded.toFixed(1);
  }

  function formatScore(value, digits = 1) {
    const number = Number(value);
    if (!Number.isFinite(number)) return "—";
    const fixed = number.toFixed(digits);
    return fixed.replace(/\.0+$/, "");
  }

  function formatClock(timestamp) {
    if (!timestamp) return "—";
    try {
      return new Date(timestamp).toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit", hour12: false });
    } catch (error) {
      return "—";
    }
  }
})();
