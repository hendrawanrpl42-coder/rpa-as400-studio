import { useMemo, useState } from 'react';
import {
  ArrowDown,
  ArrowUp,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Code2,
  Copy,
  Download,
  FileSpreadsheet,
  FolderKanban,
  Play,
  Plus,
  RotateCcw,
  Search,
  SlidersHorizontal,
  Sparkles,
  Trash2,
  X,
  XCircle,
} from 'lucide-react';
import {
  DEFAULT_FORM_APPS,
  type FieldInputType,
  type FormAppDefinition,
  type FormInputField,
  type FormTransport,
  type OutputAlign,
  type OutputColumnMapping,
  type OutputFormat,
  type OutputLayout,
  type OutputSummaryMapping,
  type PadRule,
  type ParsedFormResponse,
  type PayloadFormat,
  buildFormPayload,
  formatOutputCell,
  formatTransportPayloadBadge,
  importFieldsFromDspffText,
  importFieldsFromJsonSample,
  importFieldsFromXmlSample,
  simulateAndParseFormHit,
} from '../utils/formAppEngine';

type WorkspaceMode = 'run' | 'design';
type DesignSubTab = 'connection' | 'inputs' | 'output';

interface HitHistoryEntry {
  id: string;
  time: string;
  appId: string;
  appName: string;
  payloadSummary: string;
  result: ParsedFormResponse;
}

interface BatchRunRow {
  rowNo: number;
  inputSummary: string;
  statusLabel: string;
  ok: boolean;
  primaryValue: string;
  durationMs: number;
}

const SEGMENT_TONES = [
  'bg-blue-50 text-blue-900 border-blue-200',
  'bg-emerald-50 text-emerald-900 border-emerald-200',
  'bg-amber-50 text-amber-900 border-amber-200',
  'bg-indigo-50 text-indigo-900 border-indigo-200',
  'bg-slate-100 text-slate-900 border-slate-300',
  'bg-teal-50 text-teal-900 border-teal-200',
  'bg-rose-50 text-rose-900 border-rose-200',
];

const SAMPLE_DSPFF_IMPORT = ` Field      Length  Position    Text
 SCAB        4       1          Kode Cabang
 SCAN        6       5          Nomor Rekening Dasar
 SCAS        3      11          Suffix Rekening
 SCBAL      15      14          Nominal Transaksi
 SCNOTE     20      29          Berita Transaksi`;

const SAMPLE_JSON_IMPORT = `{
  "header": {
    "branchCode": "012",
    "channel": "OPS_STUDIO"
  },
  "accountNumber": "012000445511",
  "amount": 1500000,
  "remarks": "Koreksi transaksi harian"
}`;

const SAMPLE_XML_IMPORT = `<?xml version="1.0" encoding="UTF-8"?>
<InquiryVARequest>
  <Header>
    <BranchCode>012</BranchCode>
    <Channel>SOCKET_OPS</Channel>
  </Header>
  <Body>
    <VirtualAccount>880012340001</VirtualAccount>
    <Amount>1750000</Amount>
    <InquiryDate>20261221</InquiryDate>
  </Body>
</InquiryVARequest>`;

function buildInitialValues(app: FormAppDefinition): Record<string, string> {
  const vals: Record<string, string> = {};
  for (const f of app.fields) {
    vals[f.key] = f.defaultValue ?? '';
  }
  return vals;
}

function parseOptionLabel(opt: string): { value: string; label: string } {
  const idx = opt.indexOf('|');
  if (idx === -1) return { value: opt.trim(), label: opt.trim() };
  return { value: opt.slice(0, idx).trim(), label: opt.slice(idx + 1).trim() };
}

function payloadFormatLabel(fmt: PayloadFormat): string {
  if (fmt === 'fixed_width') return 'Fixed-Width Text';
  if (fmt === 'xml') return 'XML';
  return 'JSON';
}

