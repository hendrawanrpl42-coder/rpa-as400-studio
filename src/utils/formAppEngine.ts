export type FormTransport = 'tcp' | 'http';
export type PayloadFormat = 'fixed_width' | 'json' | 'xml';
export type FieldInputType = 'text' | 'number' | 'select' | 'date' | 'flag';
export type PadRule = 'space_right' | 'zero_left' | 'space_left' | 'none';
export type OutputFormat = 'text' | 'currency' | 'date' | 'status_rc';
export type OutputAlign = 'left' | 'right';
export type OutputLayout = 'summary_and_table' | 'table_only' | 'summary_only';

export interface FormInputField {
  id: string;
  label: string;
  key: string; // Field code (fixed_width) OR dot-path (JSON / XML, e.g. "Header.BranchCode")
  type: FieldInputType;
  required: boolean;
  defaultValue: string;
  placeholder?: string;
  options?: string[]; // Format: "012|012 - Cabang Sudirman" or plain "IDR"
  // Fixed-Width specific
  length?: number;
  pad?: PadRule;
}

export interface OutputSummaryMapping {
  id: string;
  label: string;
  source: string; // JSON/XML dot-path (e.g. "Response.Header.RC") or Fixed-Width slice "1:2"
  format: OutputFormat;
}

export interface OutputColumnMapping {
  id: string;
  header: string;
  source: string; // JSON/XML field key inside item OR Fixed-Width relative slice "1:8"
  format: OutputFormat;
  align: OutputAlign;
}

export interface FormAppDefinition {
  id: string;
  name: string;
  category: string;
  description: string;
  transport: FormTransport;
  requestFormat: PayloadFormat;
  responseFormat: PayloadFormat;
  xmlRootTag?: string; // Used when requestFormat === 'xml'
  environment: 'DEV' | 'SIT' | 'UAT';
  // Target connection
  host?: string;
  port?: string;
  httpMethod?: 'POST' | 'GET' | 'PUT';
  endpoint?: string;
  timeoutSec: number;
  // Form inputs
  fields: FormInputField[];
  // Output design
  outputLayout: OutputLayout;
  listSourcePath?: string; // JSON/XML array path (e.g. "Response.Items.Item") or Fixed-Width "62:48"
  summaryMappings: OutputSummaryMapping[];
  outputColumns: OutputColumnMapping[];
}

export interface BuiltTcpSegment {
  fieldId: string;
  label: string;
  key: string;
  start: number; // 1-based
  length: number;
  rawValue: string;
  formatted: string;
}

export interface BuiltPayloadResult {
  format: PayloadFormat;
  rawText: string;
  totalLength: number;
  segments: BuiltTcpSegment[];
  validationErrors: Record<string, string>;
}

export interface ParsedFormResponse {
  ok: boolean;
  statusLabel: string;
  durationMs: number;
  responseFormat: PayloadFormat;
  rawResponse: string;
  summaryItems: Array<{ label: string; value: string; format: OutputFormat }>;
  columns: OutputColumnMapping[];
  rows: Array<Record<string, string>>;
}

export function applyPadRule(value: string, length: number, pad: PadRule): string {
  const targetLen = Math.max(1, Math.floor(length || 1));
  const clean = String(value ?? '');
  if (clean.length >= targetLen) {
    return clean.slice(0, targetLen);
  }
  const diff = targetLen - clean.length;
  if (pad === 'zero_left') return '0'.repeat(diff) + clean;
  if (pad === 'space_left') return ' '.repeat(diff) + clean;
  if (pad === 'space_right') return clean + ' '.repeat(diff);
  return clean;
}

function setNestedPath(root: Record<string, unknown>, pathExpr: string, val: unknown): void {
  const parts = pathExpr
    .split('.')
    .map((p) => p.trim())
    .filter(Boolean);
  if (parts.length === 0) return;
  let curr: Record<string, unknown> = root;
  for (let i = 0; i < parts.length - 1; i++) {
    const key = parts[i];
    if (typeof curr[key] !== 'object' || curr[key] === null || Array.isArray(curr[key])) {
      curr[key] = {};
    }
    curr = curr[key] as Record<string, unknown>;
  }
  curr[parts[parts.length - 1]] = val;
}

export function getNestedPath(obj: unknown, pathExpr: string): unknown {
  if (!obj || typeof obj !== 'object') return undefined;
  const parts = pathExpr
    .split('.')
    .map((p) => p.trim())
    .filter(Boolean);
  let curr: unknown = obj;
  for (const part of parts) {
    if (curr === null || curr === undefined || typeof curr !== 'object') return undefined;
    curr = (curr as Record<string, unknown>)[part];
  }
  return curr;
}

function escapeXml(text: string): string {
  return String(text ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&apos;');
}

function unescapeXml(text: string): string {
  return String(text ?? '')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&apos;/g, "'")
    .replace(/&amp;/g, '&');
}

function sanitizeXmlTag(name: string): string {
  const cleaned = name.replace(/[^A-Za-z0-9_.:-]/g, '_');
  return /^[A-Za-z_]/.test(cleaned) ? cleaned : `Field_${cleaned || 'Item'}`;
}

