const emptyCollection = () => ({
    records: [],
    available: false,
    source: "prototype",
    message: "No research backend is connected. No research records are being supplied by this prototype.",
});
/**
 * Deterministic UI adapter. It deliberately contains no fabricated experiment results.
 * Replace this implementation only after the Python API contract is agreed.
 */
export class MockQShieldAdapter {
    async getOverview(evidence) {
        const base = {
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
    async getWorkloads() {
        return emptyCollection();
    }
    async getCalibration() {
        return emptyCollection();
    }
    async getRiskAssessments() {
        return emptyCollection();
    }
    async getDiagnostics() {
        return emptyCollection();
    }
    async getEvidenceReports() {
        return emptyCollection();
    }
}
