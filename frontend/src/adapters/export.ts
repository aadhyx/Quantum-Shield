import type { LocalEvidenceDocument } from "../models/evidence.js";

function csvCell(value: string): string {
  return `"${value.replaceAll('"', '""')}"`;
}

function flatten(value: unknown, prefix = "", rows: Array<[string, string]> = []): Array<[string, string]> {
  if (Array.isArray(value)) {
    if (value.length === 0) rows.push([prefix || "$", "[]"]);
    value.forEach((item, index) => flatten(item, prefix ? `${prefix}[${index}]` : `[${index}]`, rows));
    return rows;
  }
  if (value !== null && typeof value === "object") {
    const entries = Object.entries(value as Record<string, unknown>);
    if (entries.length === 0) rows.push([prefix || "$", "{}"]);
    entries.forEach(([key, item]) => flatten(item, prefix ? `${prefix}.${key}` : key, rows));
    return rows;
  }
  const printable = value === null ? "null" : typeof value === "string" ? value : String(value);
  rows.push([prefix || "$", printable]);
  return rows;
}

export function flattenEvidenceToCsv(value: unknown): string {
  const rows = flatten(value);
  return ["path,value", ...rows.map(([path, item]) => `${csvCell(path)},${csvCell(item)}`)].join("\r\n");
}

export function downloadText(fileName: string, text: string, mimeType: string): void {
  const blob = new Blob([text], { type: `${mimeType};charset=utf-8` });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = fileName;
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

export function exportEvidenceJson(document: LocalEvidenceDocument): void {
  downloadText(document.fileName.replace(/\.json$/i, "") + ".json", document.sourceText, "application/json");
}

export function exportEvidenceCsv(document: LocalEvidenceDocument): void {
  const fileBase = document.fileName.replace(/\.json$/i, "");
  downloadText(`${fileBase}-inspection.csv`, flattenEvidenceToCsv(document.value), "text/csv");
}