function objectToXmlLines(obj: Record<string, unknown>, indentLevel: number): string[] {
  const pad = '  '.repeat(indentLevel);
  const lines: string[] = [];
  for (const [k, v] of Object.entries(obj)) {
    const tag = sanitizeXmlTag(k);
    if (v !== null && typeof v === 'object' && !Array.isArray(v)) {
      lines.push(`${pad}<${tag}>`);
      lines.push(...objectToXmlLines(v as Record<string, unknown>, indentLevel + 1));
      lines.push(`${pad}</${tag}>`);
    } else {
      lines.push(`${pad}<${tag}>${escapeXml(v === null || v === undefined ? '' : String(v))}</${tag}>`);
    }
  }
  return lines;
}

/**
 * Pure, dependency-free XML -> nested JS object parser (works identically in browser & Node tests).
 * Repeated sibling tags automatically collapse into arrays so dot-paths like
 * `Response.Items.Item` can be iterated directly into Output Tables.
 */
export function parseXmlToObject(xmlText: string): Record<string, unknown> {
  const stripped = xmlText
    .replace(/<\?xml[\s\S]*?\?>/gi, '')
    .replace(/<!--[\s\S]*?-->/g, '')
    .trim();

  const tokenRe = /<(\/)?([A-Za-z_][A-Za-z0-9_.:-]*)(?:\s+[^<>]*?)?(\/)?>|([^<]+)/g;
  interface Frame {
    tag: string;
    children: Record<string, unknown>;
    textParts: string[];
    hasChildElements: boolean;
  }
  const root: Frame = { tag: '__root__', children: {}, textParts: [], hasChildElements: false };
  const stack: Frame[] = [root];

  const attachChild = (parent: Frame, tag: string, val: unknown) => {
    parent.hasChildElements = true;
    const existing = parent.children[tag];
    if (existing === undefined) {
      parent.children[tag] = val;
    } else if (Array.isArray(existing)) {
      existing.push(val);
    } else {
      parent.children[tag] = [existing, val];
    }
  };

  let m: RegExpExecArray | null;
  while ((m = tokenRe.exec(stripped)) !== null) {
    const [, closingSlash, tagName, selfClosing, textNode] = m;
    if (textNode !== undefined) {
      const t = textNode.trim();
      if (t) stack[stack.length - 1].textParts.push(unescapeXml(t));
      continue;
    }
    if (selfClosing) {
      attachChild(stack[stack.length - 1], tagName, '');
      continue;
    }
    if (closingSlash) {
      if (stack.length <= 1) continue;
      const done = stack.pop()!;
      const value: unknown = done.hasChildElements
        ? done.children
        : done.textParts.join(' ').trim();
      attachChild(stack[stack.length - 1], done.tag, value);
      continue;
    }
    stack.push({ tag: tagName, children: {}, textParts: [], hasChildElements: false });
  }

  return root.children;
}

export function buildFormPayload(
  app: FormAppDefinition,
  values: Record<string, string>
): BuiltPayloadResult {
  const validationErrors: Record<string, string> = {};

  for (const f of app.fields) {
    const val = (values[f.key] ?? f.defaultValue ?? '').trim();
    if (f.required && !val) {
      validationErrors[f.key] = `${f.label} wajib diisi`;
      continue;
    }
    if (f.type === 'number' && val && !/^-?\d+(\.\d+)?$/.test(val)) {
      validationErrors[f.key] = `${f.label} harus berupa angka valid`;
    }
  }

  if (app.requestFormat === 'fixed_width') {
    const segments: BuiltTcpSegment[] = [];
    let cursor = 1;
    let combined = '';
    for (const f of app.fields) {
      const rawVal = values[f.key] ?? f.defaultValue ?? '';
      const len = Math.max(1, f.length ?? 10);
      const pad = f.pad ?? (f.type === 'number' ? 'zero_left' : 'space_right');
      const formatted = applyPadRule(rawVal, len, pad);
      segments.push({
        fieldId: f.id,
        label: f.label,
        key: f.key,
        start: cursor,
        length: len,
        rawValue: rawVal,
        formatted,
      });
      combined += formatted;
      cursor += len;
    }
    return {
      format: 'fixed_width',
      rawText: combined,
      totalLength: combined.length,
      segments,
      validationErrors,
    };
  }

  const bodyObj: Record<string, unknown> = {};
  for (const f of app.fields) {
    const rawVal = values[f.key] ?? f.defaultValue ?? '';
    let typedVal: unknown = rawVal;
    if (
      app.requestFormat === 'json' &&
      f.type === 'number' &&
      rawVal.trim() !== '' &&
      !Number.isNaN(Number(rawVal))
    ) {
      typedVal = Number(rawVal);
    }
    setNestedPath(bodyObj, f.key, typedVal);
  }

  if (app.requestFormat === 'xml') {
    const rootTag = sanitizeXmlTag(app.xmlRootTag?.trim() || 'Request');
    const lines = [
      '<?xml version="1.0" encoding="UTF-8"?>',
      `<${rootTag}>`,
      ...objectToXmlLines(bodyObj, 1),
      `</${rootTag}>`,
    ];
    const rawText = lines.join('\n');
    return {
      format: 'xml',
      rawText,
      totalLength: rawText.length,
      segments: [],
      validationErrors,
    };
  }

  const rawText = JSON.stringify(bodyObj, null, 2);
  return {
    format: 'json',
    rawText,
    totalLength: rawText.length,
    segments: [],
    validationErrors,
  };
}

