import { renderModulePage } from "./ModulePage.js";
import type { AdapterCollection, RiskRecord } from "../models/evidence.js";

export function renderRiskIntelligence(data: AdapterCollection<RiskRecord>): string {
  return renderModulePage({
    eyebrow: "WORKLOAD-AWARE ASSESSMENT",
    title: "Risk intelligence",
    description: "Review risk estimates only alongside their model context, uncertainty, and supporting evidence.",
    recordsLabel: "Risk assessments",
    concepts: ["Risk score and ranking, where reported", "Feature contributions and uncertainty dimensions", "Model identity and version information", "Evidence coverage and provenance"],
    integrityNote: "A risk estimate is an assessment signal, not a diagnosis and not proof that a circuit execution has failed.",
    emptyTitle: "No risk assessments available",
    emptyDescription: "The active validated report does not supply risk_assessment. No scores, rankings, or feature contributions are fabricated by this frontend.",
    iconName: "risk",
  }, data);
}
