import type { QShieldDataAdapter } from "./contracts.js";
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

const emptyCollection = <T>(): AdapterCollection<T> => ({
  records: [],
  available: false,
  source: "prototype",
  message: "No research backend is connected. No research records are being supplied by this prototype.",
});

/**
 * Deterministic UI adapter. It deliberately contains no fabricated experiment results.
 * Replace this implementation only after the Python API contract is agreed.
 */
export class MockQShieldAdapter implements QShieldDataAdapter {
  async getOverview(evidence?: LocalEvidenceDocument): Promise<OverviewSnapshot> {
    const base: OverviewSnapshot = {
      productVersion: "2.1",
      researchTitle: "Workload-Aware Selective Verification for Reliability Assessment of Noisy Quantum Circuits",
      team: "Ascendants",
      backendConnected: false,
      backendMessage: "No research backend is connected.",
      evidenceLoaded: Boolean(evidence),
      evidenceClassification: evidence?.classification ?? "unknown",
      evidenceClassLabel: evidence?.evidenceClass ?? "Unknown",
      schemaValidationAvailable: false,
      schemaValidated: false,
      reportVersion: null,
      generatedAt: null,
    };
    return evidence ? { ...base, evidenceFileName: evidence.fileName } : base;
  }

  async getWorkloads(): Promise<AdapterCollection<WorkloadRecord>> {
    return emptyCollection<WorkloadRecord>();
  }
  async getCalibration(): Promise<AdapterCollection<CalibrationRecord>> {
    return emptyCollection<CalibrationRecord>();
  }
  async getRiskAssessments(): Promise<AdapterCollection<RiskRecord>> {
    return emptyCollection<RiskRecord>();
  }
  async getDiagnostics(): Promise<AdapterCollection<DiagnosticRecord>> {
    return emptyCollection<DiagnosticRecord>();
  }
  async getEvidenceReports(): Promise<AdapterCollection<EvidenceRecord>> {
    return emptyCollection<EvidenceRecord>();
  }
}