export function FormAppsDesignerSection() {
  const [apps, setApps] = useState<FormAppDefinition[]>(DEFAULT_FORM_APPS);
  const [selectedAppId, setSelectedAppId] = useState<string>(DEFAULT_FORM_APPS[1].id);
  const [menuSearch, setMenuSearch] = useState('');
  const [workspaceMode, setWorkspaceMode] = useState<WorkspaceMode>('run');
  const [designSubTab, setDesignSubTab] = useState<DesignSubTab>('inputs');

  const [valuesByApp, setValuesByApp] = useState<Record<string, Record<string, string>>>(() => {
    const init: Record<string, Record<string, string>> = {};
    for (const a of DEFAULT_FORM_APPS) init[a.id] = buildInitialValues(a);
    return init;
  });

  const [showPayloadPreview, setShowPayloadPreview] = useState(true);
  const [showRawResponse, setShowRawResponse] = useState(false);
  const [lastResultByApp, setLastResultByApp] = useState<Record<string, ParsedFormResponse>>(() => {
    const init: Record<string, ParsedFormResponse> = {};
    for (const a of DEFAULT_FORM_APPS.slice(0, 2)) {
      init[a.id] = simulateAndParseFormHit(a, buildInitialValues(a));
    }
    return init;
  });
  const [history, setHistory] = useState<HitHistoryEntry[]>([]);
  const [batchRows, setBatchRows] = useState<BatchRunRow[] | null>(null);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  // Import JSON / XML / DSPFF modal state
  const [importOpen, setImportOpen] = useState(false);
  const [importMode, setImportMode] = useState<PayloadFormat>('xml');
  const [importText, setImportText] = useState('');
  const [importError, setImportError] = useState('');

  const activeApp = useMemo(
    () => apps.find((a) => a.id === selectedAppId) ?? apps[0],
    [apps, selectedAppId]
  );

  const currentValues = valuesByApp[activeApp.id] ?? buildInitialValues(activeApp);
  const builtPayload = useMemo(
    () => buildFormPayload(activeApp, currentValues),
    [activeApp, currentValues]
  );
  const activeResult = lastResultByApp[activeApp.id] ?? null;

  const filteredApps = useMemo(() => {
    const q = menuSearch.trim().toLowerCase();
    if (!q) return apps;
    return apps.filter(
      (a) =>
        a.name.toLowerCase().includes(q) ||
        a.category.toLowerCase().includes(q) ||
        formatTransportPayloadBadge(a).toLowerCase().includes(q) ||
        (a.endpoint ?? '').toLowerCase().includes(q)
    );
  }, [apps, menuSearch]);

  const groupedApps = useMemo(() => {
    const groups: Record<string, FormAppDefinition[]> = {};
    for (const a of filteredApps) {
      if (!groups[a.category]) groups[a.category] = [];
      groups[a.category].push(a);
    }
    return Object.entries(groups);
  }, [filteredApps]);

  const updateActiveApp = (updater: (prev: FormAppDefinition) => FormAppDefinition) => {
    setApps((prev) => prev.map((a) => (a.id === activeApp.id ? updater(a) : a)));
  };

  const setFieldValue = (key: string, val: string) => {
    setValuesByApp((prev) => ({
      ...prev,
      [activeApp.id]: {
        ...(prev[activeApp.id] ?? buildInitialValues(activeApp)),
        [key]: val,
      },
    }));
  };

  const handleResetDefaults = () => {
    setValuesByApp((prev) => ({
      ...prev,
      [activeApp.id]: buildInitialValues(activeApp),
    }));
    setBatchRows(null);
  };

  const handleHitRequest = () => {
    if (Object.keys(builtPayload.validationErrors).length > 0) return;
    const res = simulateAndParseFormHit(activeApp, currentValues);
    setBatchRows(null);
    setLastResultByApp((prev) => ({ ...prev, [activeApp.id]: res }));
    const nowStr = new Date().toLocaleTimeString('id-ID', {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    });
    const firstKeyVal = activeApp.fields
      .slice(0, 2)
      .map((f) => `${f.label}: ${currentValues[f.key] ?? f.defaultValue}`)
      .join(' · ');
    setHistory((prev) => [
      {
        id: `hit_${Date.now()}`,
        time: nowStr,
        appId: activeApp.id,
        appName: activeApp.name,
        payloadSummary: firstKeyVal,
        result: res,
      },
      ...prev.slice(0, 7),
    ]);
  };

  const handleSimulateBulkExcel = () => {
    const sampleAccounts = ['880012340001', '880012340002', '880012340999'];
    const rows: BatchRunRow[] = sampleAccounts.map((acct, i) => {
      const overrideVals = { ...currentValues };
      const targetKey =
        activeApp.fields.find((f) => /account|virtual|cif|rek/i.test(f.key))?.key ??
        activeApp.fields[0]?.key;
      if (targetKey) overrideVals[targetKey] = acct;
      const res = simulateAndParseFormHit(activeApp, overrideVals);
      const primaryItem = res.summaryItems[res.summaryItems.length - 1];
      return {
        rowNo: i + 1,
        inputSummary: `${targetKey ?? 'input'}=${acct}`,
        statusLabel: res.statusLabel,
        ok: res.ok,
        primaryValue: primaryItem
          ? formatOutputCell(primaryItem.value, primaryItem.format)
          : '-',
        durationMs: res.durationMs,
      };
    });
    setBatchRows(rows);
  };

  const handleCreateNewApp = () => {
    const id = `app-custom-${Date.now()}`;
    const newApp: FormAppDefinition = {
      id,
      name: `Form Request Baru #${apps.length + 1}`,
      category: 'TCP Socket',
      description: 'Bebas pilih transport (TCP/HTTP) serta format body & respon (Fixed-Width, JSON, atau XML).',
      transport: 'tcp',
      requestFormat: 'xml',
      responseFormat: 'xml',
      xmlRootTag: 'CustomRequest',
      environment: 'SIT',
      host: '10.24.108.22',
      port: '9443',
      timeoutSec: 15,
      fields: [
        {
          id: `nf1_${Date.now()}`,
          label: 'Kode Cabang',
          key: 'Header.BranchCode',
          type: 'text',
          required: true,
          defaultValue: '012',
          length: 4,
          pad: 'zero_left',
        },
        {
          id: `nf2_${Date.now()}`,
          label: 'Nomor VA / Rekening',
          key: 'Body.VirtualAccount',
          type: 'number',
          required: true,
          defaultValue: '880012340001',
          length: 12,
          pad: 'zero_left',
        },
      ],
      outputLayout: 'summary_and_table',
      listSourcePath: 'Response.Body.Items.Item',
      summaryMappings: [
        { id: `ns1_${Date.now()}`, label: 'Response Code', source: 'Response.Header.RC', format: 'status_rc' },
        { id: `ns2_${Date.now()}`, label: 'Nama Pelanggan', source: 'Response.Body.CustomerName', format: 'text' },
        { id: `ns3_${Date.now()}`, label: 'Total Tagihan', source: 'Response.Body.TotalAmount', format: 'currency' },
      ],
      outputColumns: [
        { id: `nc1_${Date.now()}`, header: 'Kode Tagihan', source: 'BillCode', format: 'text', align: 'left' },
        { id: `nc2_${Date.now()}`, header: 'Deskripsi', source: 'Description', format: 'text', align: 'left' },
        { id: `nc3_${Date.now()}`, header: 'Nominal', source: 'Amount', format: 'currency', align: 'right' },
      ],
    };
    setApps((prev) => [...prev, newApp]);
    setValuesByApp((prev) => ({ ...prev, [id]: buildInitialValues(newApp) }));
    setSelectedAppId(id);
    setWorkspaceMode('design');
    setDesignSubTab('connection');
  };

  const handleCopyText = async (text: string, tag: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedKey(tag);
      window.setTimeout(() => setCopiedKey(null), 1600);
    } catch {
      // Clipboard blocked in sandbox
    }
  };

  const handleDownloadCsv = () => {
    if (!activeResult || activeResult.rows.length === 0) return;
    const headers = activeResult.columns.map((c) => `"${c.header.replace(/"/g, '""')}"`).join(',');
    const lines = activeResult.rows.map((r) =>
      activeResult.columns
        .map((c) => `"${formatOutputCell(r[c.id] ?? '', c.format).replace(/"/g, '""')}"`)
        .join(',')
    );
    const csv = [headers, ...lines].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${activeApp.id}_output.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  // Designer field operations
  const handleUpdateField = (fieldId: string, patch: Partial<FormInputField>) => {
    updateActiveApp((prev) => ({
      ...prev,
      fields: prev.fields.map((f) => (f.id === fieldId ? { ...f, ...patch } : f)),
    }));
  };

  const handleAddField = () => {
    const idx = activeApp.fields.length + 1;
    const newField: FormInputField = {
      id: `fld_${Date.now()}_${idx}`,
      label: `Field Baru ${idx}`,
      key: activeApp.requestFormat === 'fixed_width' ? `FIELD_${idx}` : `Body.Field${idx}`,
      type: 'text',
      required: false,
      defaultValue: '',
      length: activeApp.requestFormat === 'fixed_width' ? 10 : undefined,
      pad: activeApp.requestFormat === 'fixed_width' ? 'space_right' : undefined,
    };
    updateActiveApp((prev) => ({ ...prev, fields: [...prev.fields, newField] }));
  };

  const handleMoveField = (idx: number, dir: -1 | 1) => {
    const target = idx + dir;
    if (target < 0 || target >= activeApp.fields.length) return;
    updateActiveApp((prev) => {
      const next = [...prev.fields];
      const [item] = next.splice(idx, 1);
      next.splice(target, 0, item);
      return { ...prev, fields: next };
    });
  };

  const handleRemoveField = (fieldId: string) => {
    updateActiveApp((prev) => ({
      ...prev,
      fields: prev.fields.filter((f) => f.id !== fieldId),
    }));
  };

  const openImportModal = (mode: PayloadFormat) => {
    setImportError('');
    setImportMode(mode);
    setImportText(
      mode === 'json'
        ? SAMPLE_JSON_IMPORT
        : mode === 'xml'
          ? SAMPLE_XML_IMPORT
          : SAMPLE_DSPFF_IMPORT
    );
    setImportOpen(true);
  };

  const handleRunImport = () => {
    setImportError('');
    try {
      const trimmed = importText.trim();
      if (!trimmed) {
        setImportError('Tempel contoh JSON, XML, atau teks DSPFF terlebih dahulu.');
        return;
      }
      if (importMode === 'xml') {
        const { rootTag, fields } = importFieldsFromXmlSample(trimmed);
        if (fields.length === 0) {
          setImportError('Tidak ada tag isi ditemukan di dalam XML.');
          return;
        }
        updateActiveApp((prev) => ({
          ...prev,
          requestFormat: 'xml',
          xmlRootTag: rootTag,
          fields,
        }));
        setValuesByApp((prev) => ({
          ...prev,
          [activeApp.id]: buildInitialValues({ ...activeApp, fields }),
        }));
        setImportOpen(false);
        return;
      }

      const imported =
        importMode === 'json'
          ? importFieldsFromJsonSample(trimmed)
          : importFieldsFromDspffText(trimmed);
      if (imported.length === 0) {
        setImportError(
          importMode === 'json'
            ? 'Tidak ada field ditemukan di objek JSON.'
            : 'Format DSPFF tidak terdeteksi (contoh baris: SCAB  4  1  Kode Cabang).'
        );
        return;
      }
      updateActiveApp((prev) => ({
        ...prev,
        requestFormat: importMode,
        fields: imported,
      }));
      setValuesByApp((prev) => ({
        ...prev,
        [activeApp.id]: buildInitialValues({ ...activeApp, fields: imported }),
      }));
      setImportOpen(false);
    } catch (err) {
      setImportError(err instanceof Error ? err.message : 'Gagal memproses contoh payload.');
    }
  };

  const handleUpdateSummary = (id: string, patch: Partial<OutputSummaryMapping>) => {
    updateActiveApp((prev) => ({
      ...prev,
      summaryMappings: prev.summaryMappings.map((s) => (s.id === id ? { ...s, ...patch } : s)),
    }));
  };

  const handleAddSummary = () => {
    updateActiveApp((prev) => ({
      ...prev,
      summaryMappings: [
        ...prev.summaryMappings,
        {
          id: `sum_${Date.now()}`,
          label: 'Info Tambahan',
          source:
            prev.responseFormat === 'fixed_width'
              ? '1:10'
              : prev.responseFormat === 'xml'
                ? 'Response.Header.Message'
                : 'responseMessage',
          format: 'text',
        },
      ],
    }));
  };

  const handleUpdateColumn = (id: string, patch: Partial<OutputColumnMapping>) => {
    updateActiveApp((prev) => ({
      ...prev,
      outputColumns: prev.outputColumns.map((c) => (c.id === id ? { ...c, ...patch } : c)),
    }));
  };

  const handleAddColumn = () => {
    updateActiveApp((prev) => ({
      ...prev,
      outputColumns: [
        ...prev.outputColumns,
        {
          id: `col_${Date.now()}`,
          header: 'Kolom Baru',
          source:
            prev.responseFormat === 'fixed_width'
              ? '1:8'
              : prev.responseFormat === 'xml'
                ? 'BillCode'
                : 'trxCode',
          format: 'text',
          align: 'left',
        },
      ],
    }));
  };

  const hasValidationErrors = Object.keys(builtPayload.validationErrors).length > 0;

  return (
    <div className="space-y-5">
      {/* Top Intro Bar */}
      <div className="flex flex-col gap-3 border-b border-slate-200 pb-4 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <p className="text-xs font-medium text-blue-700">
            Blueprint Aplikasi Mandiri (Terpisah dari RPA Studio) · TCP &amp; HTTP × Fixed-Width / JSON / XML
          </p>
          <h1 className="mt-1 text-xl font-bold tracking-tight text-slate-900">
            Form Apps &amp; Request Launcher
          </h1>
          <p className="mt-1 max-w-3xl text-sm text-slate-600">
            Transport (<strong>TCP Socket</strong> / <strong>HTTP</strong>) dipisah dari format payload (<strong>Fixed-Width</strong>, <strong>JSON</strong>, atau <strong>XML</strong>), sehingga TCP bisa mengirim/mengekstrak XML maupun JSON sama mudahnya dengan HTTP.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 shrink-0">
          <a
            href="/downloads/FORM_REQUEST_LAUNCHER_PROJECT_BRIEF.md"
            download="FORM_REQUEST_LAUNCHER_PROJECT_BRIEF.md"
            className="inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-800 whitespace-nowrap transition-colors hover:bg-slate-50"
          >
            <Download className="h-3.5 w-3.5 text-blue-700" />
            <span>Unduh Brief Proyek (.md)</span>
          </a>

          {/* Mode Segmented Control */}
          <div className="flex shrink-0 items-center gap-1 rounded-lg bg-slate-200/80 p-1">
            <button
              type="button"
              onClick={() => setWorkspaceMode('run')}
              className={`inline-flex cursor-pointer items-center gap-1.5 rounded-md px-3.5 py-2 text-xs font-semibold whitespace-nowrap transition-colors ${
                workspaceMode === 'run'
                  ? 'bg-white text-slate-900 shadow-xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <Play className="h-3.5 w-3.5" />
              <span>Pakai Form (Run)</span>
            </button>
            <button
              type="button"
              onClick={() => setWorkspaceMode('design')}
              className={`inline-flex cursor-pointer items-center gap-1.5 rounded-md px-3.5 py-2 text-xs font-semibold whitespace-nowrap transition-colors ${
                workspaceMode === 'design'
                  ? 'bg-white text-slate-900 shadow-xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <SlidersHorizontal className="h-3.5 w-3.5" />
              <span>Desain Form &amp; Output</span>
            </button>
          </div>
        </div>
      </div>

      {/* Main 2-Column Workbench */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[260px_minmax(0,1fr)]">
        {/* LEFT RAIL: Dedicated Custom Form Menu Catalog */}
        <aside className="flex flex-col rounded-lg border border-slate-200 bg-white">
          <div className="border-b border-slate-200 p-3.5">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-xs font-semibold text-slate-800">
                <FolderKanban className="h-4 w-4 text-slate-500" />
                <span>Daftar Menu Form</span>
              </div>
              <button
                type="button"
                onClick={handleCreateNewApp}
                className="inline-flex cursor-pointer items-center gap-1 rounded-md bg-slate-900 px-2.5 py-1.5 text-xs font-semibold text-white whitespace-nowrap hover:bg-slate-800"
              >
                <Plus className="h-3.5 w-3.5" />
                <span>Baru</span>
              </button>
            </div>
            <div className="relative mt-3">
              <Search className="pointer-events-none absolute top-1/2 left-2.5 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
              <input
                type="search"
                value={menuSearch}
                onChange={(e) => setMenuSearch(e.target.value)}
                placeholder="Cari menu, TCP, XML, JSON..."
                className="w-full rounded-md border border-slate-200 bg-slate-50 py-1.5 pr-3 pl-8 text-xs text-slate-800 placeholder:text-slate-400 focus:border-blue-500 focus:bg-white focus:outline-none"
              />
            </div>
          </div>

          <div className="flex-1 divide-y divide-slate-100 p-2.5">
            {groupedApps.map(([category, list]) => (
              <div key={category} className="py-2 first:pt-0.5">
                <p className="px-2 pb-1.5 text-[11px] font-semibold text-slate-400">{category}</p>
                <div className="space-y-1">
                  {list.map((app) => {
                    const isActive = app.id === activeApp.id;
                    return (
                      <button
                        key={app.id}
                        type="button"
                        onClick={() => {
                          setSelectedAppId(app.id);
                          setBatchRows(null);
                        }}
                        className={`flex w-full cursor-pointer flex-col rounded-md px-2.5 py-2 text-left transition-colors ${
                          isActive
                            ? 'bg-blue-50 text-blue-900'
                            : 'text-slate-700 hover:bg-slate-50 hover:text-slate-900'
                        }`}
                      >
                        <span className="text-xs font-semibold leading-snug">{app.name}</span>
                        <span className="mt-0.5 text-[11px] text-slate-500 tabular-nums">
                          {formatTransportPayloadBadge(app)} · {app.fields.length} field · {app.environment}
                        </span>
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>

          {/* Recent Hits Quick History */}
          {history.length > 0 && (
            <div className="border-t border-slate-200 p-3">
              <p className="text-[11px] font-semibold text-slate-500">Riwayat Hit Terakhir</p>
              <div className="mt-2 space-y-1.5">
                {history.slice(0, 4).map((h) => (
                  <button
                    key={h.id}
                    type="button"
                    onClick={() => {
                      setSelectedAppId(h.appId);
                      setLastResultByApp((prev) => ({ ...prev, [h.appId]: h.result }));
                      setWorkspaceMode('run');
                    }}
                    className="flex w-full cursor-pointer items-center justify-between gap-2 rounded px-2 py-1 text-left text-[11px] hover:bg-slate-50"
                  >
                    <span className="truncate font-medium text-slate-700">{h.appName}</span>
                    <span
                      className={`shrink-0 font-mono tabular-nums ${
                        h.result.ok ? 'text-emerald-700' : 'text-red-600'
                      }`}
                    >
                      {h.time}
                    </span>
                  </button>
                ))}
              </div>
            </div>
          )}
        </aside>

        {/* RIGHT MAIN CANVAS */}
        <div className="min-w-0 space-y-5">
          {/* Active Form Header */}
          <section className="rounded-lg border border-slate-200 bg-white p-5">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
                  <span className="font-semibold text-slate-800">
                    {formatTransportPayloadBadge(activeApp)}
                  </span>
                  <span aria-hidden="true">·</span>
                  <span className="font-mono text-[11px] text-slate-600">
                    {activeApp.transport === 'tcp'
                      ? `${activeApp.host}:${activeApp.port}`
                      : activeApp.endpoint}
                  </span>
                  <span aria-hidden="true">·</span>
                  <span className="font-medium text-blue-700">Env {activeApp.environment}</span>
                </div>
                <h2 className="mt-1 text-lg font-bold text-slate-900">{activeApp.name}</h2>
                <p className="mt-0.5 text-xs leading-relaxed text-slate-600">{activeApp.description}</p>
              </div>

              {workspaceMode === 'run' ? (
                <div className="flex shrink-0 flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={handleResetDefaults}
                    className="inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 whitespace-nowrap hover:bg-slate-50"
                  >
                    <RotateCcw className="h-3.5 w-3.5" />
                    <span>Reset</span>
                  </button>
                  <button
                    type="button"
                    onClick={handleSimulateBulkExcel}
                    className="inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 whitespace-nowrap hover:bg-slate-50"
                  >
                    <FileSpreadsheet className="h-3.5 w-3.5 text-emerald-700" />
                    <span>Bulk Excel (3 Baris)</span>
                  </button>
                  <button
                    type="button"
                    onClick={handleHitRequest}
                    disabled={hasValidationErrors}
                    className="inline-flex cursor-pointer items-center gap-2 rounded-md bg-blue-700 px-4 py-2 text-xs font-semibold text-white whitespace-nowrap shadow-xs transition-colors hover:bg-blue-800 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    <Play className="h-3.5 w-3.5" />
                    <span>Hit Request</span>
                  </button>
                </div>
              ) : (
                <button
                  type="button"
                  onClick={() => setWorkspaceMode('run')}
                  className="inline-flex shrink-0 cursor-pointer items-center gap-2 rounded-md bg-blue-700 px-4 py-2 text-xs font-semibold text-white whitespace-nowrap hover:bg-blue-800"
                >
                  <Play className="h-3.5 w-3.5" />
                  <span>Selesai &amp; Uji Form</span>
                </button>
              )}
            </div>

            {/* ================= MODE 1: RUN FORM ================= */}
            {workspaceMode === 'run' && (
              <div className="mt-5 border-t border-slate-100 pt-5">
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  {activeApp.fields.map((field) => {
                    const val = currentValues[field.key] ?? '';
                    const err = builtPayload.validationErrors[field.key];
                    const tcpSeg = builtPayload.segments.find((s) => s.fieldId === field.id);

                    return (
                      <div key={field.id} className="space-y-1.5">
                        <div className="flex items-center justify-between gap-2">
                          <label
                            htmlFor={`field-${field.id}`}
                            className="text-xs font-semibold text-slate-800"
                          >
                            {field.label}
                            {field.required && <span className="ml-0.5 text-red-600">*</span>}
                          </label>
                          <span className="font-mono text-[11px] text-slate-400 tabular-nums">
                            {activeApp.requestFormat === 'fixed_width'
                              ? `pos ${tcpSeg?.start ?? 1} · ${val.length}/${field.length ?? 10} char`
                              : activeApp.requestFormat === 'xml'
                                ? `<${field.key.replace(/\./g, '><')}>`
                                : field.key}
                          </span>
                        </div>

                        {field.type === 'select' && (field.options?.length ?? 0) > 0 ? (
                          <select
                            id={`field-${field.id}`}
                            value={val}
                            onChange={(e) => setFieldValue(field.key, e.target.value)}
                            className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
                          >
                            {(field.options ?? []).map((opt) => {
                              const { value, label } = parseOptionLabel(opt);
                              return (
                                <option key={opt} value={value}>
                                  {label}
                                </option>
                              );
                            })}
                          </select>
                        ) : field.type === 'flag' ? (
                          <label className="flex cursor-pointer items-center gap-2.5 rounded-md border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-800">
                            <input
                              id={`field-${field.id}`}
                              type="checkbox"
                              checked={val.toUpperCase() === 'Y' || val === '1' || val === 'true'}
                              onChange={(e) => setFieldValue(field.key, e.target.checked ? 'Y' : 'N')}
                              className="h-4 w-4 rounded border-slate-300 text-blue-700 focus:ring-blue-600"
                            />
                            <span>
                              Aktifkan ({val.toUpperCase() === 'Y' ? 'Y' : 'N'})
                            </span>
                          </label>
                        ) : (
                          <input
                            id={`field-${field.id}`}
                            type="text"
                            inputMode={field.type === 'number' ? 'decimal' : 'text'}
                            value={val}
                            onChange={(e) => setFieldValue(field.key, e.target.value)}
                            placeholder={
                              field.placeholder ||
                              (field.type === 'number'
                                ? 'Ketik angka bebas...'
                                : field.type === 'date'
                                  ? 'YYYYMMDD / YYYY-MM-DD'
                                  : `Isi ${field.label.toLowerCase()}...`)
                            }
                            className={`w-full rounded-md border px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none ${
                              field.type === 'number' || field.type === 'date'
                                ? 'font-mono tabular-nums'
                                : ''
                            } ${
                              err
                                ? 'border-red-400 bg-red-50/40 focus:border-red-600'
                                : 'border-slate-300 bg-white focus:border-blue-600'
                            }`}
                          />
                        )}

                        {err ? (
                          <p className="text-[11px] font-medium text-red-600">{err}</p>
                        ) : activeApp.requestFormat === 'fixed_width' ? (
                          <p className="text-[11px] text-slate-400">
                            Aturan pad:{' '}
                            {field.pad === 'zero_left'
                              ? 'Nol kiri (000...)'
                              : field.pad === 'space_left'
                                ? 'Spasi kiri'
                                : 'Spasi kanan'}
                          </p>
                        ) : null}
                      </div>
                    );
                  })}
                </div>

                {/* Live Assembled Payload Preview */}
                <div className="mt-5 border-t border-slate-100 pt-4">
                  <div className="flex items-center justify-between gap-2">
                    <button
                      type="button"
                      onClick={() => setShowPayloadPreview((v) => !v)}
                      className="inline-flex cursor-pointer items-center gap-1.5 text-xs font-semibold text-slate-700 hover:text-slate-900"
                    >
                      {showPayloadPreview ? (
                        <ChevronDown className="h-4 w-4 text-slate-500" />
                      ) : (
                        <ChevronRight className="h-4 w-4 text-slate-500" />
                      )}
                      <Code2 className="h-3.5 w-3.5 text-slate-500" />
                      <span>
                        Pratinjau Body {payloadFormatLabel(activeApp.requestFormat)} via{' '}
                        {activeApp.transport === 'tcp' ? 'TCP Socket' : 'HTTP'} ({builtPayload.totalLength} karakter)
                      </span>
                    </button>
                    <button
                      type="button"
                      onClick={() => handleCopyText(builtPayload.rawText, 'payload')}
                      className="inline-flex cursor-pointer items-center gap-1 rounded border border-slate-200 px-2.5 py-1 text-[11px] font-medium text-slate-600 hover:bg-slate-50"
                    >
                      {copiedKey === 'payload' ? (
                        <Check className="h-3 w-3 text-emerald-600" />
                      ) : (
                        <Copy className="h-3 w-3" />
                      )}
                      <span>{copiedKey === 'payload' ? 'Tersalin' : 'Salin Body'}</span>
                    </button>
                  </div>

                  {showPayloadPreview && (
                    <div className="mt-3 space-y-2.5">
                      {activeApp.requestFormat === 'fixed_width' ? (
                        <>
                          <div className="overflow-x-auto rounded-md border border-slate-200 bg-slate-950 p-3 font-mono text-xs text-slate-100">
                            <div className="mb-1 text-[10px] text-slate-400 select-none whitespace-pre">
                              {Array.from({ length: builtPayload.totalLength }, (_, i) =>
                                (i + 1) % 10 === 0 ? String(((i + 1) / 10) % 10) : '·'
                              ).join('')}
                            </div>
                            <div className="whitespace-pre">{builtPayload.rawText}</div>
                          </div>
                          <div className="flex flex-wrap gap-1.5">
                            {builtPayload.segments.map((seg, idx) => (
                              <div
                                key={seg.fieldId}
                                className={`rounded border px-2 py-1 font-mono text-[11px] ${
                                  SEGMENT_TONES[idx % SEGMENT_TONES.length]
                                }`}
                              >
                                <span className="font-sans font-semibold">{seg.label}</span>{' '}
                                <span className="opacity-70">
                                  ({seg.start}–{seg.start + seg.length - 1})
                                </span>
                                : <span className="whitespace-pre">&quot;{seg.formatted}&quot;</span>
                              </div>
                            ))}
                          </div>
                        </>
                      ) : (
                        <pre className="overflow-x-auto rounded-md border border-slate-200 bg-slate-950 p-3.5 font-mono text-xs leading-relaxed text-slate-100">
                          {builtPayload.rawText}
                        </pre>
                      )}
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* ================= MODE 2: DESIGN FORM & OUTPUT ================= */}
            {workspaceMode === 'design' && (
              <div className="mt-5 border-t border-slate-100 pt-4">
                {/* Designer Sub-tabs */}
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-3">
                  <div className="flex flex-wrap items-center gap-1.5">
                    {(
                      [
                        { key: 'connection', label: '1. Transport & Format' },
                        { key: 'inputs', label: `2. Field Form Input (${activeApp.fields.length})` },
                        {
                          key: 'output',
                          label: `3. Pola Tabel Output (${activeApp.outputColumns.length} kol)`,
                        },
                      ] as const
                    ).map((tab) => (
                      <button
                        key={tab.key}
                        type="button"
                        onClick={() => setDesignSubTab(tab.key)}
                        className={`cursor-pointer rounded-md px-3 py-1.5 text-xs font-semibold whitespace-nowrap transition-colors ${
                          designSubTab === tab.key
                            ? 'bg-slate-900 text-white'
                            : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                        }`}
                      >
                        {tab.label}
                      </button>
                    ))}
                  </div>

                  {designSubTab === 'inputs' && (
                    <div className="flex flex-wrap items-center gap-2">
                      <button
                        type="button"
                        onClick={() => openImportModal(activeApp.requestFormat)}
                        className="inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-blue-200 bg-blue-50 px-3 py-1.5 text-xs font-semibold text-blue-800 whitespace-nowrap hover:bg-blue-100"
                      >
                        <Sparkles className="h-3.5 w-3.5" />
                        <span>Impor JSON / XML / DSPFF</span>
                      </button>
                      <button
                        type="button"
                        onClick={handleAddField}
                        className="inline-flex cursor-pointer items-center gap-1 rounded-md bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white whitespace-nowrap hover:bg-slate-800"
                      >
                        <Plus className="h-3.5 w-3.5" />
                        <span>Tambah Field</span>
                      </button>
                    </div>
                  )}
                </div>

                {/* Sub-tab 1: Connection, Transport & Payload/Response Format */}
                {designSubTab === 'connection' && (
                  <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
                    <div className="space-y-1">
                      <label className="text-xs font-semibold text-slate-700">Nama Menu Form</label>
                      <input
                        type="text"
                        value={activeApp.name}
                        onChange={(e) => updateActiveApp((p) => ({ ...p, name: e.target.value }))}
                        className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
                      />
                    </div>
                    <div className="space-y-1">
                      <label className="text-xs font-semibold text-slate-700">Kategori Menu</label>
                      <input
                        type="text"
                        value={activeApp.category}
                        onChange={(e) => updateActiveApp((p) => ({ ...p, category: e.target.value }))}
                        className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
                      />
                    </div>

                    <div className="space-y-1">
                      <label className="text-xs font-semibold text-slate-700">Transport Pengiriman</label>
                      <select
                        value={activeApp.transport}
                        onChange={(e) =>
                          updateActiveApp((p) => ({
                            ...p,
                            transport: e.target.value as FormTransport,
                          }))
                        }
                        className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
                      >
                        <option value="tcp">TCP Socket (IP &amp; Port)</option>
                        <option value="http">HTTP / REST / SOAP (URL)</option>
                      </select>
                    </div>
                    <div className="space-y-1">
                      <label className="text-xs font-semibold text-slate-700">Environment</label>
                      <select
                        value={activeApp.environment}
                        onChange={(e) =>
                          updateActiveApp((p) => ({
                            ...p,
                            environment: e.target.value as 'DEV' | 'SIT' | 'UAT',
                          }))
                        }
                        className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
                      >
                        <option value="DEV">DEV</option>
                        <option value="SIT">SIT</option>
                        <option value="UAT">UAT</option>
                      </select>
                    </div>

                    {/* Decoupled Request Format & Response Format */}
                    <div className="space-y-1">
                      <label className="text-xs font-semibold text-slate-700">Format Body Request</label>
                      <select
                        value={activeApp.requestFormat}
                        onChange={(e) =>
                          updateActiveApp((p) => ({
                            ...p,
                            requestFormat: e.target.value as PayloadFormat,
                          }))
                        }
                        className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
                      >
                        <option value="fixed_width">Fixed-Width Text (Padding Otomatis)</option>
                        <option value="json">JSON Body</option>
                        <option value="xml">XML Body</option>
                      </select>
                    </div>
                    <div className="space-y-1">
                      <label className="text-xs font-semibold text-slate-700">Format Ekstrak Respon</label>
                      <select
                        value={activeApp.responseFormat}
                        onChange={(e) =>
                          updateActiveApp((p) => ({
                            ...p,
                            responseFormat: e.target.value as PayloadFormat,
                          }))
                        }
                        className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
                      >
                        <option value="fixed_width">Fixed-Width Slice (start:length)</option>
                        <option value="json">JSON Path (data.items)</option>
                        <option value="xml">XML Tag Path (Response.Body.Items.Item)</option>
                      </select>
                    </div>

                    {activeApp.requestFormat === 'xml' && (
                      <div className="space-y-1 sm:col-span-2">
                        <label className="text-xs font-semibold text-slate-700">
                          XML Root Tag (Elemen Pembungkus Utama)
                        </label>
                        <input
                          type="text"
                          value={activeApp.xmlRootTag ?? 'Request'}
                          onChange={(e) =>
                            updateActiveApp((p) => ({ ...p, xmlRootTag: e.target.value }))
                          }
                          placeholder="Contoh: InquiryVARequest"
                          className="w-full rounded-md border border-slate-300 px-3 py-2 font-mono text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
                        />
                      </div>
                    )}

                    {activeApp.transport === 'tcp' ? (
                      <>
                        <div className="space-y-1">
                          <label className="text-xs font-semibold text-slate-700">Host / IP TCP</label>
                          <input
                            type="text"
                            value={activeApp.host ?? ''}
                            onChange={(e) => updateActiveApp((p) => ({ ...p, host: e.target.value }))}
                            className="w-full rounded-md border border-slate-300 px-3 py-2 font-mono text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
                          />
                        </div>
                        <div className="space-y-1">
                          <label className="text-xs font-semibold text-slate-700">Port</label>
                          <input
                            type="text"
                            inputMode="numeric"
                            value={activeApp.port ?? ''}
                            onChange={(e) => updateActiveApp((p) => ({ ...p, port: e.target.value }))}
                            className="w-full rounded-md border border-slate-300 px-3 py-2 font-mono text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
                          />
                        </div>
                      </>
                    ) : (
                      <>
                        <div className="space-y-1">
                          <label className="text-xs font-semibold text-slate-700">HTTP Method</label>
                          <select
                            value={activeApp.httpMethod ?? 'POST'}
                            onChange={(e) =>
                              updateActiveApp((p) => ({
                                ...p,
                                httpMethod: e.target.value as 'POST' | 'GET' | 'PUT',
                              }))
                            }
                            className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
                          >
                            <option value="POST">POST</option>
                            <option value="PUT">PUT</option>
                            <option value="GET">GET</option>
                          </select>
                        </div>
                        <div className="space-y-1">
                          <label className="text-xs font-semibold text-slate-700">Endpoint URL</label>
                          <input
                            type="text"
                            value={activeApp.endpoint ?? ''}
                            onChange={(e) => updateActiveApp((p) => ({ ...p, endpoint: e.target.value }))}
                            className="w-full rounded-md border border-slate-300 px-3 py-2 font-mono text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
                          />
                        </div>
                      </>
                    )}
                    <div className="space-y-1 sm:col-span-2">
                      <label className="text-xs font-semibold text-slate-700">Deskripsi Singkat</label>
                      <input
                        type="text"
                        value={activeApp.description}
                        onChange={(e) => updateActiveApp((p) => ({ ...p, description: e.target.value }))}
                        className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
                      />
                    </div>
                  </div>
                )}

                {/* Sub-tab 2: Input Fields Table Editor */}
                {designSubTab === 'inputs' && (
                  <div className="mt-4 overflow-x-auto">
                    <table className="w-full border-collapse text-left text-xs">
                      <thead>
                        <tr className="border-b border-slate-200 bg-slate-50 font-semibold text-slate-600">
                          <th className="px-2.5 py-2">Urut</th>
                          <th className="px-2.5 py-2">Label Form</th>
                          <th className="px-2.5 py-2">
                            {activeApp.requestFormat === 'fixed_width'
                              ? 'Kode Field'
                              : activeApp.requestFormat === 'xml'
                                ? 'XML Tag Path'
                                : 'JSON Path'}
                          </th>
                          <th className="px-2.5 py-2">Tipe Input</th>
                          {activeApp.requestFormat === 'fixed_width' && (
                            <>
                              <th className="w-20 px-2.5 py-2">Panjang</th>
                              <th className="px-2.5 py-2">Padding</th>
                            </>
                          )}
                          <th className="px-2.5 py-2">Default</th>
                          <th className="px-2.5 py-2 text-center">Wajib</th>
                          <th className="px-2.5 py-2 text-right">Aksi</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {activeApp.fields.map((f, idx) => (
                          <tr key={f.id} className="hover:bg-slate-50/70">
                            <td className="px-2.5 py-2 whitespace-nowrap">
                              <div className="flex items-center gap-0.5">
                                <button
                                  type="button"
                                  onClick={() => handleMoveField(idx, -1)}
                                  disabled={idx === 0}
                                  aria-label="Geser ke atas"
                                  className="cursor-pointer rounded p-1 text-slate-500 hover:bg-slate-200 disabled:opacity-30"
                                >
                                  <ArrowUp className="h-3 w-3" />
                                </button>
                                <button
                                  type="button"
                                  onClick={() => handleMoveField(idx, 1)}
                                  disabled={idx === activeApp.fields.length - 1}
                                  aria-label="Geser ke bawah"
                                  className="cursor-pointer rounded p-1 text-slate-500 hover:bg-slate-200 disabled:opacity-30"
                                >
                                  <ArrowDown className="h-3 w-3" />
                                </button>
                              </div>
                            </td>
                            <td className="px-2.5 py-2">
                              <input
                                type="text"
                                value={f.label}
                                onChange={(e) => handleUpdateField(f.id, { label: e.target.value })}
                                className="w-36 rounded border border-slate-200 px-2 py-1 text-xs text-slate-900 focus:border-blue-500 focus:outline-none"
                              />
                            </td>
                            <td className="px-2.5 py-2">
                              <input
                                type="text"
                                value={f.key}
                                onChange={(e) => handleUpdateField(f.id, { key: e.target.value })}
                                className="w-36 rounded border border-slate-200 px-2 py-1 font-mono text-[11px] text-slate-800 focus:border-blue-500 focus:outline-none"
                              />
                            </td>
                            <td className="px-2.5 py-2">
                              <select
                                value={f.type}
                                onChange={(e) =>
                                  handleUpdateField(f.id, { type: e.target.value as FieldInputType })
                                }
                                className="rounded border border-slate-200 bg-white px-2 py-1 text-xs text-slate-800 focus:border-blue-500 focus:outline-none"
                              >
                                <option value="text">Text</option>
                                <option value="number">Number</option>
                                <option value="select">Dropdown</option>
                                <option value="date">Date</option>
                                <option value="flag">Flag Y/N</option>
                              </select>
                            </td>
                            {activeApp.requestFormat === 'fixed_width' && (
                              <>
                                <td className="px-2.5 py-2">
                                  <input
                                    type="text"
                                    inputMode="numeric"
                                    value={String(f.length ?? 10)}
                                    onChange={(e) => {
                                      const n = Number.parseInt(e.target.value.replace(/\D/g, ''), 10);
                                      handleUpdateField(f.id, {
                                        length: Number.isNaN(n) ? 1 : Math.min(200, Math.max(1, n)),
                                      });
                                    }}
                                    className="w-16 rounded border border-slate-200 px-2 py-1 font-mono text-xs text-slate-900 tabular-nums focus:border-blue-500 focus:outline-none"
                                  />
                                </td>
                                <td className="px-2.5 py-2">
                                  <select
                                    value={f.pad ?? 'space_right'}
                                    onChange={(e) =>
                                      handleUpdateField(f.id, { pad: e.target.value as PadRule })
                                    }
                                    className="rounded border border-slate-200 bg-white px-2 py-1 text-xs text-slate-800 focus:border-blue-500 focus:outline-none"
                                  >
                                    <option value="space_right">Spasi Kanan</option>
                                    <option value="zero_left">Nol Kiri (0)</option>
                                    <option value="space_left">Spasi Kiri</option>
                                  </select>
                                </td>
                              </>
                            )}
                            <td className="px-2.5 py-2">
                              <input
                                type="text"
                                value={f.defaultValue}
                                onChange={(e) =>
                                  handleUpdateField(f.id, { defaultValue: e.target.value })
                                }
                                className="w-28 rounded border border-slate-200 px-2 py-1 font-mono text-[11px] text-slate-800 focus:border-blue-500 focus:outline-none"
                              />
                            </td>
                            <td className="px-2.5 py-2 text-center">
                              <input
                                type="checkbox"
                                checked={f.required}
                                onChange={(e) =>
                                  handleUpdateField(f.id, { required: e.target.checked })
                                }
                                className="h-3.5 w-3.5 rounded border-slate-300 text-blue-700"
                              />
                            </td>
                            <td className="px-2.5 py-2 text-right">
                              <button
                                type="button"
                                onClick={() => handleRemoveField(f.id)}
                                aria-label={`Hapus field ${f.label}`}
                                className="cursor-pointer rounded p-1 text-slate-400 hover:bg-red-50 hover:text-red-600"
                              >
                                <Trash2 className="h-3.5 w-3.5" />
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}

                {/* Sub-tab 3: Output Table & Summary Designer */}
                {designSubTab === 'output' && (
                  <div className="mt-4 space-y-6">
                    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                      <div className="space-y-1">
                        <label className="text-xs font-semibold text-slate-700">
                          Pola Tampilan Respon
                        </label>
                        <select
                          value={activeApp.outputLayout}
                          onChange={(e) =>
                            updateActiveApp((p) => ({
                              ...p,
                              outputLayout: e.target.value as OutputLayout,
                            }))
                          }
                          className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
                        >
                          <option value="summary_and_table">Kartu Ringkasan + Tabel Baris</option>
                          <option value="table_only">Tabel Baris Saja</option>
                          <option value="summary_only">Kartu Ringkasan Saja (1 Data)</option>
                        </select>
                      </div>
                      <div className="space-y-1">
                        <label className="text-xs font-semibold text-slate-700">
                          {activeApp.responseFormat === 'fixed_width'
                            ? 'Blok Baris Berulang Fixed-Width (start:panjangBaris)'
                            : activeApp.responseFormat === 'xml'
                              ? 'XML Path Elemen Berulang (Array)'
                              : 'JSON Path Array Baris Tabel'}
                        </label>
                        <input
                          type="text"
                          value={activeApp.listSourcePath ?? ''}
                          onChange={(e) =>
                            updateActiveApp((p) => ({ ...p, listSourcePath: e.target.value }))
                          }
                          placeholder={
                            activeApp.responseFormat === 'fixed_width'
                              ? '62:48'
                              : activeApp.responseFormat === 'xml'
                                ? 'Response.Body.Items.Item'
                                : 'data.mutations'
                          }
                          className="w-full rounded-md border border-slate-300 px-3 py-2 font-mono text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
                        />
                      </div>
                    </div>

                    {/* Summary Card Mappings */}
                    <div>
                      <div className="flex items-center justify-between">
                        <h3 className="text-xs font-bold text-slate-800">
                          Field Ringkasan Atas ({activeApp.summaryMappings.length})
                        </h3>
                        <button
                          type="button"
                          onClick={handleAddSummary}
                          className="inline-flex cursor-pointer items-center gap-1 rounded border border-slate-200 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                        >
                          <Plus className="h-3 w-3" />
                          <span>Tambah Ringkasan</span>
                        </button>
                      </div>
                      <div className="mt-2 overflow-x-auto">
                        <table className="w-full border-collapse text-left text-xs">
                          <thead>
                            <tr className="border-b border-slate-200 bg-slate-50 font-semibold text-slate-600">
                              <th className="px-2.5 py-2">Label Tampilan</th>
                              <th className="px-2.5 py-2">
                                {activeApp.responseFormat === 'fixed_width'
                                  ? 'Posisi Potong (start:len)'
                                  : activeApp.responseFormat === 'xml'
                                    ? 'XML Tag Path'
                                    : 'JSON Path'}
                              </th>
                              <th className="px-2.5 py-2">Format</th>
                              <th className="px-2.5 py-2 text-right">Hapus</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-slate-100">
                            {activeApp.summaryMappings.map((s) => (
                              <tr key={s.id}>
                                <td className="px-2.5 py-1.5">
                                  <input
                                    type="text"
                                    value={s.label}
                                    onChange={(e) =>
                                      handleUpdateSummary(s.id, { label: e.target.value })
                                    }
                                    className="w-40 rounded border border-slate-200 px-2 py-1 text-xs"
                                  />
                                </td>
                                <td className="px-2.5 py-1.5">
                                  <input
                                    type="text"
                                    value={s.source}
                                    onChange={(e) =>
                                      handleUpdateSummary(s.id, { source: e.target.value })
                                    }
                                    className="w-52 rounded border border-slate-200 px-2 py-1 font-mono text-[11px]"
                                  />
                                </td>
                                <td className="px-2.5 py-1.5">
                                  <select
                                    value={s.format}
                                    onChange={(e) =>
                                      handleUpdateSummary(s.id, {
                                        format: e.target.value as OutputFormat,
                                      })
                                    }
                                    className="rounded border border-slate-200 bg-white px-2 py-1 text-xs"
                                  >
                                    <option value="text">Teks Biasa</option>
                                    <option value="currency">Nominal (Rp)</option>
                                    <option value="date">Tanggal (DD/MM/YYYY)</option>
                                    <option value="status_rc">Status RC (00 = OK)</option>
                                  </select>
                                </td>
                                <td className="px-2.5 py-1.5 text-right">
                                  <button
                                    type="button"
                                    onClick={() =>
                                      updateActiveApp((p) => ({
                                        ...p,
                                        summaryMappings: p.summaryMappings.filter(
                                          (x) => x.id !== s.id
                                        ),
                                      }))
                                    }
                                    className="cursor-pointer rounded p-1 text-slate-400 hover:text-red-600"
                                  >
                                    <Trash2 className="h-3.5 w-3.5" />
                                  </button>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>

                    {/* Output Table Columns Editor */}
                    {activeApp.outputLayout !== 'summary_only' && (
                      <div>
                        <div className="flex items-center justify-between">
                          <h3 className="text-xs font-bold text-slate-800">
                            Kolom Tabel Output ({activeApp.outputColumns.length})
                          </h3>
                          <button
                            type="button"
                            onClick={handleAddColumn}
                            className="inline-flex cursor-pointer items-center gap-1 rounded border border-slate-200 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                          >
                            <Plus className="h-3 w-3" />
                            <span>Tambah Kolom</span>
                          </button>
                        </div>
                        <div className="mt-2 overflow-x-auto">
                          <table className="w-full border-collapse text-left text-xs">
                            <thead>
                              <tr className="border-b border-slate-200 bg-slate-50 font-semibold text-slate-600">
                                <th className="px-2.5 py-2">Judul Kolom</th>
                                <th className="px-2.5 py-2">
                                  {activeApp.responseFormat === 'fixed_width'
                                    ? 'Slice Relatif (start:len)'
                                    : activeApp.responseFormat === 'xml'
                                      ? 'Tag XML Anak'
                                      : 'Field JSON Baris'}
                                </th>
                                <th className="px-2.5 py-2">Format</th>
                                <th className="px-2.5 py-2">Rata</th>
                                <th className="px-2.5 py-2 text-right">Hapus</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-100">
                              {activeApp.outputColumns.map((c) => (
                                <tr key={c.id}>
                                  <td className="px-2.5 py-1.5">
                                    <input
                                      type="text"
                                      value={c.header}
                                      onChange={(e) =>
                                        handleUpdateColumn(c.id, { header: e.target.value })
                                      }
                                      className="w-40 rounded border border-slate-200 px-2 py-1 text-xs"
                                    />
                                  </td>
                                  <td className="px-2.5 py-1.5">
                                    <input
                                      type="text"
                                      value={c.source}
                                      onChange={(e) =>
                                        handleUpdateColumn(c.id, { source: e.target.value })
                                      }
                                      className="w-40 rounded border border-slate-200 px-2 py-1 font-mono text-[11px]"
                                    />
                                  </td>
                                  <td className="px-2.5 py-1.5">
                                    <select
                                      value={c.format}
                                      onChange={(e) =>
                                        handleUpdateColumn(c.id, {
                                          format: e.target.value as OutputFormat,
                                        })
                                      }
                                      className="rounded border border-slate-200 bg-white px-2 py-1 text-xs"
                                    >
                                      <option value="text">Teks</option>
                                      <option value="currency">Nominal (Rp)</option>
                                      <option value="date">Tanggal</option>
                                      <option value="status_rc">Status RC</option>
                                    </select>
                                  </td>
                                  <td className="px-2.5 py-1.5">
                                    <select
                                      value={c.align}
                                      onChange={(e) =>
                                        handleUpdateColumn(c.id, {
                                          align: e.target.value as OutputAlign,
                                        })
                                      }
                                      className="rounded border border-slate-200 bg-white px-2 py-1 text-xs"
                                    >
                                      <option value="left">Kiri</option>
                                      <option value="right">Kanan</option>
                                    </select>
                                  </td>
                                  <td className="px-2.5 py-1.5 text-right">
                                    <button
                                      type="button"
                                      onClick={() =>
                                        updateActiveApp((p) => ({
                                          ...p,
                                          outputColumns: p.outputColumns.filter((x) => x.id !== c.id),
                                        }))
                                      }
                                      className="cursor-pointer rounded p-1 text-slate-400 hover:text-red-600"
                                    >
                                      <Trash2 className="h-3.5 w-3.5" />
                                    </button>
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}
          </section>

          {/* ================= OUTPUT PANEL (BATCH OR SINGLE HIT) ================= */}
          {workspaceMode === 'run' && batchRows && (
            <section className="overflow-hidden rounded-lg border border-slate-200 bg-white">
              <div className="flex items-center justify-between border-b border-slate-200 bg-slate-50 px-5 py-3">
                <div>
                  <h3 className="text-sm font-bold text-slate-900">
                    Hasil Simulasi Bulk Excel ({batchRows.length} baris diproses)
                  </h3>
                  <p className="text-xs text-slate-500">
                    Satu form yang sama bisa langsung dipakai untuk hit satuan maupun unggah file Excel massal.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setBatchRows(null)}
                  className="cursor-pointer rounded border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium text-slate-600 hover:bg-slate-100"
                >
                  Tutup Batch
                </button>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full border-collapse text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 bg-slate-50/70 font-semibold text-slate-600">
                      <th className="w-14 px-4 py-2.5 text-right">Baris</th>
                      <th className="px-4 py-2.5">Input Utama</th>
                      <th className="px-4 py-2.5">Status Respon</th>
                      <th className="px-4 py-2.5 text-right">Nilai Hasil Utama</th>
                      <th className="w-24 px-4 py-2.5 text-right">Durasi</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {batchRows.map((row) => (
                      <tr key={row.rowNo} className="hover:bg-slate-50/70">
                        <td className="px-4 py-2.5 text-right font-mono text-slate-500 tabular-nums">
                          #{row.rowNo}
                        </td>
                        <td className="px-4 py-2.5 font-mono text-slate-800">{row.inputSummary}</td>
                        <td className="px-4 py-2.5">
                          <span
                            className={`inline-flex items-center gap-1 font-semibold ${
                              row.ok ? 'text-emerald-700' : 'text-red-600'
                            }`}
                          >
                            {row.ok ? (
                              <CheckCircle2 className="h-3.5 w-3.5" />
                            ) : (
                              <XCircle className="h-3.5 w-3.5" />
                            )}
                            {row.statusLabel}
                          </span>
                        </td>
                        <td className="px-4 py-2.5 text-right font-mono font-semibold text-slate-900 tabular-nums">
                          {row.primaryValue}
                        </td>
                        <td className="px-4 py-2.5 text-right font-mono text-slate-500 tabular-nums">
                          {row.durationMs} ms
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {workspaceMode === 'run' && !batchRows && (
            <section className="overflow-hidden rounded-lg border border-slate-200 bg-white">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-slate-50 px-5 py-3">
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span className="font-bold text-slate-900">
                    Hasil Respon ({payloadFormatLabel(activeApp.responseFormat)})
                  </span>
                  {activeResult && (
                    <>
                      <span aria-hidden="true" className="text-slate-300">
                        ·
                      </span>
                      <span
                        className={`inline-flex items-center gap-1 font-semibold ${
                          activeResult.ok ? 'text-emerald-700' : 'text-red-600'
                        }`}
                      >
                        {activeResult.ok ? (
                          <CheckCircle2 className="h-3.5 w-3.5" />
                        ) : (
                          <XCircle className="h-3.5 w-3.5" />
                        )}
                        {activeResult.statusLabel}
                      </span>
                      <span aria-hidden="true" className="text-slate-300">
                        ·
                      </span>
                      <span className="font-mono text-slate-500 tabular-nums">
                        {activeResult.durationMs} ms
                      </span>
                    </>
                  )}
                </div>

                {activeResult && (
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setShowRawResponse((v) => !v)}
                      className="cursor-pointer rounded border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
                    >
                      {showRawResponse
                        ? 'Tampilan Pola Tabel'
                        : `Lihat Raw ${payloadFormatLabel(activeApp.responseFormat)}`}
                    </button>
                    {activeResult.rows.length > 0 && (
                      <button
                        type="button"
                        onClick={handleDownloadCsv}
                        className="inline-flex cursor-pointer items-center gap-1 rounded bg-slate-900 px-2.5 py-1 text-xs font-semibold text-white hover:bg-slate-800"
                      >
                        <Download className="h-3 w-3" />
                        <span>Export CSV</span>
                      </button>
                    )}
                  </div>
                )}
              </div>

              {!activeResult ? (
                <div className="flex flex-col items-center justify-center px-6 py-12 text-center">
                  <p className="text-sm font-semibold text-slate-800">
                    Belum ada hasil hit untuk menu ini
                  </p>
                  <p className="mt-1 max-w-md text-xs text-slate-500">
                    Isi form di atas lalu klik <strong>Hit Request</strong> untuk melihat ringkasan dan tabel hasil sesuai desain output Anda.
                  </p>
                  <button
                    type="button"
                    onClick={handleHitRequest}
                    className="mt-4 inline-flex cursor-pointer items-center gap-2 rounded-md bg-blue-700 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-800"
                  >
                    <Play className="h-3.5 w-3.5" />
                    <span>Jalankan Hit Pertama</span>
                  </button>
                </div>
              ) : showRawResponse ? (
                <pre className="max-h-80 overflow-auto bg-slate-950 p-4 font-mono text-xs leading-relaxed text-slate-100 whitespace-pre-wrap break-all">
                  {activeResult.rawResponse}
                </pre>
              ) : (
                <div className="divide-y divide-slate-200">
                  {/* Summary Strip */}
                  {activeApp.outputLayout !== 'table_only' &&
                    activeResult.summaryItems.length > 0 && (
                      <div className="grid grid-cols-2 divide-y divide-slate-100 sm:grid-cols-3 lg:grid-cols-5 lg:divide-x lg:divide-y-0">
                        {activeResult.summaryItems.map((item) => {
                          const formatted = formatOutputCell(item.value, item.format);
                          const isOkStatus =
                            item.format === 'status_rc' && formatted.includes('APPROVED');
                          const isErrStatus =
                            item.format === 'status_rc' && formatted.includes('REJECTED');
                          return (
                            <div key={item.label} className="px-4 py-3.5">
                              <p className="text-[11px] font-medium text-slate-500">{item.label}</p>
                              <p
                                className={`mt-1 truncate text-sm font-bold tabular-nums ${
                                  isOkStatus
                                    ? 'text-emerald-700'
                                    : isErrStatus
                                      ? 'text-red-600'
                                      : 'text-slate-900'
                                }`}
                                title={formatted}
                              >
                                {formatted}
                              </p>
                            </div>
                          );
                        })}
                      </div>
                    )}

                  {/* Custom Output Table */}
                  {activeApp.outputLayout !== 'summary_only' && (
                    <div className="overflow-x-auto">
                      {activeResult.rows.length === 0 ? (
                        <p className="px-5 py-6 text-xs text-slate-500">
                          Tidak ada baris rincian pada respon ini (atau respon mengembalikan status error).
                        </p>
                      ) : (
                        <table className="w-full border-collapse text-left text-xs">
                          <thead>
                            <tr className="border-b border-slate-200 bg-slate-50 font-semibold text-slate-600">
                              <th className="w-12 px-4 py-2.5 text-right">#</th>
                              {activeResult.columns.map((col) => (
                                <th
                                  key={col.id}
                                  className={`px-4 py-2.5 ${
                                    col.align === 'right' ? 'text-right' : 'text-left'
                                  }`}
                                >
                                  {col.header}
                                </th>
                              ))}
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-slate-100">
                            {activeResult.rows.map((row, idx) => (
                              <tr key={idx} className="hover:bg-slate-50/70">
                                <td className="px-4 py-2.5 text-right font-mono text-slate-400 tabular-nums">
                                  {idx + 1}
                                </td>
                                {activeResult.columns.map((col) => {
                                  const cell = formatOutputCell(row[col.id] ?? '', col.format);
                                  return (
                                    <td
                                      key={col.id}
                                      className={`px-4 py-2.5 ${
                                        col.align === 'right'
                                          ? 'text-right font-mono font-semibold text-slate-900 tabular-nums'
                                          : col.format === 'date'
                                            ? 'font-mono text-slate-700 tabular-nums'
                                            : 'text-slate-800'
                                      }`}
                                    >
                                      {cell}
                                    </td>
                                  );
                                })}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      )}
                    </div>
                  )}
                </div>
              )}
            </section>
          )}
        </div>
      </div>

      {/* Modal: Auto-Import Fields from JSON, XML, or DSPFF */}
      {importOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4"
          onClick={() => setImportOpen(false)}
        >
          <div
            className="w-full max-w-xl rounded-lg border border-slate-200 bg-white shadow-xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3.5">
              <div>
                <h3 className="text-sm font-bold text-slate-900">
                  Auto-Generate Field dari Contoh Payload
                </h3>
                <p className="text-xs text-slate-500">
                  Pilih format sumber (JSON, XML, atau DSPFF Fixed-Width) lalu tempel contohnya untuk membuat seluruh field otomatis.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setImportOpen(false)}
                aria-label="Tutup modal impor"
                className="cursor-pointer rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="space-y-3 p-5">
              <div className="flex items-center gap-1.5">
                {(
                  [
                    { key: 'xml', label: 'Contoh XML', sample: SAMPLE_XML_IMPORT },
                    { key: 'json', label: 'Contoh JSON', sample: SAMPLE_JSON_IMPORT },
                    { key: 'fixed_width', label: 'Output DSPFF (Fixed)', sample: SAMPLE_DSPFF_IMPORT },
                  ] as const
                ).map((item) => (
                  <button
                    key={item.key}
                    type="button"
                    onClick={() => {
                      setImportMode(item.key);
                      setImportText(item.sample);
                      setImportError('');
                    }}
                    className={`cursor-pointer rounded-md px-3 py-1.5 text-xs font-semibold transition-colors ${
                      importMode === item.key
                        ? 'bg-slate-900 text-white'
                        : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                    }`}
                  >
                    {item.label}
                  </button>
                ))}
              </div>
              <textarea
                rows={10}
                value={importText}
                onChange={(e) => setImportText(e.target.value)}
                className="w-full rounded-md border border-slate-300 bg-slate-50 p-3 font-mono text-xs text-slate-900 focus:border-blue-600 focus:bg-white focus:outline-none"
              />
              {importError && <p className="text-xs font-medium text-red-600">{importError}</p>}
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setImportOpen(false)}
                  className="cursor-pointer rounded-md border border-slate-200 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  Batal
                </button>
                <button
                  type="button"
                  onClick={handleRunImport}
                  className="cursor-pointer rounded-md bg-blue-700 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-800"
                >
                  Generate Field Form
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
