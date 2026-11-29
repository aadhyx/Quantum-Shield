import { renderModulePage } from "./ModulePage.js";
import type { AdapterCollection, WorkloadRecord } from "../models/evidence.js";

export function renderWorkloadMapping(data: AdapterCollection<WorkloadRecord>): string {
  return renderModulePage({
    eyebrow: "WORKLOAD CHARACTERIZATION",
    title: "Workload mapping",
    description: "Understand the structure and exposure of each quantum workload before interpreting verification evidence.",
    recordsLabel: "Workload records",
    concepts: ["Circuit characteristics and identifiers", "Gate composition and circuit depth", "Workload families and mapping information", "Workload exposure features"],
    integrityNote: "Only fields supplied by the research evidence will be displayed. Workload-derived features are not inferred by this frontend.",
    emptyTitle: "No workload evidence available",
    emptyDescription: "The active validated report does not supply a workload_record. No circuit characteristics are inferred by the frontend.",
    iconName: "workload",
  }, data);
}
