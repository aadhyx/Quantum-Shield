import test from 'node:test';
import assert from 'node:assert/strict';
import { MockQShieldAdapter } from '../dist/adapters/MockQShieldAdapter.js';
import { renderOverview } from '../dist/pages/Overview.js';
import { renderWorkloadMapping } from '../dist/pages/WorkloadMapping.js';
import { renderCalibration } from '../dist/pages/Calibration.js';
import { renderRiskIntelligence } from '../dist/pages/RiskIntelligence.js';
import { renderDiagnostics } from '../dist/pages/Diagnostics.js';
import { renderEvidenceReport } from '../dist/pages/EvidenceReport.js';

 test('all six page renderers produce their intended section headings', async () => {
  const adapter = new MockQShieldAdapter();
  const overview = renderOverview(await adapter.getOverview());
  const workloads = renderWorkloadMapping(await adapter.getWorkloads());
  const calibration = renderCalibration(await adapter.getCalibration());
  const risk = renderRiskIntelligence(await adapter.getRiskAssessments());
  const diagnostics = renderDiagnostics(await adapter.getDiagnostics());
  const evidence = renderEvidenceReport();
  assert.match(overview, /Workspace status/);
  assert.match(workloads, /Workload mapping/);
  assert.match(calibration, /Calibration intelligence/);
  assert.match(risk, /Risk intelligence/);
  assert.match(diagnostics, /Diagnostic centre/);
  assert.match(evidence, /Evidence report/);
});

test('evidence page does not render fabricated risk metrics or hardware readings', () => {
  const html = renderEvidenceReport();
  assert.match(html, /No evidence document loaded/);
  assert.match(html, /CLASSIFICATION POLICY/);
  assert.doesNotMatch(html, /99\.9%|fidelity score|qubits online/i);
});

test('JSON inspection escapes untrusted uploaded text', () => {
  const document = {
    fileName: 'sample.json', loadedAt: new Date().toISOString(), byteLength: 25,
    value: { comment: '<script>alert(1)</script>' }, sourceText: '{"comment":"<script>alert(1)</script>"}',
    classification: 'unknown', evidenceClass: 'Unknown', validationState: 'json-valid-schema-pending', schemaValidated: false,
    notice: 'Schema check pending.'
  };
  const html = renderEvidenceReport(document);
  assert.match(html, /&lt;script&gt;/);
  assert.doesNotMatch(html, /<script>alert/);
});
