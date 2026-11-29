import test from 'node:test';
import assert from 'node:assert/strict';
import { LocalEvidenceAdapter } from '../dist/adapters/LocalEvidenceAdapter.js';
import { MockQShieldAdapter } from '../dist/adapters/MockQShieldAdapter.js';
import { flattenEvidenceToCsv } from '../dist/adapters/export.js';

const localAdapter = new LocalEvidenceAdapter();

 test('accepts syntactically valid JSON but leaves schema validation pending', async () => {
  const file = new File(['{"records":[]}'], 'report.json', { type: 'application/json' });
  const result = await localAdapter.parseFile(file);
  assert.equal(result.validationState, 'json-valid-schema-pending');
  assert.equal(result.schemaValidated, false);
  assert.equal(result.classification, 'unknown');
  assert.equal(result.sourceText, '{"records":[]}');
});

test('rejects malformed JSON with a useful error', async () => {
  const file = new File(['{"records":'], 'broken.json', { type: 'application/json' });
  await assert.rejects(() => localAdapter.parseFile(file), /Invalid JSON:/);
});

test('rejects non-JSON files', async () => {
  const file = new File(['hello'], 'notes.txt', { type: 'text/plain' });
  await assert.rejects(() => localAdapter.parseFile(file), /Choose a JSON file/);
});

test('rejects files larger than the 5 MB limit', async () => {
  const file = new File([new Uint8Array(5 * 1024 * 1024 + 1)], 'large.json', { type: 'application/json' });
  await assert.rejects(() => localAdapter.parseFile(file), /larger than the 5 MB/);
});

test('mock adapter never fabricates research records or backend connectivity', async () => {
  const adapter = new MockQShieldAdapter();
  const overview = await adapter.getOverview();
  const workloads = await adapter.getWorkloads();
  const risk = await adapter.getRiskAssessments();
  assert.equal(overview.backendConnected, false);
  assert.equal(overview.evidenceLoaded, false);
  assert.equal(overview.evidenceClassification, 'unknown');
  assert.deepEqual(workloads.records, []);
  assert.deepEqual(risk.records, []);
});

test('CSV flattens nested values and escapes commas and quotes', () => {
  const csv = flattenEvidenceToCsv({ source: 'device, A', nested: { note: 'a "quoted" value' }, items: [2, 3] });
  assert.match(csv, /"source","device, A"/);
  assert.match(csv, /"nested.note","a ""quoted"" value"/);
  assert.match(csv, /"items\[0\]","2"/);
});
