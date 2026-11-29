import { renderModulePage } from "./ModulePage.js";
import type { AdapterCollection, CalibrationRecord } from "../models/evidence.js";

export function renderCalibration(data: AdapterCollection<CalibrationRecord>): string {
  return renderModulePage({
    eyebrow: "DEVICE CONTEXT",
    title: "Calibration intelligence",
    description: "Inspect calibration observations and their freshness, uncertainty, and provenance in relation to a workload.",
    recordsLabel: "Calibration observations",
    concepts: ["Calibration properties and timestamps", "Historical calibration observations", "Freshness and forecast information", "Forecast uncertainty and evidence provenance"],
    integrityNote: "Calibration forecasts describe calibration context. They do not establish circuit correctness or guarantee execution outcomes.",
    emptyTitle: "No calibration observations available",
    emptyDescription: "The active validated report does not supply calibration_evidence. No calibration forecast or hardware state is simulated here.",
    iconName: "calibration",
  }, data);
}
