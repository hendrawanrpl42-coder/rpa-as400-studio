import assert from 'node:assert/strict';
import test from 'node:test';
import {
  DEFAULT_FORM_APPS,
  applyPadRule,
  buildFormPayload,
  formatOutputCell,
  importFieldsFromDspffText,
  importFieldsFromJsonSample,
  importFieldsFromXmlSample,
  parseXmlToObject,
  simulateAndParseFormHit,
} from './formAppEngine.ts';

test('applyPadRule enforces exact fixed-width lengths for zero_left, space_right, and truncation', () => {
  assert.equal(applyPadRule('12', 4, 'zero_left'), '0012');
  assert.equal(applyPadRule('IDR', 5, 'space_right'), 'IDR  ');
  assert.equal(applyPadRule('99', 5, 'space_left'), '   99');
  assert.equal(applyPadRule('ABCDEFGH', 4, 'space_right'), 'ABCD');
});

test('buildFormPayload assembles exact fixed-width TCP string and validates numeric/required inputs', () => {
  const tcpApp = DEFAULT_FORM_APPS.find((a) => a.id === 'app-tcp-inquiry-saldo')!;
  const built = buildFormPayload(tcpApp, {
    msgType: '0200',
    branchCode: '12',
    accountNo: '123456',
    currency: 'IDR',
    trxDate: '20261221',
    includeHistory: 'Y',
    remarks: 'TEST',
  });

  assert.equal(Object.keys(built.validationErrors).length, 0);
  assert.equal(built.format, 'fixed_width');
  assert.equal(built.totalLength, 4 + 4 + 10 + 3 + 8 + 1 + 12);
  assert.equal(built.rawText, '020000120000123456IDR20261221YTEST        ');
  assert.equal(built.segments.length, 7);

  const badBuilt = buildFormPayload(tcpApp, {
    msgType: '0200',
    branchCode: '012',
    accountNo: 'ABC',
    currency: 'IDR',
    trxDate: '',
  });
  assert.ok(badBuilt.validationErrors.accountNo);
  assert.ok(badBuilt.validationErrors.trxDate);
});

test('buildFormPayload supports XML body over TCP Socket and extracts nested XML response rows', () => {
  const tcpXmlApp = DEFAULT_FORM_APPS.find((a) => a.id === 'app-tcp-xml-va')!;
  const built = buildFormPayload(tcpXmlApp, {
    'Header.BranchCode': '012',
    'Header.Channel': 'SOCKET_OPS',
    'Body.VirtualAccount': '880012340001',
    'Body.Amount': '1750000',
    'Body.InquiryDate': '20261221',
  });

  assert.equal(built.format, 'xml');
  assert.ok(built.rawText.includes('<InquiryVARequest>'));
  assert.ok(built.rawText.includes('<BranchCode>012</BranchCode>'));
  assert.ok(built.rawText.includes('<VirtualAccount>880012340001</VirtualAccount>'));

  const res = simulateAndParseFormHit(tcpXmlApp, {
    'Header.BranchCode': '012',
    'Body.VirtualAccount': '880012340001',
    'Body.Amount': '1750000',
  });
  assert.equal(res.ok, true);
  assert.equal(res.responseFormat, 'xml');
  assert.equal(res.summaryItems[0].value, '00');
  assert.equal(res.summaryItems[4].value, '3000000');
  assert.equal(res.rows.length, 2);
  assert.equal(res.rows[0].xc1, 'INV-2026-11');
  assert.equal(formatOutputCell(res.rows[1].xc4, 'currency'), 'Rp 1.750.000');
});

test('buildFormPayload supports JSON body over TCP Socket and extracts JSON mutations', () => {
  const tcpJsonApp = DEFAULT_FORM_APPS.find((a) => a.id === 'app-tcp-json-gateway')!;
  const built = buildFormPayload(tcpJsonApp, {
    'account.branch': '012',
    'account.number': '012000445511',
    limit: '10',
  });

  assert.equal(built.format, 'json');
  const parsed = JSON.parse(built.rawText) as { account: { branch: string }; limit: number };
  assert.equal(parsed.account.branch, '012');
  assert.equal(parsed.limit, 10);

  const res = simulateAndParseFormHit(tcpJsonApp, {
    'account.branch': '012',
    'account.number': '012000445511',
  });
  assert.equal(res.ok, true);
  assert.equal(res.responseFormat, 'json');
  assert.equal(res.rows.length, 3);
});

test('simulateAndParseFormHit slices TCP fixed-width response into summary cards and table rows', () => {
  const tcpApp = DEFAULT_FORM_APPS.find((a) => a.id === 'app-tcp-inquiry-saldo')!;
  const res = simulateAndParseFormHit(tcpApp, {
    branchCode: '012',
    accountNo: '12345678',
    currency: 'IDR',
  });
  assert.equal(res.ok, true);
  assert.equal(res.summaryItems[0].value, '00');
  assert.equal(res.rows.length, 3);
  assert.equal(formatOutputCell(res.rows[0].c5, 'currency'), 'Rp 5.000.000');

  const errRes = simulateAndParseFormHit(tcpApp, {
    branchCode: '012',
    accountNo: '999',
  });
  assert.equal(errRes.ok, false);
  assert.equal(errRes.rows.length, 0);
});

test('importers auto-generate fields from JSON, XML, and AS/400 DSPFF output', () => {
  const jsonFields = importFieldsFromJsonSample('{"header":{"branch":"012"},"amount":50000,"note":"Halo"}');
  assert.equal(jsonFields.length, 3);
  assert.equal(jsonFields[0].key, 'header.branch');
  assert.equal(jsonFields[1].type, 'number');

  const xmlSample = `<?xml version="1.0"?>
<TransferReq>
  <Header>
    <Branch>012</Branch>
  </Header>
  <Body>
    <Amount>250000</Amount>
    <Note>Tes XML</Note>
  </Body>
</TransferReq>`;
  const xmlImported = importFieldsFromXmlSample(xmlSample);
  assert.equal(xmlImported.rootTag, 'TransferReq');
  assert.equal(xmlImported.fields.length, 3);
  assert.equal(xmlImported.fields[0].key, 'Header.Branch');
  assert.equal(xmlImported.fields[1].type, 'number');

  const parsedObj = parseXmlToObject('<Resp><Item><Id>1</Id></Item><Item><Id>2</Id></Item></Resp>');
  const items = (parsedObj.Resp as { Item: Array<{ Id: string }> }).Item;
  assert.equal(items.length, 2);
  assert.equal(items[1].Id, '2');

  const dspffSample = [
    ' Field      Length  Position    Text',
    ' SCAB        4       1          Account branch',
    ' SCAN        6       5          Basic account number',
    ' SCBAL      15      11          Available balance amount',
  ].join('\n');
  const dspffFields = importFieldsFromDspffText(dspffSample);
  assert.equal(dspffFields.length, 3);
  assert.equal(dspffFields[0].length, 4);
  assert.equal(dspffFields[2].type, 'number');
  assert.equal(dspffFields[2].pad, 'zero_left');
});