export function sliceFixed1Based(line: string, spec: string): string {
  const m = /^\s*(\d+)\s*[:,-]\s*(\d+)\s*$/.exec(spec);
  if (!m) return '';
  const start = Math.max(1, Number.parseInt(m[1], 10));
  const len = Math.max(0, Number.parseInt(m[2], 10));
  return line.slice(start - 1, start - 1 + len).trim();
}

export function formatOutputCell(raw: string, format: OutputFormat): string {
  const v = String(raw ?? '').trim();
  if (!v) return '-';
  if (format === 'currency') {
    const cleaned = v.replace(/,/g, '');
    const num = Number(cleaned);
    if (!Number.isNaN(num)) {
      return `Rp ${num.toLocaleString('id-ID')}`;
    }
  }
  if (format === 'date' && /^\d{8}$/.test(v)) {
    return `${v.slice(6, 8)}/${v.slice(4, 6)}/${v.slice(0, 4)}`;
  }
  if (format === 'status_rc') {
    if (v === '00' || v.toUpperCase() === 'OK' || v.toUpperCase() === 'APPROVED') {
      return `${v} · APPROVED`;
    }
    return `${v} · REJECTED`;
  }
  return v;
}

export function extractStructuredResponse(
  app: FormAppDefinition,
  rawResponse: string
): {
  summaryItems: Array<{ label: string; value: string; format: OutputFormat }>;
  rows: Array<Record<string, string>>;
} {
  if (app.responseFormat === 'fixed_width') {
    const summaryItems = app.summaryMappings.map((m) => ({
      label: m.label,
      value: sliceFixed1Based(rawResponse, m.source),
      format: m.format,
    }));

    const rows: Array<Record<string, string>> = [];
    if (app.listSourcePath) {
      const m = /^\s*(\d+)\s*[:,-]\s*(\d+)\s*$/.exec(app.listSourcePath);
      if (m) {
        const blockStart = Math.max(1, Number.parseInt(m[1], 10)) - 1;
        const rowLen = Math.max(1, Number.parseInt(m[2], 10));
        const bodySlice = rawResponse.slice(blockStart);
        for (let offset = 0; offset + rowLen <= bodySlice.length; offset += rowLen) {
          const chunk = bodySlice.slice(offset, offset + rowLen);
          const rec: Record<string, string> = {};
          for (const col of app.outputColumns) {
            rec[col.id] = sliceFixed1Based(chunk, col.source);
          }
          rows.push(rec);
        }
      }
    }
    return { summaryItems, rows };
  }

  let parsedObj: unknown = {};
  try {
    parsedObj =
      app.responseFormat === 'xml'
        ? parseXmlToObject(rawResponse)
        : (JSON.parse(rawResponse) as unknown);
  } catch {
    parsedObj = {};
  }

  const summaryItems = app.summaryMappings.map((m) => {
    const val = getNestedPath(parsedObj, m.source);
    return {
      label: m.label,
      value: val === undefined || val === null ? '' : String(val),
      format: m.format,
    };
  });

  const rows: Array<Record<string, string>> = [];
  if (app.listSourcePath) {
    const listData = getNestedPath(parsedObj, app.listSourcePath);
    const arr = Array.isArray(listData)
      ? listData
      : listData && typeof listData === 'object'
        ? [listData]
        : [];
    for (const item of arr) {
      const rec: Record<string, string> = {};
      for (const col of app.outputColumns) {
        const v = getNestedPath(item, col.source);
        rec[col.id] = v === undefined || v === null ? '' : String(v);
      }
      rows.push(rec);
    }
  }
  return { summaryItems, rows };
}

