import { emptyState, escapeHtml, icon, pageIntro, statusPill } from "../components/ui.js";
import type { AdapterCollection } from "../models/evidence.js";

interface ModulePageConfig {
  eyebrow: string;
  title: string;
  description: string;
  recordsLabel: string;
  concepts: string[];
  integrityNote: string;
  emptyTitle: string;
  emptyDescription: string;
  iconName: string;
}

export function renderModulePage<T>(config: ModulePageConfig, collection: AdapterCollection<T>): string {
  const recordsCount = collection.records.length;
  const summary = recordsCount > 0
    ? `<div class="record-list">${collection.records.map((record, index) => `<article class="record-row"><span class="record-row__index">${String(index + 1).padStart(2, "0")}</span><code>${escapeHtml(JSON.stringify(record))}</code></article>`).join("")}</div>`
    : emptyState(config.emptyTitle, config.emptyDescription, config.iconName);

  return `${pageIntro(config.eyebrow, config.title, config.description)}
    <section class="module-summary-panel">
      <div class="module-summary-panel__heading"><div><div class="eyebrow">${escapeHtml(config.recordsLabel)}</div><h2>Evidence availability</h2></div>${statusPill(collection.available ? "Source available" : "No data source", collection.available ? "success" : "warning")}</div>
      <div class="module-summary-panel__body"><div class="module-summary-panel__count">${recordsCount.toLocaleString("en-US")}</div><div class="module-summary-panel__copy"><strong>${recordsCount === 1 ? "record" : "records"} available to this view</strong><span>${escapeHtml(collection.message)}</span></div></div>
    </section>
    <section class="content-panel"><div class="content-panel__header"><div><div class="eyebrow">EXPECTED INFORMATION</div><h2>What this section will present</h2></div><span class="section-caption">Based on the research brief</span></div><div class="concept-list">${config.concepts.map((concept, index) => `<div class="concept-item"><span class="concept-item__number">0${index + 1}</span><span>${escapeHtml(concept)}</span><span class="concept-item__state">Awaiting evidence</span></div>`).join("")}</div></section>
    <section class="content-panel content-panel--flat"><div class="content-panel__header"><div><div class="eyebrow">AVAILABLE RECORDS</div><h2>${escapeHtml(config.recordsLabel)}</h2></div><span class="section-caption">Adapter source: ${escapeHtml(collection.source)}</span></div>${summary}</section>
    <div class="notice-strip">${icon("info", 17)}<p>${escapeHtml(config.integrityNote)}</p></div>`;
}
