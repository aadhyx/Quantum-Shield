import type {
  AdapterCollection,
  CalibrationRecord,
  DiagnosticRecord,
  EvidenceRecord,
  LocalEvidenceDocument,
  OverviewSnapshot,
  RiskRecord,
  WorkloadRecord,
} from "../models/evidence.js";

/** UI contract. Page components depend on this interface, never on an implementation. */
export interface QShieldDataAdapter {
  getOverview(evidence?: LocalEvidenceDocument): Promise<OverviewSnapshot>;
  getWorkloads(): Promise<AdapterCollection<WorkloadRecord>>;
  getCalibration(): Promise<AdapterCollection<CalibrationRecord>>;
  getRiskAssessments(): Promise<AdapterCollection<RiskRecord>>;
  getDiagnostics(): Promise<AdapterCollection<DiagnosticRecord>>;
  getEvidenceReports(): Promise<AdapterCollection<EvidenceRecord>>;
}

/** Local file operations are intentionally separate from research-data retrieval. */
export interface LocalEvidenceAdapter {
  parseFile(file: File): Promise<LocalEvidenceDocument>;
  loadPrototypeFixture(): Promise<LocalEvidenceDocument>;
}