export function simulateAndParseFormHit(
  app: FormAppDefinition,
  values: Record<string, string>
): ParsedFormResponse {
  const acctCandidate =
    values['account.number'] ??
    values['Body.AccountNo'] ??
    values['Body.VirtualAccount'] ??
    values.accountNo ??
    values.fromAccount ??
    values.cifNumber ??
    '012000445511';
  const branchCandidate =
    values['account.branch'] ??
    values['Header.BranchCode'] ??
    values.branchCode ??
    values.fromBranch ??
    '012';
  const nominalNum = Number(values.amount ?? values['Body.Amount'] ?? '2500000') || 2500000;
  const isErr = String(acctCandidate).endsWith('999');
  const transportTag = app.transport === 'tcp' ? 'TCP' : 'HTTP';

  if (app.responseFormat === 'fixed_width') {
    const cabang = applyPadRule(branchCandidate, 4, 'zero_left');
    const rek = applyPadRule(acctCandidate, 10, 'zero_left');
    const rc = isErr ? '14' : '00';
    const holder = applyPadRule(
      isErr ? 'REKENING TIDAK DITEMUKAN' : 'PT NUSANTARA KARYA MANDIRI',
      30,
      'space_right'
    );
    const saldo = applyPadRule(
      String(isErr ? 0 : Math.max(1250000, 18750000 - nominalNum)),
      12,
      'zero_left'
    );
    const curr = applyPadRule(values.currency ?? 'IDR', 3, 'space_right');

    const row1 =
      '20261221' +
      'TRF ' +
      applyPadRule('TRANSFER MASUK RTGS', 20, 'space_right') +
      'CR' +
      applyPadRule('5000000', 14, 'zero_left');
    const row2 =
      '20261221' +
      'OVB ' +
      applyPadRule('PEMBAYARAN VENDOR', 20, 'space_right') +
      'DB' +
      applyPadRule(String(nominalNum), 14, 'zero_left');
    const row3 =
      '20261220' +
      'FEE ' +
      applyPadRule('BIAYA ADM BULANAN', 20, 'space_right') +
      'DB' +
      applyPadRule('15000', 14, 'zero_left');

    const headerStr = rc + cabang + rek + holder + curr + saldo;
    const rawResponse = isErr ? headerStr : headerStr + row1 + row2 + row3;
    const extracted = extractStructuredResponse(app, rawResponse);

    return {
      ok: !isErr,
      statusLabel: isErr
        ? `${transportTag} RC ${rc} · Account Not Found`
        : `${transportTag} RC 00 · OK (Fixed-Width)`,
      durationMs: isErr ? 28 : 41,
      responseFormat: 'fixed_width',
      rawResponse,
      summaryItems: extracted.summaryItems,
      columns: app.outputColumns,
      rows: extracted.rows,
    };
  }

  if (app.responseFormat === 'xml') {
    const rc = isErr ? '14' : '00';
    const msg = isErr ? 'Virtual Account / Data tidak ditemukan' : 'APPROVED';
    const refNo = `XML20261221${String(1000 + ((acctCandidate.length * 211) % 8999))}`;
    const itemsXml = isErr
      ? ''
      : `    <Item>
      <BillCode>INV-2026-11</BillCode>
      <Description>Tagihan Pemeliharaan Bulan Nov</Description>
      <DueDate>20261130</DueDate>
      <Amount>1250000</Amount>
    </Item>
    <Item>
      <BillCode>INV-2026-12</BillCode>
      <Description>Tagihan Pemeliharaan Bulan Des</Description>
      <DueDate>20261225</DueDate>
      <Amount>${nominalNum}</Amount>
    </Item>`;

    const rawResponse = `<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Header>
    <RC>${rc}</RC>
    <Message>${msg}</Message>
    <ReferenceNo>${refNo}</ReferenceNo>
    <BranchCode>${escapeXml(branchCandidate)}</BranchCode>
  </Header>
  <Body>
    <VirtualAccount>${escapeXml(acctCandidate)}</VirtualAccount>
    <CustomerName>${isErr ? '-' : 'CV SINAR ABADI LOGISTIK'}</CustomerName>
    <TotalAmount>${isErr ? 0 : 1250000 + nominalNum}</TotalAmount>
    <Items>
${itemsXml}
    </Items>
  </Body>
</Response>`;

    const extracted = extractStructuredResponse(app, rawResponse);
    return {
      ok: !isErr,
      statusLabel: isErr
        ? `${transportTag} RC ${rc} · Not Found (XML)`
        : `${transportTag} RC 00 · OK (XML)`,
      durationMs: isErr ? 35 : 49,
      responseFormat: 'xml',
      rawResponse,
      summaryItems: extracted.summaryItems,
      columns: app.outputColumns,
      rows: extracted.rows,
    };
  }

  // JSON response (works for both HTTP JSON and TCP JSON!)
  const mockJson = {
    responseCode: isErr ? '404' : '00',
    responseMessage: isErr ? 'Data tidak ditemukan pada Core Banking' : 'APPROVED',
    referenceNo: `REF20261221${String(Math.floor(1000 + ((acctCandidate.length * 137) % 8999)))}`,
    data: {
      accountNumber: acctCandidate,
      branchCode: branchCandidate,
      customerName: isErr ? '-' : 'BUDI SANTOSO PRATAMA',
      currency: values.currency ?? 'IDR',
      availableBalance: isErr ? 0 : 24650000,
      blockStatus: values.blockCode ?? 'ACTIVE',
      mutations: isErr
        ? []
        : [
            {
              trxDate: '20261221',
              trxCode: 'CR01',
              description: 'SETORAN KLIRING MASUK',
              dcFlag: 'CR',
              amount: 12500000,
              endingBalance: 24650000,
            },
            {
              trxDate: '20261220',
              trxCode: 'DB12',
              description: 'TRANSFER BI-FAST KELUAR',
              dcFlag: 'DB',
              amount: 3250000,
              endingBalance: 12150000,
            },
            {
              trxDate: '20261219',
              trxCode: 'DB04',
              description: 'AUTODEBIT TAGIHAN LISTRIK',
              dcFlag: 'DB',
              amount: 875000,
              endingBalance: 15400000,
            },
          ],
    },
  };

  const rawResponse = JSON.stringify(mockJson, null, 2);
  const extracted = extractStructuredResponse(app, rawResponse);

  return {
    ok: !isErr,
    statusLabel: isErr
      ? `${transportTag} 404 · Not Found (JSON)`
      : `${transportTag} 200 · OK (JSON)`,
    durationMs: isErr ? 46 : 58,
    responseFormat: 'json',
    rawResponse,
    summaryItems: extracted.summaryItems,
    columns: app.outputColumns,
    rows: extracted.rows,
  };
}

