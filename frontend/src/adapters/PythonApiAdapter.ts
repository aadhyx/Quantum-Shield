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

const API = "/api/v1";
const MAX_FILE_BYTES = 5 * 1024 * 1024;

type ApiCurrentEvidence = {
  available: boolean;
  schema_validated: boolean;
  file_name: string | null;
  loaded_at: string | null;
  report: Record<string, unknown> | null;
};

type ApiCollection<T> = {
  records: T[];
  available: boolean;
  source: "python-api";
  message: string;
};

function classFromEvidenceClass(value: unknown): LocalEvidenceDocument["classification"] {
  if (typeof value !== "string") return "unknown";
  const normalized = value.trim().toLowerCase();
  if (normalized === "synthetic_analytic_monte_carlo_toy_model") return "synthetic-analytic-toy";
  if (["simulator", "synthetic_simulator", "synthetic_simulation"].includes(normalized)) return "simulator";
  if (["measured_hardware", "quantum_hardware"].includes(normalized)) return "quantum-hardware";
  return "unknown";
}

function asDocument(current: ApiCurrentEvidence, fallbackText?: string): LocalEvidenceDocument | undefined {
  if (!current.available || !current.report) return undefined;
  const value = current.report;
  const sourceText = fallbackText ?? JSON.stringify(value, null, 2);
  const evidenceClass = typeof value.evidence_class === "string" ? value.evidence_class : "Unknown";
  return {
    fileName: current.file_name ?? "evidence-report.json",
    loadedAt: current.loaded_at ?? new Date().toISOString(),
    byteLength: new TextEncoder().encode(sourceText).length,
    value,
    sourceText,
    classification: classFromEvidenceClass(evidenceClass),
    evidenceClass,
    validationState: "schema-valid",
    schemaValidated: current.schema_validated === true,
    notice: "Validated by the canonical Python EvidenceReport model. The report remains subject to its stated provenance and caveats.",
  };
}

async function responseError(response: Response): Promise<Error> {
  let detail = `Q-SHIELD API returned HTTP ${response.status}.`;
  try {
    const payload = await response.json() as { error?: { message?: string } };
    if (payload.error?.message) detail = payload.error.message;
  } catch {
    // Keep the status-based message if the response is not JSON.
  }
  return new Error(detail);
}

export class PythonApiAdapter implements QShieldDataAdapter {
  private async json<T>(path: string, init?: RequestInit): Promise<T> {
    const response = await fetch(`${API}${path}`, {
      cache: "no-store",
      ...init,
      headers: {
        ...(init?.headers ?? {}),
      },
    });
    if (!response.ok) throw await responseError(response);
    return await response.json() as T;
  }

  async getCurrentEvidence(): Promise<LocalEvidenceDocument | undefined> {
    const current = await this.json<ApiCurrentEvidence>("/evidence/current");
    return asDocument(current);
  }

  async getOverview(): Promise<OverviewSnapshot> {
    try {
      const overview = await this.json<{
        backend_connected: boolean;
        evidence_loaded: boolean;
        file_name: string | null;
        evidence_class: string | null;
        schema_validated: boolean;
        report_version: string | null;
        generated_at: string | null;
      }>("/overview");
      return {
        productVersion: "2.1",
        researchTitle: "Workload-Aware Selective Verification for Reliability Assessment of Noisy Quantum Circuits",
        team: "Ascendants",
        backendConnected: overview.backend_connected === true,
        backendMessage: "Connected to the local Q-SHIELD Python evidence service.",
        evidenceLoaded: overview.evidence_loaded === true,
        ...(overview.file_name ? { evidenceFileName: overview.file_name } : {}),
        evidenceClassification: classFromEvidenceClass(overview.evidence_class),
        evidenceClassLabel: overview.evidence_class ?? "Unknown",
        schemaValidationAvailable: true,
        schemaValidated: overview.schema_validated === true,
        reportVersion: overview.report_version,
        generatedAt: overview.generated_at,
      };
    } catch (error) {
      return {
        productVersion: "2.1",
        researchTitle: "Workload-Aware Selective Verification for Reliability Assessment of Noisy Quantum Circuits",
        team: "Ascendants",
        backendConnected: false,
        backendMessage: error instanceof Error ? error.message : "The local Python API is unavailable.",
        evidenceLoaded: false,
        evidenceClassification: "unknown",
        evidenceClassLabel: "Unknown",
        schemaValidationAvailable: false,
        schemaValidated: false,
        reportVersion: null,
        generatedAt: null,
      };
    }
  }

  private async collection<T>(path: string): Promise<AdapterCollection<T>> {
    try {
      const result = await this.json<ApiCollection<T>>(path);
      return {
        records: Array.isArray(result.records) ? result.records : [],
        available: result.available === true,
        source: "python-api",
        message: result.message,
      };
    } catch (error) {
      return {
        records: [],
        available: false,
        source: "python-api",
        message: error instanceof Error ? error.message : "The local Python API is unavailable.",
      };
    }
  }

  getWorkloads(): Promise<AdapterCollection<WorkloadRecord>> {
    return this.collection("/workloads");
  }
  getCalibration(): Promise<AdapterCollection<CalibrationRecord>> {
    return this.collection("/calibrations");
  }
  getRiskAssessments(): Promise<AdapterCollection<RiskRecord>> {
    return this.collection("/risk-assessments");
  }
  getDiagnostics(): Promise<AdapterCollection<DiagnosticRecord>> {
    return this.collection("/diagnostics");
  }
  getEvidenceReports(): Promise<AdapterCollection<EvidenceRecord>> {
    return this.collection("/evidence-reports");
  }

  async uploadEvidence(file: File): Promise<LocalEvidenceDocument> {
    if (!file.name.toLowerCase().endsWith(".json") && file.type !== "application/json") {
      throw new Error("Choose a JSON file (.json). Other file types are not accepted.");
    }
    if (file.size > MAX_FILE_BYTES) throw new Error("This file is larger than the 5 MB limit.");
    const sourceText = await file.text();
    try {
      JSON.parse(sourceText) as unknown;
    } catch (error) {
      const detail = error instanceof Error ? error.message : "Unknown JSON parsing error.";
      throw new Error(`Invalid JSON: ${detail}`);
    }
    const current = await this.json<ApiCurrentEvidence>("/evidence/current", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-QShield-Filename": encodeURIComponent(file.name),
      },
      body: sourceText,
    });
    const document = asDocument(current, sourceText);
    if (!document || !document.schemaValidated) throw new Error("The Python API did not confirm schema validation.");
    return document;
  }

  async loadBundledSample(): Promise<LocalEvidenceDocument> {
    const current = await this.json<ApiCurrentEvidence>("/evidence/sample", { method: "POST" });
    const document = asDocument(current);
    if (!document || !document.schemaValidated) throw new Error("The bundled sample did not pass schema validation.");
    return document;
  }

  async exportCurrent(format: "json" | "csv"): Promise<void> {
    const response = await fetch(`${API}/evidence/current/export.${format}`, { cache: "no-store" });
    if (!response.ok) throw await responseError(response);
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = format === "json" ? "qshield_evidence_report.json" : "qshield_evidence_report.csv";
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
  }
}
