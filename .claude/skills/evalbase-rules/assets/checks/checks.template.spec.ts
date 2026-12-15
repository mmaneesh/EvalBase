// Template: deterministic checks that write scorecard rows (Playwright-style runner).
// Copy into your repo. Replace runSystem with a call to the system under test.
//
// Rows are replaced per failure mode. Each load of this file starts a new run (RUN_ID) and rewrites
// run.json, and every row carries that run_id. A filtered run therefore changes the run_id and the
// old rows of the other modes make the scorecard refuse: rerun the full suite for a gate decision.
// Set EVALBASE_RUN_ID to pin the id and EVALBASE_SYSTEM_VERSION to record what you ran.
// Delete results.jsonl when you rename or remove a check.
import { test, expect } from '@playwright/test';
import { createHash } from 'crypto';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'fs';
import { join } from 'path';

type Rec = { id: string; input: unknown; split?: string; source?: string; expected?: unknown };
type Row = { run_id: string; case_id: string; failure_mode_id: string; passed: boolean };
// A check returns true (pass), false (fail) or null (not applicable to this record: no row).
type Check = (r: Rec, output: string) => boolean | null;

// Folder holding dataset.split.jsonl and results.jsonl; defaults to where the runner is started.
const WORKDIR = process.env.EVALBASE_WORKDIR ?? '.';
const DATASET = join(WORKDIR, 'dataset.split.jsonl');
const RESULTS = join(WORKDIR, 'results.jsonl');

// Pure code checks have nothing to train, so all splits are scored. Restrict to ['test']
// when a judge or prompt was tuned on train/dev.
const SCORED_SPLITS = ['train', 'dev', 'test'];

const datasetBytes = existsSync(DATASET) ? readFileSync(DATASET) : null;
const sha = datasetBytes ? createHash('sha256').update(datasetBytes).digest('hex') : 'missing';
const startedAt = new Date();
const RUN_ID =
  process.env.EVALBASE_RUN_ID ?? `${startedAt.toISOString().replace(/[-:.]/g, '')}-${sha.slice(0, 8)}`;

async function runSystem(_record: Rec): Promise<string> {
  throw new Error('wire this to the system under test');
}

// record id -> output, so runSystem runs once and every check scores the same output
const outputs = new Map<string, Promise<string>>();
function outputFor(record: Rec): Promise<string> {
  if (!outputs.has(record.id)) outputs.set(record.id, runSystem(record));
  return outputs.get(record.id)!;
}

// Keys must be failure-mode ids from failure-taxonomy.yaml. failure_mode_id -> check function
const CHECKS: Record<string, Check> = {
  too_long: (_r, output) => output.split(/\s+/).filter(Boolean).length <= 60,
  // Hard-gate example: return false if a forbidden pattern ever appears in the output.
  // no_account_number: (_r, output) => !/\b\d{12,}\b/.test(output),
};

// failure_mode_id -> [output that must pass, output that must fail] or, when the check depends on
// the record, [must-pass output, must-fail output, record]. Not scored. Example:
//   bad_digits: ['acct 42', 'acct 7', { id: 'selftest', input: 'acct' }],
// Without a record the self-test uses standIn, on which a check that returns null for the
// record can never pass its self-test.
const SELFTESTS: Record<string, [string, string] | [string, string, Rec]> = {
  too_long: ['a short answer', 'word '.repeat(61)],
};

const ids = (o: object) => Object.keys(o).sort().join(',');
if (ids(SELFTESTS) !== ids(CHECKS)) throw new Error('every check needs exactly one SELFTESTS entry');

const standIn: Rec = { id: 'selftest', input: '' };

function runSelftest(failureModeId: string): void {
  const [good, bad, record = standIn] = SELFTESTS[failureModeId];
  expect(CHECKS[failureModeId](record, good), `${failureModeId}: must-pass output did not pass`).toBe(true);
  expect(CHECKS[failureModeId](record, bad), `${failureModeId}: must-fail output did not fail`).toBe(false);
}

function readJsonl<T>(path: string): T[] {
  return readFileSync(path, 'utf-8')
    .replace(/^\uFEFF/, '')
    .split('\n')
    .filter((l) => l.trim())
    .map((l) => JSON.parse(l));
}

// Replace this failure mode's rows in RESULTS and keep every other mode's rows.
function writeRows(failureModeId: string, rows: Row[]): void {
  const kept = existsSync(RESULTS) ? readJsonl<Row>(RESULTS).filter((r) => r.failure_mode_id !== failureModeId) : [];
  writeFileSync(RESULTS, [...kept, ...rows].map((r) => JSON.stringify(r) + '\n').join(''));
}

const records: Rec[] = datasetBytes
  ? readJsonl<Rec>(DATASET).filter((r) => SCORED_SPLITS.includes(r.split ?? ''))
  : [];
const countsBySource: Record<string, number> = {};
for (const r of records) countsBySource[r.source ?? 'unknown'] = (countsBySource[r.source ?? 'unknown'] ?? 0) + 1;
mkdirSync(WORKDIR, { recursive: true });
writeFileSync(
  join(WORKDIR, 'run.json'),
  JSON.stringify(
    {
      run_id: RUN_ID,
      started_at: startedAt.toISOString(),
      dataset_sha256: sha,
      scored_splits: SCORED_SPLITS,
      system_version: process.env.EVALBASE_SYSTEM_VERSION ?? 'unknown',
      case_counts_by_source: countsBySource,
    },
    null,
    2,
  ) + '\n',
);
if (records.length === 0) {
  throw new Error(`${DATASET} has no records in splits ${SCORED_SPLITS}; the scored dataset must hold real cases`);
}

for (const failureModeId of Object.keys(SELFTESTS)) {
  test(`selftest: ${failureModeId}`, () => runSelftest(failureModeId));
}

for (const [failureModeId, check] of Object.entries(CHECKS)) {
  test(`failure mode: ${failureModeId}`, async () => {
    // Drop this mode's old rows first, then build all new rows in memory: if the self-test,
    // runSystem or a check throws, the mode has no rows, so the scorecard shows NO_DATA
    // instead of a stale or partial pass.
    writeRows(failureModeId, []);
    runSelftest(failureModeId);
    const rows: Row[] = [];
    for (const record of records) {
      const verdict = check(record, await outputFor(record));
      if (verdict !== null) rows.push({ run_id: RUN_ID, case_id: record.id, failure_mode_id: failureModeId, passed: verdict });
    }
    writeRows(failureModeId, rows);
  });
}
