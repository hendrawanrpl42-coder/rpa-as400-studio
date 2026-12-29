import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import {
  BUG_FIXES,
  RELEASE_FILES,
  RELEASE_META,
  filterBugFixes,
  formatBytes,
  parseUnittestReport,
} from './releaseData.ts';
import { EMBEDDED_RELEASE_ZIP_B64 } from './embeddedReleaseZip.ts';
import {
  decodeBase64ToBytes,
  extractFileFromZipBytes,
  sha256Hex,
  verifyZipBytes,
} from './verifiedDownload.ts';

test('formatBytes formats bytes, KB, and MB cleanly', () => {
  assert.equal(formatBytes(512), '512 B');
  assert.equal(formatBytes(389927), '380.8 KB');
  assert.equal(formatBytes(1024 * 1024 * 2.5), '2.50 MB');
});

test('filterBugFixes filters accurately by category, severity, and search text', () => {
  assert.equal(BUG_FIXES.length, 20);
  const owaFixes = filterBugFixes(BUG_FIXES, 'OWA Mail', 'Semua', '');
  assert.equal(owaFixes.length, 2);

  const criticalExcel = filterBugFixes(BUG_FIXES, 'Excel & Data', 'Kritis', '');
  assert.equal(criticalExcel.length, 4);

  const subfileQuery = filterBugFixes(BUG_FIXES, 'Semua', 'Semua', 'out_file');
  assert.equal(subfileQuery.length, 1);
  assert.equal(subfileQuery[0].id, 'BUG-12');
});

test('parseUnittestReport parses unittest output summary and individual statuses accurately', () => {
  const sampleReport = [
    'test_alpha (__main__.Test01Core) ... ok',
    'test_beta (__main__.Test73V2231FindDataVerbatimSpacingCleanVarsAndNumericInputFix) ... ok',
    'test_gamma (__main__.Test73V2231FindDataVerbatimSpacingCleanVarsAndNumericInputFix) ...',
    'ok',
    '',
    '----------------------------------------------------------------------',
    'Ran 3 tests in 1.234s',
    '',
    'OK',
  ].join('\n');
  const parsed = parseUnittestReport(sampleReport);

  assert.equal(parsed.overallOk, true);
  assert.equal(parsed.total, 3);
  assert.equal(parsed.passed, 3);
  assert.equal(parsed.failed, 0);
  assert.equal(parsed.durationSec, '1.234');
  assert.equal(parsed.cases.length, 3);
  assert.equal(parsed.cases[1].suite, 'Test73V2231FindDataVerbatimSpacingCleanVarsAndNumericInputFix');
  assert.equal(parsed.cases[2].status, 'PASS');
});

test('release manifest matches actual packaged v1.0 files and ZIP archive on disk', () => {
  const zipPath = path.resolve(process.cwd(), 'public/downloads', RELEASE_META.zipName);
  assert.equal(fs.existsSync(zipPath), true);
  assert.equal(fs.statSync(zipPath).size, RELEASE_META.zipBytes);
  assert.equal(RELEASE_FILES.length, 10);
  for (const entry of RELEASE_FILES) {
    const filePath = path.resolve(process.cwd(), 'public/downloads/v1_0', entry.name);
    assert.equal(fs.existsSync(filePath), true, `Missing ${entry.name}`);
    assert.equal(fs.statSync(filePath).size, entry.bytes, `Byte mismatch on ${entry.name}`);
  }
});

test('verifiedDownload rejects HTML/corrupt payloads and decodes bit-exact Base64 + embedded ZIP', async () => {
  const fakeHtml = new TextEncoder().encode('<!doctype html><html><body>Login</body></html>');
  const badCheck = await verifyZipBytes(fakeHtml);
  assert.equal(badCheck.valid, false);

  const b64Path = path.resolve(process.cwd(), 'public/downloads', `${RELEASE_META.zipName}.b64.txt`);
  assert.equal(fs.existsSync(b64Path), true);
  const b64Bytes = decodeBase64ToBytes(fs.readFileSync(b64Path, 'ascii'));
  const b64Check = await verifyZipBytes(b64Bytes);
  assert.equal(b64Check.valid, true, b64Check.reason);
  assert.equal(b64Check.sha256, RELEASE_META.zipSha256);

  const embBytes = decodeBase64ToBytes(EMBEDDED_RELEASE_ZIP_B64);
  const embCheck = await verifyZipBytes(embBytes);
  assert.equal(embCheck.valid, true, embCheck.reason);
  assert.equal(embCheck.sha256, RELEASE_META.zipSha256);

  const extracted = await extractFileFromZipBytes(embBytes, 'rpa_integrations.py');
  assert.ok(extracted);
  const targetEntry = RELEASE_FILES.find((f) => f.name === 'rpa_integrations.py')!;
  assert.equal(extracted.byteLength, targetEntry.bytes);
  const extractedSha = await sha256Hex(extracted);
  assert.equal(extractedSha.startsWith(targetEntry.sha256), true);
});
