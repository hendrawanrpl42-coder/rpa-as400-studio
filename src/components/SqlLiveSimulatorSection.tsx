import { useMemo, useRef, useState } from 'react';
import {
  AlertTriangle,
  Check,
  CheckCircle2,
  Copy,
  Database,
  Download,
  FileSpreadsheet,
  GitCommitHorizontal,
  KeyRound,
  Play,
  Plus,
  RotateCcw,
  Search,
  ShieldAlert,
  Sparkles,
  Trash2,
  Undo2,
  X,
  XCircle,
} from 'lucide-react';

interface DemoRow {
  ID: number;
  KODE_ITEM: string;
  NAMA: string;
  CABANG: string;
  NILAI: number;
  STATUS: string;
}

const INITIAL_ROWS: DemoRow[] = [
  { ID: 1, KODE_ITEM: '00012345', NAMA: 'BUDI SANTOSO', CABANG: '012', NILAI: 1500000, STATUS: 'AKTIF' },
  { ID: 2, KODE_ITEM: '00067890', NAMA: 'SITI AMINAH', CABANG: '012', NILAI: 2750000, STATUS: 'AKTIF' },
  { ID: 3, KODE_ITEM: '00099901', NAMA: 'ANDI WIJAYA', CABANG: '025', NILAI: 950000, STATUS: 'PENDING' },
  { ID: 4, KODE_ITEM: '00044120', NAMA: 'DEWI LESTARI', CABANG: '025', NILAI: 4100000, STATUS: 'AKTIF' },
  { ID: 5, KODE_ITEM: '00088005', NAMA: 'RUDI HARTONO', CABANG: '012', NILAI: 625000, STATUS: 'PENDING' },
];

const ALL_COLUMNS: Array<keyof DemoRow> = ['ID', 'KODE_ITEM', 'NAMA', 'CABANG', 'NILAI', 'STATUS'];

type SqlMode = 'query' | 'modify' | 'tx';
type ExportFmt = 'csv' | 'json' | 'txt' | 'xlsx';
type SimView = 'playground' | 'five-card';

interface ExtractRule {
  id: string;
  varName: string;
  rowSpec: string;
  colName: string;
}

interface QueryEvalResult {
  ok: boolean;
  mode: SqlMode;
  columns: string[];
  rows: Array<Record<string, string | number>>;
  affected: number;
  runStatus: string;
  durationMs: number;
  sqlstate?: string;
  sqlcode?: string;
  error?: string;
  resolvedSql: string;
  nextTable?: DemoRow[];
}

const RUNTIME_VAR_DEFS = [
  { name: 'CABANG', defaultValue: '012' },
  { name: 'KODE_ITEM', defaultValue: '00012345' },
  { name: 'STATUS_BARU', defaultValue: 'VERIFIED' },
  { name: 'NILAI_MIN', defaultValue: '1000000' },
];

const DEFAULT_SQL_BY_MODE: Record<SqlMode, string> = {
  query: "SELECT ID, KODE_ITEM, NAMA, CABANG, NILAI, STATUS\nFROM MASTER_DATA\nWHERE CABANG = '[CABANG]'\nORDER BY ID ASC",
  modify: "INSERT INTO MASTER_DATA (ID, KODE_ITEM, NAMA, CABANG, NILAI, STATUS)\nVALUES (6, '00055555', 'NINA KARTIKA', '[CABANG]', 3200000, 'BARU')",
  tx: '',
};

function interpolateVars(sql: string, vars: Record<string, string>): string {
  return sql.replace(/\[([A-Za-z0-9_]+)\]/g, (m, k) => (k in vars ? vars[k] : m));
}

