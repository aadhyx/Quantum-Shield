import type { LocalEvidenceAdapter as LocalEvidenceAdapterContract } from "./contracts.js";
import {
  PROTOTYPE_NOTICE,
  SCHEMA_LIMITATION_NOTICE,
  type LocalEvidenceDocument,
} from "../models/evidence.js";

export const MAX_EVIDENCE_FILE_BYTES = 5 * 1024 * 1024;

export class LocalEvidenceAdapter implements LocalEvidenceAdapterContract {
  async parseFile(file: File): Promise<LocalEvidenceDocument> {
    if (!file.name.toLowerCase().endsWith(".json") && file.type !== "application/json") {
      throw new Error("Choose a JSON file (.json). Other file types are not accepted.");
    }
    if (file.size > MAX_EVIDENCE_FILE_BYTES) {
      throw new Error("This file is larger than the 5 MB prototype limit.");
    }
    const text = await file.text();
    let value: unknown;
    try {
      value = JSON.parse(text) as unknown;
    } catch (error) {
      const detail = error instanceof Error ? error.message : "Unknown JSON parsing error.";
      throw new Error(`Invalid JSON: ${detail}`);
    }
    return {
      fileName: file.name,
      loadedAt: new Date().toISOString(),
      byteLength: file.size,
      value,
      sourceText: text,
      classification: "unknown",
      evidenceClass: "Unknown",
      validationState: "json-valid-schema-pending",
      schemaValidated: false,
      notice: SCHEMA_LIMITATION_NOTICE,
    };
  }

  async loadPrototypeFixture(): Promise<LocalEvidenceDocument> {
    const response = await fetch("/fixtures/prototype-demo.json", { cache: "no-store" });
    if (!response.ok) throw new Error("The prototype fixture could not be loaded.");
    const value: unknown = await response.json();
    const text = JSON.stringify(value);
    return {
      fileName: "prototype-demo.json",
      loadedAt: new Date().toISOString(),
      byteLength: new TextEncoder().encode(text).length,
      value,
      sourceText: text,
      classification: "unknown",
      evidenceClass: "Unknown",
      validationState: "json-valid-schema-pending",
      schemaValidated: false,
      notice: `${PROTOTYPE_NOTICE}. This is a UI fixture only; it is not asserted to conform to the Q-SHIELD backend schema.`,
    };
  }
}