function prettyFieldLabel(key: string): string {
  return key
    .replace(/([a-z])([A-Z])/g, '$1 $2')
    .replace(/[_-]+/g, ' ')
    .replace(/\b\w/g, (ch) => ch.toUpperCase());
}

export function importFieldsFromJsonSample(sampleText: string): FormInputField[] {
  const parsed = JSON.parse(sampleText) as unknown;
  if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
    throw new Error('Contoh harus berupa objek JSON { ... }');
  }
  const fields: FormInputField[] = [];
  const walk = (obj: Record<string, unknown>, prefix: string) => {
    for (const [k, v] of Object.entries(obj)) {
      const fullKey = prefix ? `${prefix}.${k}` : k;
      if (v !== null && typeof v === 'object' && !Array.isArray(v)) {
        walk(v as Record<string, unknown>, fullKey);
      } else if (!Array.isArray(v)) {
        const isNum = typeof v === 'number';
        fields.push({
          id: `imp_json_${fields.length + 1}_${k}`,
          label: prettyFieldLabel(k),
          key: fullKey,
          type: isNum ? 'number' : 'text',
          required: true,
          defaultValue: v === null || v === undefined ? '' : String(v),
        });
      }
    }
  };
  walk(parsed as Record<string, unknown>, '');
  return fields;
}

export function importFieldsFromXmlSample(xmlText: string): {
  rootTag: string;
  fields: FormInputField[];
} {
  const parsed = parseXmlToObject(xmlText);
  const rootKeys = Object.keys(parsed);
  if (rootKeys.length === 0) {
    throw new Error('Tag XML tidak ditemukan. Pastikan ada elemen seperti <Request>...</Request>.');
  }
  const rootTag = rootKeys[0];
  const inner = parsed[rootTag];
  const fields: FormInputField[] = [];

  const walk = (node: unknown, prefix: string) => {
    if (!node || typeof node !== 'object' || Array.isArray(node)) return;
    for (const [k, v] of Object.entries(node as Record<string, unknown>)) {
      const fullKey = prefix ? `${prefix}.${k}` : k;
      if (v !== null && typeof v === 'object' && !Array.isArray(v)) {
        walk(v, fullKey);
      } else if (!Array.isArray(v)) {
        const strVal = v === null || v === undefined ? '' : String(v);
        const isLikelyNum =
          /amount|nominal|qty|limit|saldo|price/i.test(k) && /^\d+(\.\d+)?$/.test(strVal);
        fields.push({
          id: `imp_xml_${fields.length + 1}_${k}`,
          label: prettyFieldLabel(k),
          key: fullKey,
          type: isLikelyNum ? 'number' : 'text',
          required: true,
          defaultValue: strVal,
        });
      }
    }
  };
  walk(inner, '');
  return { rootTag, fields };
}