function detectDanger(sql: string): string | null {
  const s = sql.replace(/--[^\n]*/g, ' ').replace(/\/\*[\s\S]*?\*\//g, ' ').trim();
  const up = s.toUpperCase();
  if (/\b(DROP|TRUNCATE)\b/.test(up)) {
    return 'Perintah DROP / TRUNCATE terdeteksi — operasi ini menghapus struktur atau seluruh isi tabel.';
  }
  if (/^\s*UPDATE\b/.test(up) && !/\bWHERE\b/.test(up)) {
    return 'UPDATE tanpa klausa WHERE terdeteksi — seluruh baris di tabel akan berubah!';
  }
  if (/^\s*DELETE\b/.test(up) && !/\bWHERE\b/.test(up)) {
    return 'DELETE tanpa klausa WHERE terdeteksi — seluruh baris di tabel akan terhapus!';
  }
  return null;
}

function formatSqlPretty(sql: string): string {
  return sql
    .replace(/\s+/g, ' ')
    .replace(/\s+(FROM|WHERE|ORDER BY|GROUP BY|SET|VALUES|FETCH FIRST|LIMIT|AND)\s+/gi, '\n$1 ')
    .trim();
}

function matchCondition(row: DemoRow, condRaw: string): boolean {
  const parts = condRaw.split(/\s+AND\s+/i).map((p) => p.trim()).filter(Boolean);
  for (const part of parts) {
    const m = /^([A-Za-z0-9_]+)\s*(=|!=|<>|>=|<=|>|<)\s*(.+)$/.exec(part);
    if (!m) continue;
    const col = m[1].toUpperCase() as keyof DemoRow;
    const op = m[2];
    let rawVal = m[3].trim();
    const isQuoted =
      (rawVal.startsWith("'") && rawVal.endsWith("'")) ||
      (rawVal.startsWith('"') && rawVal.endsWith('"'));
    if (isQuoted) rawVal = rawVal.slice(1, -1);
    const cellVal = row[col];
    if (cellVal === undefined) return false;
    const numCell = typeof cellVal === 'number' ? cellVal : Number(cellVal);
    const numTarget = !isQuoted && rawVal !== '' && !Number.isNaN(Number(rawVal)) ? Number(rawVal) : NaN;
    const useNum = typeof cellVal === 'number' && !Number.isNaN(numTarget);
    const left = useNum ? numCell : String(cellVal);
    const right = useNum ? numTarget : rawVal;
    if (op === '=' && !(left === right)) return false;
    if ((op === '!=' || op === '<>') && !(left !== right)) return false;
    if (op === '>' && !(left > right)) return false;
    if (op === '>=' && !(left >= right)) return false;
    if (op === '<' && !(left < right)) return false;
    if (op === '<=' && !(left <= right)) return false;
  }
  return true;
}

function evaluateDemoSql(
  sqlRaw: string,
  mode: SqlMode,
  table: DemoRow[],
  vars: Record<string, string>,
  dryRun: boolean
): QueryEvalResult {
  const t0 = performance.now();
  const resolvedSql = interpolateVars(sqlRaw, vars).trim();
  const cleaned = resolvedSql.replace(/;+$/, '').trim();
  const upper = cleaned.toUpperCase();

  if (!cleaned) {
    return {
      ok: false,
      mode,
      columns: [],
      rows: [],
      affected: 0,
      runStatus: 'ERROR',
      durationMs: 1,
      sqlstate: '42601',
      sqlcode: '-104',
      error: 'Script SQL kosong. Tulis perintah SQL terlebih dahulu.',
      resolvedSql,
    };
  }

  if (mode === 'query') {
    if (!/^(SELECT|WITH|VALUES)\b/.test(upper)) {
      return {
        ok: false,
        mode,
        columns: [],
        rows: [],
        affected: 0,
        runStatus: 'BLOCKED',
        durationMs: 2,
        sqlstate: '42501',
        sqlcode: '-551',
        error: 'Mode Query (SELECT) bersifat Read-Only. Ubah mode ke Execute untuk INSERT / UPDATE / DELETE.',
        resolvedSql,
      };
    }

    const selMatch = /^SELECT\s+([\s\S]+?)\s+FROM\s+([A-Za-z0-9_.]+)/i.exec(cleaned);
    if (!selMatch) {
      return {
        ok: false,
        mode,
        columns: [],
        rows: [],
        affected: 0,
        runStatus: 'ERROR',
        durationMs: 2,
        sqlstate: '42601',
        sqlcode: '-104',
        error: "Sintaks SELECT tidak valid. Contoh: SELECT * FROM MASTER_DATA WHERE CABANG = '012'",
        resolvedSql,
      };
    }

    const colSpec = selMatch[1].trim();
    const tblName = selMatch[2].toUpperCase();
    if (!tblName.endsWith('MASTER_DATA')) {
      return {
        ok: false,
        mode,
        columns: [],
        rows: [],
        affected: 0,
        runStatus: 'ERROR',
        durationMs: 3,
        sqlstate: '42704',
        sqlcode: '-204',
        error: `Tabel "${selMatch[2]}" tidak ditemukan di database simulasi. Gunakan tabel MASTER_DATA.`,
        resolvedSql,
      };
    }

    const cols =
      colSpec === '*'
        ? [...ALL_COLUMNS]
        : colSpec
            .split(',')
            .map((c) => c.trim().toUpperCase())
            .filter(Boolean);

    const invalidCol = cols.find((c) => !ALL_COLUMNS.includes(c as keyof DemoRow));
    if (invalidCol) {
      return {
        ok: false,
        mode,
        columns: [],
        rows: [],
        affected: 0,
        runStatus: 'ERROR',
        durationMs: 2,
        sqlstate: '42703',
        sqlcode: '-206',
        error: `Kolom "${invalidCol}" tidak ditemukan pada MASTER_DATA. Kolom tersedia: ${ALL_COLUMNS.join(', ')}.`,
        resolvedSql,
      };
    }

    let working = [...table];
    const whereMatch = /\bWHERE\s+([\s\S]+?)(?=\bORDER BY\b|\bFETCH FIRST\b|\bLIMIT\b|$)/i.exec(cleaned);
    if (whereMatch) {
      working = working.filter((r) => matchCondition(r, whereMatch[1].trim()));
    }

    const orderMatch = /\bORDER BY\s+([A-Za-z0-9_]+)(?:\s+(ASC|DESC))?/i.exec(cleaned);
    if (orderMatch) {
      const oCol = orderMatch[1].toUpperCase() as keyof DemoRow;
      const desc = (orderMatch[2] || 'ASC').toUpperCase() === 'DESC';
      if (ALL_COLUMNS.includes(oCol)) {
        working.sort((a, b) => {
          const av = a[oCol];
          const bv = b[oCol];
          if (av < bv) return desc ? 1 : -1;
          if (av > bv) return desc ? -1 : 1;
          return 0;
        });
      }
    }

    const limitMatch = /(?:\bFETCH FIRST\s+(\d+)\s+ROWS?\s+ONLY\b|\bLIMIT\s+(\d+)\b)/i.exec(cleaned);
    if (limitMatch) {
      const lim = Number.parseInt(limitMatch[1] || limitMatch[2], 10);
      if (Number.isFinite(lim) && lim >= 0) working = working.slice(0, lim);
    }

    const projected = working.map((r) => {
      const out: Record<string, string | number> = {};
      for (const c of cols) {
        out[c] = r[c as keyof DemoRow];
      }
      return out;
    });

    return {
      ok: true,
      mode,
      columns: cols,
      rows: projected,
      affected: projected.length,
      runStatus: 'READ_ONLY',
      durationMs: Math.max(4, Math.round(performance.now() - t0) + 6),
      resolvedSql,
    };
  }

  // EXECUTE MODE (INSERT / UPDATE / DELETE)
  if (upper.startsWith('UPDATE ')) {
    const updMatch = /^UPDATE\s+([A-Za-z0-9_.]+)\s+SET\s+([\s\S]+?)(?:\s+WHERE\s+([\s\S]+))?$/i.exec(cleaned);
    if (!updMatch || !updMatch[1].toUpperCase().endsWith('MASTER_DATA')) {
      return {
        ok: false,
        mode,
        columns: [],
        rows: [],
        affected: 0,
        runStatus: 'ROLLED_BACK',
        durationMs: 3,
        sqlstate: '42601',
        sqlcode: '-104',
        error: "Format UPDATE tidak dikenali. Contoh: UPDATE MASTER_DATA SET STATUS = 'VERIFIED' WHERE KODE_ITEM = '00012345'",
        resolvedSql,
      };
    }

    const assignments = updMatch[2]
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
    const parsedAssign: Array<{ col: keyof DemoRow; val: string | number }> = [];
    for (const pair of assignments) {
      const pm = /^([A-Za-z0-9_]+)\s*=\s*(.+)$/.exec(pair);
      if (!pm) continue;
      const col = pm[1].toUpperCase() as keyof DemoRow;
      if (!ALL_COLUMNS.includes(col)) {
        return {
          ok: false,
          mode,
          columns: [],
          rows: [],
          affected: 0,
          runStatus: 'ROLLED_BACK',
          durationMs: 3,
          sqlstate: '42703',
          sqlcode: '-206',
          error: `Kolom "${col}" tidak ada di MASTER_DATA.`,
          resolvedSql,
        };
      }
      let v = pm[2].trim();
      const quoted = (v.startsWith("'") && v.endsWith("'")) || (v.startsWith('"') && v.endsWith('"'));
      if (quoted) v = v.slice(1, -1);
      parsedAssign.push({ col, val: col === 'NILAI' || col === 'ID' ? Number(v) || 0 : v });
    }

    const whereExpr = updMatch[3]?.trim();
    let affected = 0;
    const nextTable = table.map((row) => {
      if (!whereExpr || matchCondition(row, whereExpr)) {
        affected += 1;
        const copy = { ...row };
        for (const a of parsedAssign) {
          (copy as unknown as Record<string, string | number>)[a.col] = a.val;
        }
        return copy;
      }
      return row;
    });

    return {
      ok: true,
      mode,
      columns: [],
      rows: [],
      affected,
      runStatus: dryRun ? 'ROLLED_BACK (DRY-RUN)' : 'COMMITTED',
      durationMs: Math.max(5, Math.round(performance.now() - t0) + 7),
      resolvedSql,
      nextTable: dryRun ? undefined : nextTable,
    };
  }

  if (upper.startsWith('INSERT ')) {
    const insMatch =
      /^INSERT\s+INTO\s+([A-Za-z0-9_.]+)\s*\(([^)]+)\)\s*VALUES\s*\(([^)]+)\)$/i.exec(cleaned);
    if (!insMatch || !insMatch[1].toUpperCase().endsWith('MASTER_DATA')) {
      return {
        ok: false,
        mode,
        columns: [],
        rows: [],
        affected: 0,
        runStatus: 'ROLLED_BACK',
        durationMs: 3,
        sqlstate: '42601',
        sqlcode: '-104',
        error: 'Format INSERT tidak valid. Gunakan: INSERT INTO MASTER_DATA (ID, KODE_ITEM, NAMA, CABANG, NILAI, STATUS) VALUES (...)',
        resolvedSql,
      };
    }
    const cols = insMatch[2].split(',').map((c) => c.trim().toUpperCase());
    const vals = insMatch[3].split(',').map((v) => {
      const t = v.trim();
      if ((t.startsWith("'") && t.endsWith("'")) || (t.startsWith('"') && t.endsWith('"'))) {
        return t.slice(1, -1);
      }
      return t;
    });
    const newRow: DemoRow = {
      ID: table.length + 1,
      KODE_ITEM: '00000000',
      NAMA: '-',
      CABANG: '012',
      NILAI: 0,
      STATUS: 'BARU',
    };
    cols.forEach((c, idx) => {
      const val = vals[idx] ?? '';
      if (c === 'ID' || c === 'NILAI') {
        newRow[c] = Number(val) || 0;
      } else if (ALL_COLUMNS.includes(c as keyof DemoRow)) {
        (newRow as unknown as Record<string, string | number>)[c] = val;
      }
    });

    const dup = table.find((r) => r.KODE_ITEM === newRow.KODE_ITEM || r.ID === newRow.ID);
    if (dup) {
      return {
        ok: false,
        mode,
        columns: [],
        rows: [],
        affected: 0,
        runStatus: 'ROLLED_BACK',
        durationMs: 4,
        sqlstate: '23505',
        sqlcode: '-803',
        error: `Duplicate key violation: ID=${newRow.ID} atau KODE_ITEM='${newRow.KODE_ITEM}' sudah ada di MASTER_DATA.`,
        resolvedSql,
      };
    }

    return {
      ok: true,
      mode,
      columns: [],
      rows: [],
      affected: 1,
      runStatus: dryRun ? 'ROLLED_BACK (DRY-RUN)' : 'COMMITTED',
      durationMs: Math.max(5, Math.round(performance.now() - t0) + 8),
      resolvedSql,
      nextTable: dryRun ? undefined : [...table, newRow],
    };
  }

  if (upper.startsWith('DELETE ')) {
    const delMatch = /^DELETE\s+FROM\s+([A-Za-z0-9_.]+)(?:\s+WHERE\s+([\s\S]+))?$/i.exec(cleaned);
    if (!delMatch || !delMatch[1].toUpperCase().endsWith('MASTER_DATA')) {
      return {
        ok: false,
        mode,
        columns: [],
        rows: [],
        affected: 0,
        runStatus: 'ROLLED_BACK',
        durationMs: 3,
        sqlstate: '42601',
        sqlcode: '-104',
        error: "Format DELETE tidak valid. Contoh: DELETE FROM MASTER_DATA WHERE KODE_ITEM = '00088005'",
        resolvedSql,
      };
    }
    const whereExpr = delMatch[2]?.trim();
    const kept: DemoRow[] = [];
    let affected = 0;
    for (const r of table) {
      if (!whereExpr || matchCondition(r, whereExpr)) {
        affected += 1;
      } else {
        kept.push(r);
      }
    }
    return {
      ok: true,
      mode,
      columns: [],
      rows: [],
      affected,
      runStatus: dryRun ? 'ROLLED_BACK (DRY-RUN)' : 'COMMITTED',
      durationMs: Math.max(4, Math.round(performance.now() - t0) + 6),
      resolvedSql,
      nextTable: dryRun ? undefined : kept,
    };
  }

  return {
    ok: false,
    mode,
    columns: [],
    rows: [],
    affected: 0,
    runStatus: 'ROLLED_BACK',
    durationMs: 2,
    sqlstate: '42601',
    sqlcode: '-104',
    error: 'Perintah Execute yang didukung simulator browser: INSERT INTO, UPDATE, DELETE FROM pada MASTER_DATA.',
    resolvedSql,
  };
}

