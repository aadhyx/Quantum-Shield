import test from 'node:test';
import assert from 'node:assert/strict';
import { PythonApiAdapter } from '../dist/adapters/PythonApiAdapter.js';

const originalFetch = globalThis.fetch;

test('Python API adapter maps canonical backend overview without inventing records', async () => {
  globalThis.fetch = async (url) => {
    assert.equal(url, '/api/v1/overview');
    return new Response(JSON.stringify({
      backend_connected: true,
      evidence_loaded: true,
      file_name: 'report.json',
      evidence_class: 'SYNTHETIC_ANALYTIC_MONTE_CARLO_TOY_MODEL',
      schema_validated: true,
      report_version: '1.0.0',
      generated_at: '2026-11-29T12:00:00+00:00',
    }), { status: 200, headers: { 'Content-Type': 'application/json' } });
  };
  try {
    const overview = await new PythonApiAdapter().getOverview();
    assert.equal(overview.backendConnected, true);
    assert.equal(overview.evidenceLoaded, true);
    assert.equal(overview.evidenceClassification, 'synthetic-analytic-toy');
    assert.equal(overview.schemaValidated, true);
    assert.equal(overview.evidenceClassLabel, 'SYNTHETIC_ANALYTIC_MONTE_CARLO_TOY_MODEL');
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test('Python API adapter recognizes backend simulator evidence labels case-insensitively', async () => {
  globalThis.fetch = async () => new Response(JSON.stringify({
    backend_connected: true,
    evidence_loaded: true,
    file_name: 'simulator.json',
    evidence_class: 'synthetic_simulator',
    schema_validated: true,
    report_version: '1.0.0',
    generated_at: '2026-11-29T12:00:00+00:00',
  }), { status: 200, headers: { 'Content-Type': 'application/json' } });
  try {
    const overview = await new PythonApiAdapter().getOverview();
    assert.equal(overview.evidenceClassification, 'simulator');
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test('Python API adapter uploads JSON to localhost API and requires canonical schema validation', async () => {
  const source = '{"evidence_class":"SYNTHETIC_ANALYTIC_MONTE_CARLO_TOY_MODEL"}';
  globalThis.fetch = async (url, init) => {
    assert.equal(url, '/api/v1/evidence/current');
    assert.equal(init.method, 'POST');
    assert.equal(init.headers['Content-Type'], 'application/json');
    assert.equal(init.headers['X-QShield-Filename'], 'valid-report.json');
    assert.equal(init.body, source);
    return new Response(JSON.stringify({
      available: true,
      schema_validated: true,
      file_name: 'valid-report.json',
      loaded_at: '2026-11-29T12:00:00+00:00',
      report: { evidence_class: 'SYNTHETIC_ANALYTIC_MONTE_CARLO_TOY_MODEL' },
    }), { status: 200, headers: { 'Content-Type': 'application/json' } });
  };
  try {
    const doc = await new PythonApiAdapter().uploadEvidence(
      new File([source], 'valid-report.json', { type: 'application/json' }),
    );
    assert.equal(doc.schemaValidated, true);
    assert.equal(doc.validationState, 'schema-valid');
    assert.equal(doc.classification, 'synthetic-analytic-toy');
    assert.equal(doc.fileName, 'valid-report.json');
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test('Python API adapter reports schema errors and backend disconnects clearly', async () => {
  globalThis.fetch = async () => new Response(JSON.stringify({
    error: { code: 'SCHEMA_VALIDATION_FAILED', message: 'EvidenceReport missing generated_at.' },
  }), { status: 422, headers: { 'Content-Type': 'application/json' } });
  try {
    await assert.rejects(
      () => new PythonApiAdapter().uploadEvidence(new File(['{}'], 'bad.json', { type: 'application/json' })),
      /EvidenceReport missing generated_at/,
    );
  } finally {
    globalThis.fetch = originalFetch;
  }

  globalThis.fetch = async () => { throw new Error('Connection refused'); };
  try {
    const overview = await new PythonApiAdapter().getOverview();
    assert.equal(overview.backendConnected, false);
    assert.match(overview.backendMessage, /Connection refused/);
  } finally {
    globalThis.fetch = originalFetch;
  }
});