export function importFieldsFromDspffText(dspffText: string): FormInputField[] {
  const fields: FormInputField[] = [];
  const lines = dspffText.split(/\r?\n/);
  for (const line of lines) {
    const m = /^\s*([A-Z0-9_#$@]{2,12})\s+(\d{1,5})\s+(\d{1,5})\s+(.+?)\s*$/.exec(line);
    if (!m) continue;
    const [, fieldName, lenStr, , desc] = m;
    const len = Number.parseInt(lenStr, 10);
    const isLikelyNumber = /amount|saldo|bal|qty|num|len|rate|nominal/i.test(desc);
    fields.push({
      id: `dspff_${fields.length + 1}_${fieldName}`,
      label: desc.trim(),
      key: fieldName.trim(),
      type: isLikelyNumber ? 'number' : 'text',
      required: true,
      defaultValue: '',
      length: len,
      pad: isLikelyNumber ? 'zero_left' : 'space_right',
    });
  }
  return fields;
}

export function formatTransportPayloadBadge(app: FormAppDefinition): string {
  const tr = app.transport === 'tcp' ? 'TCP' : `HTTP ${app.httpMethod ?? 'POST'}`;
  const reqFmt =
    app.requestFormat === 'fixed_width'
      ? 'Fixed'
      : app.requestFormat === 'xml'
        ? 'XML'
        : 'JSON';
  const resFmt =
    app.responseFormat === 'fixed_width'
      ? 'Fixed'
      : app.responseFormat === 'xml'
        ? 'XML'
        : 'JSON';
  return reqFmt === resFmt ? `${tr} · ${reqFmt}` : `${tr} · ${reqFmt} → ${resFmt}`;
}

export const DEFAULT_FORM_APPS: FormAppDefinition[] = [
  {
    id: 'app-tcp-inquiry-saldo',
    name: 'Inquiry Saldo & Mutasi Mini',
    category: 'TCP Socket',
    description:
      'Merakit pesan fixed-width 42 karakter otomatis (pad nol kiri & spasi kanan) lalu memotong respon fixed-width menjadi kartu saldo + tabel mutasi.',
    transport: 'tcp',
    requestFormat: 'fixed_width',
    responseFormat: 'fixed_width',
    environment: 'SIT',
    host: '10.24.108.15',
    port: '9012',
    timeoutSec: 15,
    fields: [
      {
        id: 'f1',
        label: 'Message Type',
        key: 'msgType',
        type: 'select',
        required: true,
        defaultValue: '0200',
        options: ['0200|0200 - Inquiry Saldo', '0210|0210 - Inquiry Detail'],
        length: 4,
        pad: 'space_right',
      },
      {
        id: 'f2',
        label: 'Kode Cabang',
        key: 'branchCode',
        type: 'select',
        required: true,
        defaultValue: '012',
        options: ['012|012 - KCU Sudirman', '025|025 - KC Thamrin', '040|040 - KC Surabaya'],
        length: 4,
        pad: 'zero_left',
      },
      {
        id: 'f3',
        label: 'Nomor Rekening',
        key: 'accountNo',
        type: 'number',
        required: true,
        defaultValue: '12345678',
        placeholder: 'Akhiri 999 untuk simulasi error',
        length: 10,
        pad: 'zero_left',
      },
      {
        id: 'f4',
        label: 'Mata Uang',
        key: 'currency',
        type: 'select',
        required: true,
        defaultValue: 'IDR',
        options: ['IDR|IDR - Rupiah', 'USD|USD - US Dollar', 'SGD|SGD - Singapore Dollar'],
        length: 3,
        pad: 'space_right',
      },
      {
        id: 'f5',
        label: 'Tanggal Transaksi',
        key: 'trxDate',
        type: 'date',
        required: true,
        defaultValue: '20261221',
        placeholder: 'YYYYMMDD',
        length: 8,
        pad: 'space_right',
      },
      {
        id: 'f6',
        label: 'Tampilkan Mutasi?',
        key: 'includeHistory',
        type: 'flag',
        required: false,
        defaultValue: 'Y',
        length: 1,
        pad: 'space_right',
      },
      {
        id: 'f7',
        label: 'Keterangan / Ref Internal',
        key: 'remarks',
        type: 'text',
        required: false,
        defaultValue: 'CEK OPS',
        length: 12,
        pad: 'space_right',
      },
    ],
    outputLayout: 'summary_and_table',
    listSourcePath: '62:48',
    summaryMappings: [
      { id: 's1', label: 'Response Code', source: '1:2', format: 'status_rc' },
      { id: 's2', label: 'Cabang', source: '3:4', format: 'text' },
      { id: 's3', label: 'Nomor Rekening', source: '7:10', format: 'text' },
      { id: 's4', label: 'Nama Nasabah', source: '17:30', format: 'text' },
      { id: 's5', label: 'Saldo Efektif', source: '50:12', format: 'currency' },
    ],
    outputColumns: [
      { id: 'c1', header: 'Tanggal', source: '1:8', format: 'date', align: 'left' },
      { id: 'c2', header: 'Kode', source: '9:4', format: 'text', align: 'left' },
      { id: 'c3', header: 'Keterangan Transaksi', source: '13:20', format: 'text', align: 'left' },
      { id: 'c4', header: 'D/C', source: '33:2', format: 'text', align: 'left' },
      { id: 'c5', header: 'Nominal', source: '35:14', format: 'currency', align: 'right' },
    ],
  },
  {
    id: 'app-tcp-xml-va',
    name: 'Inquiry Tagihan VA (TCP XML)',
    category: 'TCP Socket',
    description:
      'Kirim body XML bertingkat langsung lewat TCP Socket lalu ekstrak tag XML respon (<Response><Body><Items><Item>) menjadi tabel tagihan rapi.',
    transport: 'tcp',
    requestFormat: 'xml',
    responseFormat: 'xml',
    xmlRootTag: 'InquiryVARequest',
    environment: 'SIT',
    host: '10.24.108.22',
    port: '9443',
    timeoutSec: 15,
    fields: [
      {
        id: 'x1',
        label: 'Kode Cabang',
        key: 'Header.BranchCode',
        type: 'select',
        required: true,
        defaultValue: '012',
        options: ['012|012 - KCU Sudirman', '025|025 - KC Thamrin', '040|040 - KC Surabaya'],
      },
      {
        id: 'x2',
        label: 'Channel ID',
        key: 'Header.Channel',
        type: 'select',
        required: true,
        defaultValue: 'SOCKET_OPS',
        options: ['SOCKET_OPS|SOCKET_OPS', 'ATM_GW|ATM_GW', 'MBANK|MBANK'],
      },
      {
        id: 'x3',
        label: 'Nomor Virtual Account',
        key: 'Body.VirtualAccount',
        type: 'number',
        required: true,
        defaultValue: '880012340001',
        placeholder: 'Akhiri 999 untuk simulasi RC 14',
      },
      {
        id: 'x4',
        label: 'Nominal Estimasi',
        key: 'Body.Amount',
        type: 'number',
        required: true,
        defaultValue: '1750000',
      },
      {
        id: 'x5',
        label: 'Tanggal Inquiry',
        key: 'Body.InquiryDate',
        type: 'date',
        required: true,
        defaultValue: '20261221',
      },
    ],
    outputLayout: 'summary_and_table',
    listSourcePath: 'Response.Body.Items.Item',
    summaryMappings: [
      { id: 'xs1', label: 'Response Code', source: 'Response.Header.RC', format: 'status_rc' },
      { id: 'xs2', label: 'Nomor Referensi', source: 'Response.Header.ReferenceNo', format: 'text' },
      { id: 'xs3', label: 'Nomor VA', source: 'Response.Body.VirtualAccount', format: 'text' },
      { id: 'xs4', label: 'Nama Pelanggan', source: 'Response.Body.CustomerName', format: 'text' },
      { id: 'xs5', label: 'Total Tagihan', source: 'Response.Body.TotalAmount', format: 'currency' },
    ],
    outputColumns: [
      { id: 'xc1', header: 'Kode Tagihan', source: 'BillCode', format: 'text', align: 'left' },
      { id: 'xc2', header: 'Deskripsi', source: 'Description', format: 'text', align: 'left' },
      { id: 'xc3', header: 'Jatuh Tempo', source: 'DueDate', format: 'date', align: 'left' },
      { id: 'xc4', header: 'Nominal', source: 'Amount', format: 'currency', align: 'right' },
    ],
  },
  {
    id: 'app-tcp-json-gateway',
    name: 'Cek Mutasi Middleware (TCP JSON)',
    category: 'TCP Socket',
    description:
      'Kirim payload JSON lewat TCP Socket (tanpa HTTP) dan ekstrak respon JSON array ke tabel mutasi otomatis.',
    transport: 'tcp',
    requestFormat: 'json',
    responseFormat: 'json',
    environment: 'SIT',
    host: '10.24.108.30',
    port: '8820',
    timeoutSec: 15,
    fields: [
      {
        id: 'tj1',
        label: 'Kode Cabang',
        key: 'account.branch',
        type: 'select',
        required: true,
        defaultValue: '012',
        options: ['012|012 - KCU Sudirman', '025|025 - KC Thamrin'],
      },
      {
        id: 'tj2',
        label: 'Nomor Rekening',
        key: 'account.number',
        type: 'number',
        required: true,
        defaultValue: '012000445511',
      },
      {
        id: 'tj3',
        label: 'Limit Baris',
        key: 'limit',
        type: 'number',
        required: true,
        defaultValue: '10',
      },
    ],
    outputLayout: 'summary_and_table',
    listSourcePath: 'data.mutations',
    summaryMappings: [
      { id: 'tjs1', label: 'Response Code', source: 'responseCode', format: 'status_rc' },
      { id: 'tjs2', label: 'Nomor Referensi', source: 'referenceNo', format: 'text' },
      { id: 'tjs3', label: 'Nama Nasabah', source: 'data.customerName', format: 'text' },
      { id: 'tjs4', label: 'Saldo Tersedia', source: 'data.availableBalance', format: 'currency' },
    ],
    outputColumns: [
      { id: 'tjc1', header: 'Tanggal', source: 'trxDate', format: 'date', align: 'left' },
      { id: 'tjc2', header: 'Kode Trx', source: 'trxCode', format: 'text', align: 'left' },
      { id: 'tjc3', header: 'Keterangan', source: 'description', format: 'text', align: 'left' },
      { id: 'tjc4', header: 'D/C', source: 'dcFlag', format: 'text', align: 'left' },
      { id: 'tjc5', header: 'Nominal', source: 'amount', format: 'currency', align: 'right' },
    ],
  },
  {
    id: 'app-http-mutasi',
    name: 'Inquiry Mutasi Rekening (HTTP JSON)',
    category: 'HTTP / REST & SOAP',
    description:
      'Mengisi body JSON bertingkat lewat form sederhana dan menampilkan array mutasi ke pola tabel rapi siap ekspor.',
    transport: 'http',
    requestFormat: 'json',
    responseFormat: 'json',
    environment: 'UAT',
    httpMethod: 'POST',
    endpoint: 'https://uat-gw.internal.local/api/v2/account/mutations',
    timeoutSec: 15,
    fields: [
      {
        id: 'h1',
        label: 'Kode Cabang',
        key: 'account.branch',
        type: 'select',
        required: true,
        defaultValue: '012',
        options: ['012|012 - KCU Sudirman', '025|025 - KC Thamrin', '040|040 - KC Surabaya'],
      },
      {
        id: 'h2',
        label: 'Nomor Rekening',
        key: 'account.number',
        type: 'number',
        required: true,
        defaultValue: '012000445511',
        placeholder: 'Akhiri 999 untuk simulasi HTTP 404',
      },
      {
        id: 'h3',
        label: 'Tanggal Mulai',
        key: 'filter.startDate',
        type: 'date',
        required: true,
        defaultValue: '2026-12-01',
      },
      {
        id: 'h4',
        label: 'Tanggal Akhir',
        key: 'filter.endDate',
        type: 'date',
        required: true,
        defaultValue: '2026-12-21',
      },
      {
        id: 'h5',
        label: 'Maksimal Baris',
        key: 'filter.limit',
        type: 'number',
        required: true,
        defaultValue: '25',
      },
      {
        id: 'h6',
        label: 'Channel Pengirim',
        key: 'meta.channel',
        type: 'select',
        required: true,
        defaultValue: 'OPS_STUDIO',
        options: ['OPS_STUDIO|OPS_STUDIO', 'TELLER|TELLER', 'BATCH|BATCH'],
      },
    ],
    outputLayout: 'summary_and_table',
    listSourcePath: 'data.mutations',
    summaryMappings: [
      { id: 'hs1', label: 'Response Code', source: 'responseCode', format: 'status_rc' },
      { id: 'hs2', label: 'Nomor Referensi', source: 'referenceNo', format: 'text' },
      { id: 'hs3', label: 'Nama Nasabah', source: 'data.customerName', format: 'text' },
      { id: 'hs4', label: 'Saldo Tersedia', source: 'data.availableBalance', format: 'currency' },
    ],
    outputColumns: [
      { id: 'hc1', header: 'Tanggal', source: 'trxDate', format: 'date', align: 'left' },
      { id: 'hc2', header: 'Kode Trx', source: 'trxCode', format: 'text', align: 'left' },
      { id: 'hc3', header: 'Keterangan', source: 'description', format: 'text', align: 'left' },
      { id: 'hc4', header: 'D/C', source: 'dcFlag', format: 'text', align: 'left' },
      { id: 'hc5', header: 'Nominal', source: 'amount', format: 'currency', align: 'right' },
      { id: 'hc6', header: 'Saldo Akhir', source: 'endingBalance', format: 'currency', align: 'right' },
    ],
  },
  {
    id: 'app-http-soap-xml',
    name: 'Inquiry Biller SOAP (HTTP XML)',
    category: 'HTTP / REST & SOAP',
    description:
      'Form kirim XML SOAP via HTTP POST lalu otomatis ekstrak node XML respon menjadi ringkasan tagihan + rincian item.',
    transport: 'http',
    requestFormat: 'xml',
    responseFormat: 'xml',
    xmlRootTag: 'BillerInquiry',
    environment: 'UAT',
    httpMethod: 'POST',
    endpoint: 'https://uat-esb.internal.local/ws/biller/inquiry',
    timeoutSec: 20,
    fields: [
      {
        id: 'sx1',
        label: 'Kode Cabang',
        key: 'Header.BranchCode',
        type: 'select',
        required: true,
        defaultValue: '012',
        options: ['012|012 - KCU Sudirman', '025|025 - KC Thamrin'],
      },
      {
        id: 'sx2',
        label: 'ID Pelanggan / VA',
        key: 'Body.VirtualAccount',
        type: 'number',
        required: true,
        defaultValue: '700188990011',
      },
      {
        id: 'sx3',
        label: 'Nominal Bayar',
        key: 'Body.Amount',
        type: 'number',
        required: true,
        defaultValue: '2150000',
      },
    ],
    outputLayout: 'summary_and_table',
    listSourcePath: 'Response.Body.Items.Item',
    summaryMappings: [
      { id: 'sxs1', label: 'Status SOAP', source: 'Response.Header.RC', format: 'status_rc' },
      { id: 'sxs2', label: 'Ref ESB', source: 'Response.Header.ReferenceNo', format: 'text' },
      { id: 'sxs3', label: 'Nama Pelanggan', source: 'Response.Body.CustomerName', format: 'text' },
      { id: 'sxs4', label: 'Total Tagihan', source: 'Response.Body.TotalAmount', format: 'currency' },
    ],
    outputColumns: [
      { id: 'sxc1', header: 'Kode Tagihan', source: 'BillCode', format: 'text', align: 'left' },
      { id: 'sxc2', header: 'Deskripsi', source: 'Description', format: 'text', align: 'left' },
      { id: 'sxc3', header: 'Jatuh Tempo', source: 'DueDate', format: 'date', align: 'left' },
      { id: 'sxc4', header: 'Nominal', source: 'Amount', format: 'currency', align: 'right' },
    ],
  },
];