interface FiveCardStepLog {
  card: string;
  label: string;
  sql: string;
  status: 'PENDING' | 'OK' | 'FAIL' | 'COMMITTED' | 'ROLLED_BACK';
  note: string;
}

export function SqlLiveSimulatorSection() {
  const [simView, setSimView] = useState<SimView>('playground');
  const [dbRows, setDbRows] = useState<DemoRow[]>(() => INITIAL_ROWS.map((r) => ({ ...r })));

  // Simple SQL Card State (mirrors Studio UI v22.19)
  const [mode, setMode] = useState<SqlMode>('query');
  const [groupAction, setGroupAction] = useState<'begin' | 'commit' | 'rollback'>('begin');
  const [hostIp, setHostIp] = useState('10.20.2.10');
  const [authAlias, setAuthAlias] = useState('HENDRAWAN');
  const [libraryName, setLibraryName] = useState('MYLIB');
  const [loginStatus, setLoginStatus] = useState<{ ok: boolean; msg: string } | null>(null);
  const [sqlText, setSqlText] = useState(DEFAULT_SQL_BY_MODE.query);
  const [enableExport, setEnableExport] = useState(false);
  const [exportFmt, setExportFmt] = useState<ExportFmt>('csv');
  const [exportPath, setExportPath] = useState('data/report_sql.csv');

  const [runtimeVars, setRuntimeVars] = useState<Record<string, string>>({
    CABANG: '012',
    KODE_ITEM: '00012345',
    STATUS_BARU: 'VERIFIED',
    NILAI_MIN: '1000000',
  });

  const [showVarAC, setShowVarAC] = useState(false);
  const sqlInputRef = useRef<HTMLTextAreaElement | null>(null);

  const [result, setResult] = useState<QueryEvalResult | null>(() =>
    evaluateDemoSql(
      DEFAULT_SQL_BY_MODE.query,
      'query',
      INITIAL_ROWS,
      { CABANG: '012', KODE_ITEM: '00012345', STATUS_BARU: 'VERIFIED', NILAI_MIN: '1000000' },
      false
    )
  );
  const [gridFilter, setGridFilter] = useState('');
  const [selectedCell, setSelectedCell] = useState<{ rowNum: number; col: string; value: string } | null>(null);
  const [selectedCol, setSelectedCol] = useState<string | null>(null);
  const [extractRules, setExtractRules] = useState<ExtractRule[]>([
    { id: 'r1', varName: 'FIRST_KODE', rowSpec: '1', colName: 'KODE_ITEM' },
    { id: 'r2', varName: 'ALL_NAMA', rowSpec: '*', colName: 'NAMA' },
  ]);
  const [activeGuideTab, setActiveGuideTab] = useState<'row1' | 'foreach' | 'cell' | 'export'>('row1');
  const [copiedToken, setCopiedToken] = useState<string>('');
  const [modifyModalOpen, setModifyModalOpen] = useState(false);

  // 5-Card Group Demo State
  const [simErrorCard5, setSimErrorCard5] = useState(true);
  const [fiveCardLogs, setFiveCardLogs] = useState<FiveCardStepLog[]>([]);
  const [fiveCardBefore, setFiveCardBefore] = useState<DemoRow[] | null>(null);
  const [fiveCardAfter, setFiveCardAfter] = useState<DemoRow[] | null>(null);
  const [fiveCardOutcome, setFiveCardOutcome] = useState<'IDLE' | 'COMMITTED' | 'ROLLED_BACK'>('IDLE');

  const lineCount = Math.max(4, sqlText.split('\n').length);

  const copyToken = async (txt: string) => {
    try {
      await navigator.clipboard.writeText(txt);
    } catch {
      // ignore if restricted
    }
    setCopiedToken(txt);
    window.setTimeout(() => setCopiedToken(''), 1700);
  };

  const handleModeSwitch = (next: SqlMode) => {
    setMode(next);
    setSelectedCell(null);
    setSelectedCol(null);
    if (next !== 'tx') {
      setSqlText(DEFAULT_SQL_BY_MODE[next]);
    }
  };

  const handleTestLogin = () => {
    if (!hostIp.trim()) {
      setLoginStatus({ ok: false, msg: 'Host / IP AS400 belum diisi.' });
      return;
    }
    if (!authAlias.trim()) {
      setLoginStatus({ ok: false, msg: 'Pilih Login (Auth Vault User & Password) dulu.' });
      return;
    }
    setLoginStatus({
      ok: true,
      msg: `Login DB2 OK -> ${hostIp.trim()} (User Vault: ${authAlias}${libraryName.trim() ? ` · Library: ${libraryName.trim()}` : ''})`,
    });
  };

  const handleSqlKeyUp = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === '[') {
      setShowVarAC(true);
    } else if (e.key === 'Escape' || e.key === ']') {
      setShowVarAC(false);
    }
  };

  const insertVarToken = (varName: string) => {
    const el = sqlInputRef.current;
    if (!el) {
      setSqlText((prev) => `${prev}[${varName}]`);
      setShowVarAC(false);
      return;
    }
    const start = el.selectionStart ?? sqlText.length;
    const end = el.selectionEnd ?? sqlText.length;
    const before = sqlText.slice(0, start);
    const after = sqlText.slice(end);
    const alreadyBracket = before.endsWith('[');
    const insert = alreadyBracket ? `${varName}]` : `[${varName}]`;
    setSqlText(before + insert + after);
    setShowVarAC(false);
    window.requestAnimationFrame(() => {
      el.focus();
      const pos = before.length + insert.length;
      el.setSelectionRange(pos, pos);
    });
  };

  const handleLiveTestClick = () => {
    if (!hostIp.trim() || !authAlias.trim()) {
      setResult({
        ok: false,
        mode,
        columns: [],
        rows: [],
        affected: 0,
        runStatus: 'LOGIN_REQ',
        durationMs: 1,
        sqlstate: 'LOGIN_REQ',
        sqlcode: '',
        error: 'Host / IP AS400 & Login (Auth Vault) wajib diisi terlebih dahulu sebelum menjalankan SQL.',
        resolvedSql: '',
      });
      return;
    }
    if (mode === 'tx') {
      setResult({
        ok: true,
        mode: 'tx',
        columns: [],
        rows: [],
        affected: 0,
        runStatus: groupAction === 'begin' ? 'IN_GROUP' : groupAction === 'commit' ? 'COMMITTED' : 'ROLLED_BACK',
        durationMs: 4,
        resolvedSql: `-- GROUP ${groupAction.toUpperCase()}`,
      });
      return;
    }
    if (mode === 'modify') {
      setModifyModalOpen(true);
      return;
    }
    const ev = evaluateDemoSql(sqlText, 'query', dbRows, runtimeVars, false);
    setResult(ev);
    setSelectedCell(null);
    setSelectedCol(null);
  };

  const executeModifyFromModal = (dryRun: boolean) => {
    setModifyModalOpen(false);
    const ev = evaluateDemoSql(sqlText, 'modify', dbRows, runtimeVars, dryRun);
    if (ev.ok && !dryRun && ev.nextTable) {
      setDbRows(ev.nextTable);
    }
    setResult(ev);
  };

  const addExtractRule = (rowSpec: string, colName: string) => {
    const varName = rowSpec === '*' ? `LIST_${colName}` : `R${rowSpec}_${colName}`;
    setExtractRules((prev) => [
      ...prev,
      { id: `rule_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`, varName, rowSpec, colName },
    ]);
    copyToken(`[${varName}]`);
  };

  const triggerRealExportDownload = () => {
    if (!result || !result.ok || result.rows.length === 0) return;
    const cols = result.columns;
    let content = '';
    let mime = 'text/plain;charset=utf-8';
    let ext = exportFmt;
    if (exportFmt === 'csv' || exportFmt === 'xlsx') {
      const esc = (v: unknown) => `"${String(v ?? '').replace(/"/g, '""')}"`;
      const lines = [cols.map(esc).join(','), ...result.rows.map((r) => cols.map((c) => esc(r[c])).join(','))];
      content = '\uFEFF' + lines.join('\r\n');
      mime = 'text/csv;charset=utf-8';
      ext = 'csv';
    } else if (exportFmt === 'json') {
      content = JSON.stringify(result.rows, null, 2);
      mime = 'application/json;charset=utf-8';
    } else {
      const lines = [cols.join('\t'), ...result.rows.map((r) => cols.map((c) => String(r[c] ?? '')).join('\t'))];
      content = lines.join('\r\n');
    }
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    const baseName = exportPath.split(/[\\/]/).pop() || `report_sql.${ext}`;
    a.href = url;
    a.download = exportFmt === 'xlsx' ? baseName.replace(/\.xlsx$/i, '.csv') : baseName;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  };

  const filteredGridRows = useMemo(() => {
    if (!result || !result.ok) return [];
    const q = gridFilter.trim().toLowerCase();
    return result.rows
      .map((row, idx) => ({ rowNum: idx + 1, row }))
      .filter(({ row }) => {
        if (!q) return true;
        return Object.values(row).some((v) => String(v ?? '').toLowerCase().includes(q));
      });
  }, [result, gridFilter]);

  // Run 5-Card Group Mode Demo (Commit All vs Rollback All)
  const runFiveCardDemo = () => {
    const beforeSnapshot = dbRows.map((r) => ({ ...r }));
    let working = dbRows.map((r) => ({ ...r }));
    const logs: FiveCardStepLog[] = [
      {
        card: 'Begin Group',
        label: 'SQL (DB2) — Group Control: Begin Group',
        sql: 'BEGIN GROUP (1 sesi DB2 persisten dibuka)',
        status: 'OK',
        note: 'Auto-commit ditahan. Semua kartu SQL di bawah masuk 1 grup sesi yang sama.',
      },
    ];

    const steps = [
      {
        card: 'Kartu #1',
        label: 'SQL Execute — Update Baris ID=1',
        sql: "UPDATE MASTER_DATA SET STATUS = 'STEP1_OK' WHERE ID = 1",
      },
      {
        card: 'Kartu #2',
        label: 'SQL Execute — Update Baris ID=2',
        sql: "UPDATE MASTER_DATA SET STATUS = 'STEP2_OK' WHERE ID = 2",
      },
      {
        card: 'Kartu #3',
        label: 'SQL Execute — Update Baris ID=3',
        sql: "UPDATE MASTER_DATA SET STATUS = 'STEP3_OK' WHERE ID = 3",
      },
      {
        card: 'Kartu #4',
        label: 'SQL Execute — Insert Baris ID=6',
        sql: "INSERT INTO MASTER_DATA (ID, KODE_ITEM, NAMA, CABANG, NILAI, STATUS) VALUES (6, '00060001', 'DATA BARU 4', '012', 500000, 'STEP4_OK')",
      },
      {
        card: 'Kartu #5',
        label: simErrorCard5
          ? 'SQL Execute — Insert Duplicate Key (Simulasi Gagal!)'
          : 'SQL Execute — Insert Baris ID=7 (Sukses)',
        sql: simErrorCard5
          ? "INSERT INTO MASTER_DATA (ID, KODE_ITEM, NAMA, CABANG, NILAI, STATUS) VALUES (7, '00012345', 'DUPLIKAT GAGAL', '012', 100000, 'ERR')"
          : "INSERT INTO MASTER_DATA (ID, KODE_ITEM, NAMA, CABANG, NILAI, STATUS) VALUES (7, '00070001', 'DATA BARU 5', '012', 850000, 'STEP5_OK')",
      },
    ];

    let allOk = true;
    for (const st of steps) {
      const ev = evaluateDemoSql(st.sql, 'modify', working, runtimeVars, false);
      if (ev.ok && ev.nextTable) {
        working = ev.nextTable;
        logs.push({
          card: st.card,
          label: st.label,
          sql: st.sql,
          status: 'OK',
          note: `OK (${ev.affected} baris terpengaruh — masih pending di sesi grup, belum permanen)`,
        });
      } else {
        allOk = false;
        logs.push({
          card: st.card,
          label: st.label,
          sql: st.sql,
          status: 'FAIL',
          note: `GAGAL [${ev.sqlstate}/${ev.sqlcode}]: ${ev.error}`,
        });
        break;
      }
    }

    if (allOk) {
      logs.push({
        card: 'IF [SQL_OK] → Commit Group',
        label: 'SQL (DB2) — Group Control: Commit Group',
        sql: 'COMMIT GROUP',
        status: 'COMMITTED',
        note: 'Semua 5 kartu sukses! Seluruh perubahan Kartu #1 s/d #5 disimpan permanen ke DB2 sekaligus.',
      });
      setDbRows(working);
      setFiveCardBefore(beforeSnapshot);
      setFiveCardAfter(working);
      setFiveCardOutcome('COMMITTED');
    } else {
      logs.push({
        card: 'ELSE → Rollback Group',
        label: 'SQL (DB2) — Group Control: Rollback Group',
        sql: 'ROLLBACK GROUP',
        status: 'ROLLED_BACK',
        note: 'Kartu #5 gagal! Perubahan Kartu #1, #2, #3, dan #4 dibatalkan 100% — tabel kembali persis seperti semula.',
      });
      setFiveCardBefore(beforeSnapshot);
      setFiveCardAfter(beforeSnapshot);
      setFiveCardOutcome('ROLLED_BACK');
    }
    setFiveCardLogs(logs);
  };

  const resetDemoDatabase = () => {
    const fresh = INITIAL_ROWS.map((r) => ({ ...r }));
    setDbRows(fresh);
    setFiveCardLogs([]);
    setFiveCardBefore(null);
    setFiveCardAfter(null);
    setFiveCardOutcome('IDLE');
    if (mode === 'query') {
      setResult(evaluateDemoSql(sqlText, 'query', fresh, runtimeVars, false));
    }
  };

  const dangerMsg = mode === 'modify' ? detectDanger(sqlText) : null;
  const firstRow = result && result.ok && result.rows.length > 0 ? result.rows[0] : null;

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold tracking-wide text-blue-700 uppercase">
            <Database className="h-3.5 w-3.5" />
            <span>Simulasi Live SQL (DB2) · Versi Ringkas &amp; General</span>
          </div>
          <h1 className="mt-1 text-xl font-bold tracking-tight text-slate-900">
            Kartu SQL Sederhana: Login IP/User, Tulis SQL, &amp; Mode Group Commit/Rollback
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Isi <b>Host / IP + Login Vault</b> langsung di kartu (bukan di Advanced), tulis SQL bebas untuk <i>Query</i>{' '}
            atau <i>Execute</i> (berdiri sendiri maupun digabung dalam <b>Mode Group</b> dengan <b>Begin / Commit / Rollback</b>).
          </p>
        </div>

        <button
          type="button"
          onClick={resetDemoDatabase}
          className="inline-flex shrink-0 cursor-pointer items-center gap-1.5 rounded-md border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
        >
          <RotateCcw className="h-3.5 w-3.5" />
          <span>Reset Tabel Demo</span>
        </button>
      </div>

      {/* Sub-tab Switcher */}
      <div className="flex flex-wrap items-center gap-2 border-b border-slate-200 pb-3">
        <button
          type="button"
          onClick={() => setSimView('playground')}
          className={`inline-flex cursor-pointer items-center gap-2 rounded-md px-3.5 py-2 text-xs font-semibold transition-colors ${
            simView === 'playground'
              ? 'bg-slate-900 text-white'
              : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
          }`}
        >
          <Play className="h-3.5 w-3.5" />
          <span>1. Playground Kartu SQL &amp; Data Grid</span>
        </button>
        <button
          type="button"
          onClick={() => setSimView('five-card')}
          className={`inline-flex cursor-pointer items-center gap-2 rounded-md px-3.5 py-2 text-xs font-semibold transition-colors ${
            simView === 'five-card'
              ? 'bg-slate-900 text-white'
              : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
          }`}
        >
          <GitCommitHorizontal className="h-3.5 w-3.5" />
          <span>2. Simulasi 5 Kartu Mode Group (Commit / Rollback)</span>
        </button>
        {copiedToken && (
          <span className="ml-auto inline-flex items-center gap-1.5 rounded-md border border-emerald-200 bg-emerald-50 px-2.5 py-1 font-mono text-xs font-semibold text-emerald-700">
            <Check className="h-3.5 w-3.5" />
            Disalin: {copiedToken}
          </span>
        )}
      </div>

      {simView === 'playground' ? (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          {/* LEFT: Simple SQL Card */}
          <div className="space-y-4 lg:col-span-7">
            <section className="overflow-hidden rounded-lg border border-slate-200 bg-white shadow-xs">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 bg-slate-50 px-4 py-3">
                <div className="flex items-center gap-2">
                  <span className="rounded bg-blue-700 px-2 py-0.5 font-mono text-[11px] font-bold text-white">
                    SQL (DB2)
                  </span>
                  <span className="text-xs font-semibold text-slate-800">
                    {mode === 'query'
                      ? 'Query (SELECT)'
                      : mode === 'modify'
                        ? 'Execute (INSERT / UPDATE / DELETE)'
                        : 'Group Control (Begin / Commit / Rollback)'}
                  </span>
                </div>
                <button
                  type="button"
                  onClick={handleLiveTestClick}
                  className="inline-flex cursor-pointer items-center gap-1.5 rounded-md bg-emerald-700 px-3 py-1.5 text-xs font-semibold text-white transition-colors hover:bg-emerald-800"
                >
                  <Play className="h-3.5 w-3.5" />
                  <span>Live Test</span>
                </button>
              </div>

              <div className="space-y-4 p-4">
                {/* Row 1: SQL Mode */}
                <div>
                  <label className="mb-1 block text-[11px] font-semibold tracking-wide text-slate-600 uppercase">
                    SQL Mode
                  </label>
                  <select
                    value={mode}
                    onChange={(e) => handleModeSwitch(e.target.value as SqlMode)}
                    className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-2 text-xs font-medium text-slate-900 focus:border-blue-600 focus:outline-none"
                  >
                    <option value="query">Query (SELECT)</option>
                    <option value="modify">Execute (INSERT / UPDATE / DELETE)</option>
                    <option value="tx">Group Control (Begin / Commit / Rollback)</option>
                  </select>
                </div>

                {/* Row 2: Direct Server & Login (Always Visible!) */}
                <div className="rounded-md border border-slate-200 bg-slate-50 p-3">
                  <div className="mb-2 flex items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-1.5 text-[11px] font-bold tracking-wide text-slate-700 uppercase">
                      <KeyRound className="h-3.5 w-3.5 text-blue-700" />
                      Server &amp; Login DB2 (Langsung di Kartu)
                    </span>
                    <button
                      type="button"
                      onClick={handleTestLogin}
                      className="cursor-pointer rounded border border-blue-300 bg-white px-2.5 py-1 text-[11px] font-semibold text-blue-800 hover:bg-blue-50"
                    >
                      Test Login
                    </button>
                  </div>
                  <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-3">
                    <div>
                      <label className="mb-1 block text-[11px] font-medium text-slate-600">Host / IP (AS400)</label>
                      <input
                        type="text"
                        value={hostIp}
                        onChange={(e) => setHostIp(e.target.value)}
                        placeholder="10.20.2.10"
                        className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs text-slate-900"
                      />
                    </div>
                    <div>
                      <label className="mb-1 block text-[11px] font-medium text-slate-600">Login (Auth Vault)</label>
                      <select
                        value={authAlias}
                        onChange={(e) => setAuthAlias(e.target.value)}
                        className="w-full rounded border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-900"
                      >
                        <option value="">-- Pilih Auth Vault --</option>
                        <option value="HENDRAWAN">HENDRAWAN (User &amp; Pass)</option>
                        <option value="DB2_SVC">DB2_SVC (User &amp; Pass)</option>
                      </select>
                    </div>
                    <div>
                      <label className="mb-1 block text-[11px] font-medium text-slate-600">Library (Optional)</label>
                      <input
                        type="text"
                        value={libraryName}
                        onChange={(e) => setLibraryName(e.target.value)}
                        placeholder="MYLIB"
                        className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs text-slate-900"
                      />
                    </div>
                  </div>
                  {loginStatus && (
                    <div
                      className={`mt-2 flex items-center gap-1.5 text-xs font-medium ${
                        loginStatus.ok ? 'text-emerald-700' : 'text-red-700'
                      }`}
                    >
                      {loginStatus.ok ? <CheckCircle2 className="h-3.5 w-3.5" /> : <XCircle className="h-3.5 w-3.5" />}
                      <span>{loginStatus.msg}</span>
                    </div>
                  )}
                </div>

                {/* Row 3: Action Body */}
                {mode === 'tx' ? (
                  <div className="rounded-md border border-blue-200 bg-blue-50/60 p-3.5">
                    <label className="mb-1.5 block text-[11px] font-semibold tracking-wide text-blue-900 uppercase">
                      Group Action
                    </label>
                    <div className="grid grid-cols-3 gap-2">
                      {(
                        [
                          ['begin', 'Begin Group'],
                          ['commit', 'Commit Group'],
                          ['rollback', 'Rollback Group'],
                        ] as const
                      ).map(([act, lbl]) => (
                        <button
                          key={act}
                          type="button"
                          onClick={() => setGroupAction(act)}
                          className={`cursor-pointer rounded-md border px-3 py-2 text-xs font-semibold transition-colors ${
                            groupAction === act
                              ? 'border-blue-700 bg-blue-700 text-white'
                              : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'
                          }`}
                        >
                          {lbl}
                        </button>
                      ))}
                    </div>
                    <p className="mt-2.5 text-xs leading-relaxed text-slate-700">
                      Letakkan <b>Begin Group</b> sebelum beberapa kartu SQL (mis. 5 kartu atau 100 loop), lalu akhiri
                      dengan <b>Commit Group</b> jika semua OK atau <b>Rollback Group</b> jika ada gagal.
                    </p>
                  </div>
                ) : (
                  <>
                    {/* Clean SQL Editor (no cluttered snippet dropdown) */}
                    <div className="space-y-1.5">
                      <div className="flex items-center justify-between gap-2">
                        <label className="text-[11px] font-semibold tracking-wide text-slate-600 uppercase">
                          {mode === 'query' ? 'SQL Query' : 'SQL Statement'} · ketik{' '}
                          <code className="rounded bg-slate-100 px-1 font-mono text-blue-700">[</code> untuk variabel
                        </label>
                        <button
                          type="button"
                          onClick={() => setSqlText((prev) => formatSqlPretty(prev))}
                          className="inline-flex cursor-pointer items-center gap-1 rounded border border-slate-300 bg-white px-2 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-50"
                        >
                          <Sparkles className="h-3 w-3" />
                          Format
                        </button>
                      </div>

                      <div className="relative overflow-hidden rounded-md border border-slate-300 bg-slate-950">
                        <div className="flex">
                          <div
                            aria-hidden="true"
                            className="select-none border-r border-slate-800 bg-slate-900 px-2.5 py-2.5 text-right font-mono text-xs leading-5 text-slate-500 tabular-nums"
                          >
                            {Array.from({ length: lineCount }, (_, i) => (
                              <div key={i + 1}>{i + 1}</div>
                            ))}
                          </div>
                          <textarea
                            ref={sqlInputRef}
                            value={sqlText}
                            onChange={(e) => setSqlText(e.target.value)}
                            onKeyUp={handleSqlKeyUp}
                            rows={Math.min(8, lineCount + 1)}
                            spellCheck={false}
                            className="w-full resize-y bg-transparent p-2.5 font-mono text-xs leading-5 text-emerald-300 focus:outline-none"
                          />
                        </div>

                        {showVarAC && (
                          <div className="absolute right-3 bottom-2 left-12 z-20 rounded-md border border-blue-400 bg-white p-2 shadow-lg">
                            <div className="mb-1 flex items-center justify-between text-[11px] font-semibold text-slate-600">
                              <span>Sisipkan Variabel</span>
                              <button
                                type="button"
                                onClick={() => setShowVarAC(false)}
                                className="rounded p-0.5 hover:bg-slate-100"
                              >
                                <X className="h-3 w-3" />
                              </button>
                            </div>
                            <div className="grid grid-cols-2 gap-1">
                              {RUNTIME_VAR_DEFS.map((v) => (
                                <button
                                  key={v.name}
                                  type="button"
                                  onClick={() => insertVarToken(v.name)}
                                  className="flex cursor-pointer items-center justify-between rounded border border-slate-200 px-2 py-1 text-left text-[11px] hover:border-blue-400 hover:bg-blue-50"
                                >
                                  <span className="font-mono font-bold text-blue-700">[{v.name}]</span>
                                  <span className="truncate text-slate-500">{runtimeVars[v.name]}</span>
                                </button>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>

                      {dangerMsg && (
                        <div className="flex items-start gap-2 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
                          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-red-600" />
                          <span>{dangerMsg}</span>
                        </div>
                      )}
                    </div>

                    {/* Optional Export Toggle (Hidden by default) */}
                    {mode === 'query' && (
                      <div className="rounded-md border border-slate-200 bg-slate-50 p-3">
                        <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-semibold text-slate-800">
                          <input
                            type="checkbox"
                            checked={enableExport}
                            onChange={(e) => setEnableExport(e.target.checked)}
                            className="h-3.5 w-3.5 rounded border-slate-300 text-blue-700"
                          />
                          <FileSpreadsheet className="h-3.5 w-3.5 text-emerald-700" />
                          <span>Export Result to File (Optional)</span>
                        </label>

                        {enableExport && (
                          <div className="mt-3 grid grid-cols-1 gap-2.5 sm:grid-cols-3">
                            <div>
                              <label className="mb-1 block text-[11px] font-medium text-slate-600">Format</label>
                              <select
                                value={exportFmt}
                                onChange={(e) => {
                                  const f = e.target.value as ExportFmt;
                                  setExportFmt(f);
                                  setExportPath(`data/report_sql.${f}`);
                                }}
                                className="w-full rounded border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-900"
                              >
                                <option value="xlsx">Excel (.xlsx)</option>
                                <option value="csv">CSV (.csv)</option>
                                <option value="txt">Text (.txt)</option>
                                <option value="json">JSON (.json)</option>
                              </select>
                            </div>
                            <div className="sm:col-span-2">
                              <label className="mb-1 block text-[11px] font-medium text-slate-600">
                                Output Path → <code className="font-mono">[SQL_EXPORT_FILE]</code>
                              </label>
                              <input
                                type="text"
                                value={exportPath}
                                onChange={(e) => setExportPath(e.target.value)}
                                className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs text-slate-900"
                              />
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                  </>
                )}

                {/* Sample Runtime Vars */}
                <div className="rounded-md border border-slate-200 bg-slate-50/70 p-3">
                  <div className="mb-2 text-[11px] font-semibold tracking-wide text-slate-600 uppercase">
                    Variabel Simulasi (Klik untuk sisipkan ke SQL)
                  </div>
                  <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                    {RUNTIME_VAR_DEFS.map((v) => (
                      <div key={v.name} className="space-y-1">
                        <button
                          type="button"
                          onClick={() => insertVarToken(v.name)}
                          className="cursor-pointer font-mono text-[11px] font-bold text-blue-700 hover:underline"
                        >
                          [{v.name}]
                        </button>
                        <input
                          type="text"
                          value={runtimeVars[v.name]}
                          onChange={(e) => setRuntimeVars((prev) => ({ ...prev, [v.name]: e.target.value }))}
                          className="w-full rounded border border-slate-300 bg-white px-2 py-1 font-mono text-xs text-slate-900"
                        />
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </section>

            {/* Extract Rules */}
            {mode === 'query' && (
              <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-xs">
                <h2 className="text-xs font-bold tracking-wide text-slate-800 uppercase">
                  Extract Rules (Terisi Otomatis Saat Klik Tabel Hasil →)
                </h2>
                <div className="mt-2.5 space-y-1.5">
                  {extractRules.map((rule) => {
                    let previewVal = '-';
                    if (result && result.ok && result.rows.length > 0) {
                      if (rule.rowSpec === '*') {
                        previewVal = result.rows
                          .map((r) => String(r[rule.colName] ?? ''))
                          .filter(Boolean)
                          .join(' | ');
                      } else {
                        const idx = Number.parseInt(rule.rowSpec, 10) - 1;
                        previewVal =
                          idx >= 0 && idx < result.rows.length ? String(result.rows[idx][rule.colName] ?? '') : '(kosong)';
                      }
                    }
                    return (
                      <div
                        key={rule.id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs"
                      >
                        <div className="flex items-center gap-2 font-mono">
                          <button
                            type="button"
                            onClick={() => copyToken(`[${rule.varName}]`)}
                            className="cursor-pointer font-bold text-blue-700 hover:underline"
                          >
                            [{rule.varName}]
                          </button>
                          <span className="text-slate-400">=</span>
                          <span className="rounded bg-white px-1.5 py-0.5 text-[11px] text-slate-700 ring-1 ring-slate-200">
                            sql_cell:{rule.rowSpec},{rule.colName}
                          </span>
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="max-w-[200px] truncate font-mono text-[11px] text-emerald-700">
                            → {previewVal}
                          </span>
                          <button
                            type="button"
                            onClick={() => setExtractRules((prev) => prev.filter((x) => x.id !== rule.id))}
                            className="cursor-pointer rounded p-1 text-slate-400 hover:bg-red-50 hover:text-red-600"
                            aria-label="Hapus rule"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </section>
            )}
          </div>

          {/* RIGHT: Live Test Output & Clickable Grid */}
          <div className="space-y-4 lg:col-span-5">
            <section className="overflow-hidden rounded-lg border border-slate-200 bg-white shadow-xs">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 bg-slate-50 px-4 py-3">
                <div className="flex items-center gap-2">
                  {result?.ok ? (
                    <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                  ) : (
                    <XCircle className="h-4 w-4 text-red-600" />
                  )}
                  <span className="text-xs font-bold text-slate-900">
                    Hasil Live Test {result?.ok ? 'OK' : 'ERROR'}
                  </span>
                </div>
                {result && (
                  <div className="flex items-center gap-2 font-mono text-[11px] text-slate-600 tabular-nums">
                    <span>{result.runStatus}</span>
                    <span>·</span>
                    <span>{result.durationMs} ms</span>
                  </div>
                )}
              </div>

              <div className="space-y-3 p-4">
                {result && !result.ok ? (
                  <div className="rounded-md border border-red-200 bg-red-50 p-3.5 text-xs">
                    <div className="flex items-center justify-between font-mono font-bold text-red-800">
                      <span>SQL ERROR</span>
                      <span>
                        SQLSTATE={result.sqlstate || '-'} · SQLCODE={result.sqlcode || '-'}
                      </span>
                    </div>
                    <p className="mt-1.5 leading-relaxed text-red-700">{result.error}</p>
                  </div>
                ) : result && result.mode !== 'query' ? (
                  <div className="rounded-md border border-emerald-200 bg-emerald-50 p-3.5 text-xs">
                    <div className="font-bold text-emerald-900">
                      {result.runStatus} — {result.affected} baris terpengaruh
                    </div>
                    <p className="mt-1 font-mono text-[11px] text-emerald-800">
                      [SQL_OK] = True · [SQL_AFFECTED] = {result.affected}
                    </p>
                    <p className="mt-2 text-slate-700">
                      {result.runStatus.includes('DRY-RUN')
                        ? 'Mode Dry-Run: perubahan otomatis di-Rollback sehingga isi tabel tetap utuh.'
                        : 'Perubahan sudah diterapkan pada tabel MASTER_DATA simulator.'}
                    </p>
                  </div>
                ) : (
                  <>
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="relative flex-1">
                        <Search className="pointer-events-none absolute top-1/2 left-2.5 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
                        <input
                          type="search"
                          value={gridFilter}
                          onChange={(e) => setGridFilter(e.target.value)}
                          placeholder="Filter baris hasil query..."
                          className="w-full rounded border border-slate-200 py-1 pr-2.5 pl-8 text-xs focus:border-blue-500 focus:outline-none"
                        />
                      </div>
                      {enableExport && result && result.rows.length > 0 && (
                        <button
                          type="button"
                          onClick={triggerRealExportDownload}
                          className="inline-flex cursor-pointer items-center gap-1 rounded bg-blue-700 px-2.5 py-1 text-xs font-semibold text-white hover:bg-blue-800"
                        >
                          <Download className="h-3.5 w-3.5" />
                          <span>Unduh {exportFmt.toUpperCase()}</span>
                        </button>
                      )}
                    </div>

                    <div className="text-[11px] text-slate-500">
                      Klik <b>Header Kolom</b> atau <b>Sel mana saja</b> untuk salin variabel / tambah Extract Rule.
                    </div>
                    <div className="max-h-60 overflow-auto rounded-md border border-slate-200">
                      <table className="w-full border-collapse text-left font-mono text-[11px]">
                        <thead className="sticky top-0 z-10 border-b border-slate-200 bg-slate-100 text-slate-700">
                          <tr>
                            <th className="w-8 px-2 py-1.5 text-right text-slate-400">#</th>
                            {(result?.columns || []).map((col) => (
                              <th key={col} className="px-2 py-1.5">
                                <button
                                  type="button"
                                  onClick={() => {
                                    setSelectedCol(col);
                                    setSelectedCell(null);
                                  }}
                                  className={`cursor-pointer font-bold hover:text-blue-700 ${
                                    selectedCol === col ? 'text-blue-700 underline' : ''
                                  }`}
                                >
                                  {col}
                                </button>
                              </th>
                            ))}
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {filteredGridRows.map(({ rowNum, row }) => (
                            <tr key={rowNum} className="hover:bg-blue-50/40">
                              <td className="px-2 py-1.5 text-right text-slate-400 tabular-nums">{rowNum}</td>
                              {(result?.columns || []).map((col) => {
                                const val = String(row[col] ?? '');
                                const isSel = selectedCell?.rowNum === rowNum && selectedCell?.col === col;
                                return (
                                  <td
                                    key={col}
                                    onClick={() => {
                                      setSelectedCell({ rowNum, col, value: val });
                                      setSelectedCol(null);
                                    }}
                                    className={`cursor-pointer px-2 py-1.5 whitespace-nowrap transition-colors ${
                                      isSel ? 'bg-blue-700 font-bold text-white' : 'text-slate-800 hover:bg-blue-100/70'
                                    }`}
                                  >
                                    {val}
                                  </td>
                                );
                              })}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>

                    {selectedCol && (
                      <div className="rounded-md border border-blue-200 bg-blue-50 p-2.5 text-xs">
                        <div className="mb-1.5 font-semibold text-blue-900">
                          Kolom: <code className="font-mono">{selectedCol}</code>
                        </div>
                        <div className="flex flex-wrap gap-1.5">
                          <button
                            type="button"
                            onClick={() => copyToken(`[SQL_COL_${selectedCol}]`)}
                            className="inline-flex cursor-pointer items-center gap-1 rounded border border-blue-300 bg-white px-2 py-1 font-mono text-[11px] font-semibold text-blue-800 hover:bg-blue-100"
                          >
                            <Copy className="h-3 w-3" /> [SQL_COL_{selectedCol}]
                          </button>
                          <button
                            type="button"
                            onClick={() => copyToken(`[ROW_${selectedCol}]`)}
                            className="inline-flex cursor-pointer items-center gap-1 rounded border border-blue-300 bg-white px-2 py-1 font-mono text-[11px] font-semibold text-blue-800 hover:bg-blue-100"
                          >
                            <Copy className="h-3 w-3" /> [ROW_{selectedCol}]
                          </button>
                          <button
                            type="button"
                            onClick={() => addExtractRule('*', selectedCol)}
                            className="inline-flex cursor-pointer items-center gap-1 rounded bg-blue-700 px-2 py-1 text-[11px] font-semibold text-white hover:bg-blue-800"
                          >
                            <Plus className="h-3 w-3" /> Extract Vertikal (*)
                          </button>
                        </div>
                      </div>
                    )}

                    {selectedCell && (
                      <div className="rounded-md border border-blue-200 bg-blue-50 p-2.5 text-xs">
                        <div className="mb-1.5 flex items-center justify-between text-blue-900">
                          <span className="font-semibold">
                            Baris #{selectedCell.rowNum} · <code className="font-mono">{selectedCell.col}</code>
                          </span>
                          <code className="rounded bg-white px-1.5 py-0.5 font-mono text-[11px] text-slate-800">
                            {selectedCell.value}
                          </code>
                        </div>
                        <div className="flex flex-wrap gap-1.5">
                          <button
                            type="button"
                            onClick={() => copyToken(`[SQL_R${selectedCell.rowNum}_${selectedCell.col}]`)}
                            className="inline-flex cursor-pointer items-center gap-1 rounded border border-blue-300 bg-white px-2 py-1 font-mono text-[11px] font-semibold text-blue-800 hover:bg-blue-100"
                          >
                            <Copy className="h-3 w-3" /> [SQL_R{selectedCell.rowNum}_{selectedCell.col}]
                          </button>
                          <button
                            type="button"
                            onClick={() =>
                              copyToken(`sql_cell([SQL_JSON], ${selectedCell.rowNum}, "${selectedCell.col}")`)
                            }
                            className="inline-flex cursor-pointer items-center gap-1 rounded border border-blue-300 bg-white px-2 py-1 font-mono text-[11px] font-semibold text-blue-800 hover:bg-blue-100"
                          >
                            <Copy className="h-3 w-3" /> sql_cell(...)
                          </button>
                          <button
                            type="button"
                            onClick={() => addExtractRule(String(selectedCell.rowNum), selectedCell.col)}
                            className="inline-flex cursor-pointer items-center gap-1 rounded bg-blue-700 px-2 py-1 text-[11px] font-semibold text-white hover:bg-blue-800"
                          >
                            <Plus className="h-3 w-3" /> Tambah Extract Rule
                          </button>
                        </div>
                      </div>
                    )}
                  </>
                )}
              </div>
            </section>

            {/* 4 Ways to Consume Output */}
            <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-xs">
              <h2 className="text-xs font-bold tracking-wide text-slate-800 uppercase">
                4 Cara Pakai Output di Kartu Berikutnya
              </h2>
              <div className="mt-2.5 flex flex-wrap gap-1">
                {(
                  [
                    ['row1', '1. Baris 1'],
                    ['foreach', '2. For Each'],
                    ['cell', '3. Sel ke-N'],
                    ['export', '4. Export File'],
                  ] as const
                ).map(([k, lbl]) => (
                  <button
                    key={k}
                    type="button"
                    onClick={() => setActiveGuideTab(k)}
                    className={`cursor-pointer rounded px-2.5 py-1 text-[11px] font-semibold transition-colors ${
                      activeGuideTab === k
                        ? 'bg-slate-900 text-white'
                        : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                    }`}
                  >
                    {lbl}
                  </button>
                ))}
              </div>
              <div className="mt-3 rounded-md bg-slate-950 p-3 font-mono text-[11px] leading-relaxed text-slate-100">
                {activeGuideTab === 'row1' && (
                  <pre className="whitespace-pre-wrap">
{`[SQL_OK] = ${result?.ok ? 'True' : 'False'} | [SQL_ROW_COUNT] = ${result?.rows.length ?? 0}
${
  firstRow
    ? Object.entries(firstRow)
        .slice(0, 4)
        .map(([k, v]) => `[SQL_COL_${k}] = "${v}"`)
        .join('\n')
    : '[SQL_COL_NAMA] = "..."'
}`}
                  </pre>
                )}
                {activeGuideTab === 'foreach' && (
                  <pre className="whitespace-pre-wrap">
{`for_each: [SQL_JSON] | mode=json | prefix=ROW {
  save: KODE = [ROW_KODE_ITEM] | NAMA = [ROW_NAMA]
}`}
                  </pre>
                )}
                {activeGuideTab === 'cell' && (
                  <pre className="whitespace-pre-wrap">
{`[SQL_R2_NAMA] -> "${result?.rows[1]?.NAMA ?? '(baris 2)'}"
var: [TARGET] = sql_cell([SQL_JSON], 2, "KODE_ITEM")`}
                  </pre>
                )}
                {activeGuideTab === 'export' && (
                  <pre className="whitespace-pre-wrap">
{`[SQL_EXPORT_FILE] = "${exportPath}"
# Langsung lampirkan ke Email OWA atau proses berikutnya`}
                  </pre>
                )}
              </div>
            </section>
          </div>
        </div>
      ) : (
        /* TAB 2: 5-CARD GROUP MODE DEMO (COMMIT ALL vs ROLLBACK ALL) */
        <div className="space-y-5">
          <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
            <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
              <div className="space-y-1">
                <h2 className="text-sm font-bold text-slate-900">
                  Demo 5 Kartu SQL Terpisah dalam Mode Group (Commit All vs Rollback All)
                </h2>
                <p className="text-xs leading-relaxed text-slate-600">
                  Setiap kartu berisi 1 script SQL terpisah. Jika diawali <b>Begin Group</b>, seluruh 5 kartu (atau 100+
                  loop) berbagi 1 sesi DB2 — sukses semua baru <b>Commit Group</b>, gagal salah satu otomatis{' '}
                  <b>Rollback Group</b> semua. Tanpa <b>Begin Group</b>, tiap kartu berjalan sendiri (Auto-Commit).
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-3">
                <label className="inline-flex cursor-pointer items-center gap-2 rounded-md border border-amber-300 bg-amber-50 px-3 py-2 text-xs font-semibold text-amber-900">
                  <input
                    type="checkbox"
                    checked={simErrorCard5}
                    onChange={(e) => setSimErrorCard5(e.target.checked)}
                    className="h-4 w-4 rounded border-amber-400 text-amber-700"
                  />
                  <span>Simulasikan Error di Kartu #5</span>
                </label>

                <button
                  type="button"
                  onClick={runFiveCardDemo}
                  className="inline-flex cursor-pointer items-center gap-2 rounded-md bg-blue-700 px-4 py-2 text-xs font-semibold text-white shadow-xs hover:bg-blue-800"
                >
                  <Play className="h-3.5 w-3.5" />
                  <span>Jalankan 5 Kartu</span>
                </button>
              </div>
            </div>

            <div className="mt-4 grid grid-cols-1 gap-2 sm:grid-cols-7">
              {[
                { title: 'Begin Group', sub: 'Buka sesi grup', tone: 'bg-blue-50 border-blue-200 text-blue-900' },
                { title: 'Kartu #1', sub: 'UPDATE ID=1', tone: 'bg-slate-50 border-slate-200 text-slate-800' },
                { title: 'Kartu #2', sub: 'UPDATE ID=2', tone: 'bg-slate-50 border-slate-200 text-slate-800' },
                { title: 'Kartu #3', sub: 'UPDATE ID=3', tone: 'bg-slate-50 border-slate-200 text-slate-800' },
                { title: 'Kartu #4', sub: 'INSERT ID=6', tone: 'bg-slate-50 border-slate-200 text-slate-800' },
                {
                  title: 'Kartu #5',
                  sub: simErrorCard5 ? 'INSERT DUP (ERR)' : 'INSERT ID=7 (OK)',
                  tone: simErrorCard5
                    ? 'bg-red-50 border-red-300 text-red-900'
                    : 'bg-emerald-50 border-emerald-200 text-emerald-900',
                },
                {
                  title: simErrorCard5 ? 'Rollback' : 'Commit',
                  sub: simErrorCard5 ? 'Batal semua #1–#4' : 'Simpan semua #1–#5',
                  tone: simErrorCard5
                    ? 'bg-amber-50 border-amber-300 text-amber-900'
                    : 'bg-emerald-50 border-emerald-300 text-emerald-900',
                },
              ].map((node) => (
                <div key={node.title} className={`rounded-md border px-2.5 py-2 text-center ${node.tone}`}>
                  <div className="text-[11px] font-bold">{node.title}</div>
                  <div className="mt-0.5 font-mono text-[10px] opacity-85">{node.sub}</div>
                </div>
              ))}
            </div>
          </section>

          <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
            <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-xs lg:col-span-6">
              <div className="mb-3 flex items-center justify-between">
                <h3 className="text-xs font-bold tracking-wide text-slate-800 uppercase">Jejak Eksekusi Per Kartu</h3>
                {fiveCardOutcome !== 'IDLE' && (
                  <span
                    className={`inline-flex items-center gap-1 rounded px-2 py-0.5 text-[11px] font-bold ${
                      fiveCardOutcome === 'COMMITTED'
                        ? 'bg-emerald-100 text-emerald-800'
                        : 'bg-amber-100 text-amber-900'
                    }`}
                  >
                    {fiveCardOutcome === 'COMMITTED' ? (
                      <CheckCircle2 className="h-3.5 w-3.5" />
                    ) : (
                      <Undo2 className="h-3.5 w-3.5" />
                    )}
                    {fiveCardOutcome === 'COMMITTED' ? 'ALL 5 COMMITTED' : 'ALL ROLLED BACK (100% UTUH)'}
                  </span>
                )}
              </div>

              {fiveCardLogs.length === 0 ? (
                <p className="rounded-md border border-dashed border-slate-200 p-6 text-center text-xs text-slate-500">
                  Klik tombol <b>Jalankan 5 Kartu</b> di atas untuk melihat hasil Commit All vs Rollback All.
                </p>
              ) : (
                <div className="space-y-2">
                  {fiveCardLogs.map((item, idx) => (
                    <div
                      key={`${item.card}-${idx}`}
                      className={`rounded-md border p-2.5 text-xs ${
                        item.status === 'FAIL'
                          ? 'border-red-200 bg-red-50'
                          : item.status === 'ROLLED_BACK'
                            ? 'border-amber-200 bg-amber-50'
                            : item.status === 'COMMITTED'
                              ? 'border-emerald-200 bg-emerald-50'
                              : 'border-slate-200 bg-slate-50'
                      }`}
                    >
                      <div className="flex items-center justify-between font-semibold">
                        <span className="text-slate-900">
                          {item.card} · {item.label}
                        </span>
                        <span className="font-mono text-[11px]">{item.status}</span>
                      </div>
                      <div className="mt-1 font-mono text-[11px] text-slate-600">{item.sql}</div>
                      <div className="mt-1 text-[11px] text-slate-800">{item.note}</div>
                    </div>
                  ))}
                </div>
              )}
            </section>

            <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-xs lg:col-span-6">
              <div className="mb-3 flex items-center justify-between">
                <h3 className="text-xs font-bold tracking-wide text-slate-800 uppercase">
                  Isi Tabel MASTER_DATA ({dbRows.length} Baris)
                </h3>
                {fiveCardBefore && fiveCardAfter && (
                  <span className="text-[11px] text-slate-500">
                    Sebelum: {fiveCardBefore.length} baris → Sesudah: {fiveCardAfter.length} baris
                  </span>
                )}
              </div>
              <div className="overflow-x-auto rounded-md border border-slate-200">
                <table className="w-full border-collapse text-left font-mono text-[11px]">
                  <thead className="border-b border-slate-200 bg-slate-100 text-slate-700">
                    <tr>
                      {ALL_COLUMNS.map((c) => (
                        <th key={c} className="px-2.5 py-2 font-bold">
                          {c}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {dbRows.map((row) => (
                      <tr key={row.ID} className="hover:bg-slate-50">
                        <td className="px-2.5 py-1.5 tabular-nums">{row.ID}</td>
                        <td className="px-2.5 py-1.5 font-semibold text-blue-800">{row.KODE_ITEM}</td>
                        <td className="px-2.5 py-1.5">{row.NAMA}</td>
                        <td className="px-2.5 py-1.5">{row.CABANG}</td>
                        <td className="px-2.5 py-1.5 tabular-nums">{row.NILAI.toLocaleString('id-ID')}</td>
                        <td className="px-2.5 py-1.5 font-semibold">
                          <span
                            className={`rounded px-1.5 py-0.5 text-[10px] ${
                              row.STATUS.startsWith('STEP')
                                ? 'bg-emerald-100 text-emerald-800'
                                : row.STATUS === 'PENDING'
                                  ? 'bg-amber-100 text-amber-800'
                                  : 'bg-slate-100 text-slate-700'
                            }`}
                          >
                            {row.STATUS}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          </div>
        </div>
      )}

      {/* Mandatory Execute Live Test Confirmation Modal */}
      {modifyModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="w-full max-w-lg rounded-lg border border-slate-200 bg-white shadow-xl">
            <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3.5">
              <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
                <AlertTriangle className="h-4 w-4 text-amber-600" />
                <span>Konfirmasi Live Test SQL Execute</span>
              </div>
              <button
                type="button"
                onClick={() => setModifyModalOpen(false)}
                className="cursor-pointer rounded p-1 text-slate-400 hover:bg-slate-100"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="space-y-3 p-5 text-xs">
              {dangerMsg && (
                <div className="flex items-start gap-2 rounded-md border border-red-300 bg-red-50 p-3 font-semibold text-red-800">
                  <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-red-600" />
                  <span>{dangerMsg}</span>
                </div>
              )}

              <div>
                <p className="mb-1 font-semibold text-slate-700">SQL yang akan diuji:</p>
                <pre className="overflow-x-auto rounded bg-slate-950 p-3 font-mono text-[11px] text-amber-300">
                  {interpolateVars(sqlText, runtimeVars)}
                </pre>
              </div>

              <p className="leading-relaxed text-slate-600">
                Pilih <b>Test Dry-Run (Rollback)</b> untuk menguji sintaks &amp; jumlah baris terdampak{' '}
                <b>tanpa mengubah data asli</b>, atau <b>Execute &amp; Commit</b> untuk langsung menerapkan perubahan.
              </p>
            </div>

            <div className="flex flex-wrap items-center justify-end gap-2 border-t border-slate-200 bg-slate-50 px-5 py-3">
              <button
                type="button"
                onClick={() => setModifyModalOpen(false)}
                className="cursor-pointer rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
              >
                Batal
              </button>
              <button
                type="button"
                onClick={() => executeModifyFromModal(true)}
                className="cursor-pointer rounded-md bg-blue-700 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-blue-800"
              >
                Test Dry-Run (Rollback)
              </button>
              <button
                type="button"
                onClick={() => executeModifyFromModal(false)}
                className="cursor-pointer rounded-md bg-red-700 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-red-800"
              >
                Execute &amp; Commit
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
