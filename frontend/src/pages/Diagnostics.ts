import { renderModulePage } from "./ModulePage.js";
import type { AdapterCollection, DiagnosticRecord } from "../models/evidence.js";

export function renderDiagnostics(data: AdapterCollection<DiagnosticRecord>): string {
  return renderModulePage({
    eyebrow: "SELECTIVE VERIFICATION",
    title: "Diagnostic centre",
    description: "Inspect the evidence behind diagnostic strategies and selective verification decisions.",
    recordsLabel: "Diagnostic records",
    concepts: ["Diagnostic strategy and probe qualification", "Diagnostic evidence and verification outcomes", "Uncertainty associated with observations", "Selective verification policy information"],
    integrityNote: "Diagnostic evidence is not a complete correctness certificate. This frontend cannot launch probes or execute verification workloads.",
    emptyTitle: "No diagnostic evidence available",
    emptyDescription: "The active validated report does not supply diagnostic qualifications, a decision, or diagnostic_result. Experiment execution is not available in this interface.",
    iconName: "diagnostic",
  }, data);
}
