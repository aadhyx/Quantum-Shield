import { escapeHtml, icon, statusPill } from "./ui.js";

export type PageId = "overview" | "workloads" | "calibration" | "risk" | "diagnostics" | "evidence";

export const PAGE_META: Record<PageId, { label: string; title: string; subtitle: string; icon: string }> = {
  overview: { label: "Overview", title: "Overview", subtitle: "A clear view of the research workspace and its evidence state.", icon: "overview" },
  workloads: { label: "Workload mapping", title: "Workload mapping", subtitle: "Characterize workload structure before assessing verification needs.", icon: "workload" },
  calibration: { label: "Calibration intelligence", title: "Calibration intelligence", subtitle: "Inspect calibration context, freshness, uncertainty, and provenance.", icon: "calibration" },
  risk: { label: "Risk intelligence", title: "Risk intelligence", subtitle: "Understand risk estimates and their supporting evidence when available.", icon: "risk" },
  diagnostics: { label: "Diagnostic centre", title: "Diagnostic centre", subtitle: "Review diagnostic strategies, probe qualification, and verification evidence.", icon: "diagnostic" },
  evidence: { label: "Evidence report", title: "Evidence report", subtitle: "Inspect local JSON evidence and its provenance without executing experiments.", icon: "evidence" },
};

const navOrder: PageId[] = ["overview", "workloads", "calibration", "risk", "diagnostics", "evidence"];

export function renderShell(active: PageId, content: string): string {
  const meta = PAGE_META[active];
  const navigation = navOrder.map((id) => {
    const item = PAGE_META[id];
    return `<a class="nav-link ${active === id ? "is-active" : ""}" href="#/${id}" data-route="${id}" ${active === id ? 'aria-current="page"' : ""}>
      <span class="nav-link__icon">${icon(item.icon, 18)}</span><span class="nav-link__label">${escapeHtml(item.label)}</span>${active === id ? '<span class="nav-link__active-mark"></span>' : ""}
    </a>`;
  }).join("");

  return `<div class="app-shell">
    <aside class="sidebar" id="sidebar" aria-label="Main navigation">
      <a class="brand" href="#/overview" data-route="overview" aria-label="Q-SHIELD overview">
        <span class="brand__mark"><svg viewBox="0 0 36 36" width="30" height="30" fill="none" aria-hidden="true"><path d="M18 3.5 29 8v9.1c0 7.2-4.5 12.4-11 15.4C11.5 29.5 7 24.3 7 17.1V8l11-4.5Z" stroke="currentColor" stroke-width="1.5"/><path d="M13 18.2 16.2 21l7-7.2" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg></span>
        <span class="brand__wordmark"><strong>Q-SHIELD</strong><small>RESEARCH SYSTEMS</small></span>
      </a>
      <div class="sidebar__workspace"><span class="sidebar__workspace-label">WORKSPACE</span><span class="workspace-switch"><span class="workspace-switch__dot"></span>Research environment<span class="workspace-switch__chevron">⌄</span></span></div>
      <nav class="sidebar__nav">${navigation}</nav>
      <div class="sidebar__bottom">
        <div class="sidebar-note"><div class="sidebar-note__top">PROTOTYPE ENVIRONMENT</div><p>Research backend is local and not connected.</p>${statusPill("Frontend only", "warning")}</div>
        <div class="sidebar__footer"><span>Q-SHIELD 2.1</span><span>·</span><span>Ascendants</span></div>
      </div>
    </aside>
    <div class="mobile-scrim" id="mobile-scrim"></div>
    <main class="main-area">
      <header class="topbar">
        <div class="topbar__left"><button class="icon-button mobile-menu" id="mobile-menu" aria-label="Open navigation">${icon("menu", 19)}</button><div class="breadcrumb"><span>Q-SHIELD</span>${icon("chevron", 13)}<strong>${escapeHtml(meta.label)}</strong></div></div>
        <div class="topbar__right"><span class="topbar__environment">LOCAL PROTOTYPE</span><span class="connection-state"><span class="connection-state__dot"></span>Backend disconnected</span><span class="topbar__divider"></span><div class="avatar" aria-label="Ascendants team">A</div></div>
      </header>
      <div class="page-container"><div class="page-heading-row"><div><div class="page-overline">RESEARCH WORKSPACE <span> / </span> ${escapeHtml(meta.label.toUpperCase())}</div></div><div class="page-heading-status">${statusPill("Evidence-aware interface", "neutral")}</div></div>${content}<footer class="app-footer"><span>Q-SHIELD 2.1</span><span>Local Python API-backed interface</span><span>Research execution unavailable</span></footer></div>
    </main>
  </div>`;
}
