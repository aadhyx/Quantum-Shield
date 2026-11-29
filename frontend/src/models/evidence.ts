/**
 * Frontend-facing evidence types.
 * The authoritative schema lives in qshield.reporting.evidence.EvidenceReport.
 * These types describe frontend transport state returned by the local Python API.
 */
export type EvidenceClassification =
  | "synthetic-analytic-toy"
  | "simulator"
  | "quantum-hardware"
  | "unknown";

export type EvidenceValidationState =
  | "not-loaded"
  | "json-valid-schema-pending"
  | "schema-valid"
  | "json-invalid";

export interface LocalEvidenceDocument {
  fileName: string;
  loadedAt: string;
  byteLength: number;
  value: unknown;
  sourceText: string;
  classification: EvidenceClassification;
  validationState: EvidenceValidationState;
  schemaValidated: boolean;
  evidenceClass: string;
  notice: string;
}

export interface AdapterCollection<T> {
  records: T[];
  available: boolean;
  source: "prototype" | "local-upload" | "python-api";
  message: string;
}

export interface OverviewSnapshot {
  productVersion: "2.1";
  researchTitle: string;
  team: string;
  backendConnected: boolean;
  backendMessage: string;
  evidenceLoaded: boolean;
  evidenceFileName?: string;
  evidenceClassification: EvidenceClassification;
  evidenceClassLabel: string;
  schemaValidationAvailable: boolean;
  schemaValidated: boolean;
  reportVersion: string | null;
  generatedAt: string | null;
}

export interface WorkloadRecord {
  readonly [key: string]: unknown;
}

export interface CalibrationRecord {
  readonly [key: string]: unknown;
}

export interface RiskRecord {
  readonly [key: string]: unknown;
}

export interface DiagnosticRecord {
  readonly [key: string]: unknown;
}

export interface EvidenceRecord {
  readonly [key: string]: unknown;
}

export const PROTOTYPE_NOTICE =
  "SYNTHETIC DEMONSTRATION DATA — NOT EXPERIMENTAL RESULTS";

export const SCHEMA_LIMITATION_NOTICE =
  "JSON syntax was checked locally, but the canonical Python schema has not validated this document.";
