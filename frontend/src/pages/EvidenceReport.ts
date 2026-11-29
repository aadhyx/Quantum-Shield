import { escapeHtml, emptyState, icon, pageIntro, statusPill } from "../components/ui.js";
import type { LocalEvidenceDocument } from "../models/evidence.js";

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function jsonPreview(value: unknown): string {
  return escapeHtml(JSON.stringify(value, null, 2) ?? "null");
}

function topLevelShape(value: unknown): string {
  if (value === null) return "JSON null";
  if (Array.isArray(value)) return `JSON array · ${value.length} item${value.length === 1 ? "" : "s"}`;
  if (typeof value === "object") return `JSON object · ${Object.keys(value as Record<string, unknown>).length} top-level keys`;
  return `JSON ${typeof value}`;
}

export function renderEvidenceReport(document?: LocalEvidenceDocument, errorMessage?: string, loading = false): string {
  const uploadIcon = icon("upload", 22);
  const loadingPanel = loading ? `<div class="loading-banner" role="status" aria-live="polite">${icon("info", 16)} Validating the selected report with the local Python service…</div>` : "";
  const validationLabel = document?.schemaValidated ? "Schema validated" : "JSON parsed · schema pending";
  const documentPanel = document ? `
    <section class="content-panel evidence-inspection">
      <div class="content-panel__header"><div><div class="eyebrow">PYTHON-VALIDATED REPORT</div><h2>Evidence document</h2></div>${statusPill(validationLabel, document.schemaValidated ? "success" : "warning")}</div>
      <div class="document-meta-grid">
        <div class="document-meta"><span>File</span><strong>${escapeHtml(document.fileName)}</strong></div>
        <div class="document-meta"><span>Size</span><strong>${formatBytes(document.byteLength)}</strong></div>
        <div class="document-meta"><span>Structure</span><strong>${escapeHtml(topLevelShape(document.value))}</strong></div>
        <div class="document-meta"><span>Evidence class</span><strong>${escapeHtml(document.evidenceClass)}</strong></div>
      </div>
      <div class="schema-notice">${icon("alert", 17)}<div><strong>${document.schemaValidated ? "Canonical schema validation passed" : "JSON syntax valid · schema not validated"}</strong><p>${escapeHtml(document.notice)}</p></div></div>
      <div class="content-panel__header json-header"><div><div class="eyebrow">RAW DOCUMENT</div><h2>JSON inspection</h2></div><span class="section-caption">Read-only preview</span></div>
      <details class="json-viewer" open><summary><span>${icon("file", 15)} Parsed JSON</span><span class="json-viewer__summary-hint">Expand / collapse</span></summary><pre><code>${jsonPreview(document.value)}</code></pre></details>
      <div class="export-row"><div><strong>Export validated evidence</strong><span>Downloads the canonical EvidenceReport JSON or the backend-generated key/value CSV.</span></div><div class="export-actions"><button class="button button--secondary" data-action="export-json">${icon("download", 15)} Export JSON</button><button class="button button--secondary" data-action="export-csv">${icon("download", 15)} Export CSV</button></div></div>
    </section>` : `
    <section class="content-panel evidence-empty-panel">${emptyState("No evidence document loaded", "Choose a JSON report to validate through the local Python API. No cloud or remote service is involved.", "evidence")}</section>`;

  return `${pageIntro("EVIDENCE & PROVENANCE", "Evidence report", "A validated inspection surface for backend-owned evidence reports, with explicit provenance and research-integrity boundaries.")}
    <section class="upload-panel" id="upload-dropzone">
      <div class="upload-panel__top"><div><div class="eyebrow">LOCAL PYTHON VALIDATION</div><h2>Validate an evidence report.</h2><p>The selected JSON is sent to the local Q-SHIELD Python service and checked against the canonical EvidenceReport model.</p></div><div class="upload-panel__badge">${icon("file", 17)} JSON ONLY</div></div>
      <div class="dropzone" id="dropzone" tabindex="0" role="button" aria-label="Choose a JSON evidence file or drop one here"><div class="dropzone__icon">${uploadIcon}</div><div class="dropzone__title">Drop a JSON file here</div><div class="dropzone__subtitle">or <button class="inline-button" id="choose-file">browse files</button> on your device</div><div class="dropzone__limit">Maximum file size: 5 MB · Sent to localhost only · Held in memory</div><input type="file" id="evidence-file" accept=".json,application/json" hidden /></div>
      <div class="upload-panel__footer"><span>${icon("info", 15)} The local Python service validates the full EvidenceReport schema before displaying the report.</span><button class="button button--quiet" data-action="load-sample">Load bundled analytic-toy report ${icon("chevron", 14)}</button></div>
      ${errorMessage ? `<div class="inline-error" role="alert">${icon("alert", 16)}${escapeHtml(errorMessage)}</div>` : ""}
    </section>
    ${loadingPanel}
    ${documentPanel}
    <section class="content-panel provenance-panel"><div class="content-panel__header"><div><div class="eyebrow">CLASSIFICATION POLICY</div><h2>Evidence provenance</h2></div>${statusPill("Conservative classification", "neutral")}</div><div class="provenance-grid"><div><span class="provenance-marker provenance-marker--synthetic"></span><div><strong>Synthetic analytic-toy evidence</strong><p>Must be explicitly identified by trusted report metadata.</p></div></div><div><span class="provenance-marker provenance-marker--simulator"></span><div><strong>Simulator results</strong><p>Must be explicitly identified by trusted report metadata.</p></div></div><div><span class="provenance-marker provenance-marker--hardware"></span><div><strong>Quantum hardware measurements</strong><p>Must be explicitly identified by trusted report metadata.</p></div></div></div><p class="provenance-footnote">The displayed class is taken from the validated report’s explicit <strong>evidence_class</strong> field. Unrecognized class values remain <strong>Unknown</strong>; per-section provenance stays visible in the report.</p></section>`;
}
