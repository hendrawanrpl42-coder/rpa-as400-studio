import { useState } from 'react';
import {
  AlertCircle,
  Check,
  Copy,
  Database,
  Download,
  ExternalLink,
  FileCode2,
  FileText,
  Loader2,
  Package,
  ShieldCheck,
  Terminal,
} from 'lucide-react';
import { RELEASE_FILES, RELEASE_META, formatBytes, type ReleaseFileEntry } from '../utils/releaseData';
import { downloadVerifiedReleaseFile, downloadVerifiedReleaseZip } from '../utils/verifiedDownload';

const COMPILE_CMD = `# 1) Uji seluruh 206 unit test v1.0
& $PY_EXE test_rpa_studio_suite.py

# 2) Paling aman dari blokir EDR/Antivirus: jalankan langsung via Python Embedded
& $PY_EXE rpa_studio.py

# 3) Atau compile --onedir (tanpa temp unpack _MEI seperti --onefile)
& $PYI_EXE --onedir --noconsole --clean --name RPA_Studio_App --paths . \`
  --hidden-import=studio_ui \`
  --hidden-import=rpa_table_core \`
  --hidden-import=rpa_integrations \`
  --hidden-import=rpa_engine_as400 \`
  --hidden-import=rpa_mail_owa \`
  rpa_studio.py`;

interface OverviewSectionProps {
  onNavigate: (tab: 'sql-sim' | 'fixes' | 'readme' | 'tests') => void;
}

export function OverviewSection({ onNavigate }: OverviewSectionProps) {
  const [copiedSha, setCopiedSha] = useState(false);
  const [copiedCmd, setCopiedCmd] = useState(false);
  const [zipDownloading, setZipDownloading] = useState(false);
  const [zipStatus, setZipStatus] = useState<{ kind: 'ok' | 'err'; text: string } | null>(null);
  const [downloadingFile, setDownloadingFile] = useState<string | null>(null);

  const handleCopy = async (text: string, setter: (v: boolean) => void) => {
    try {
      await navigator.clipboard.writeText(text);
      setter(true);
      window.setTimeout(() => setter(false), 1800);
    } catch {
      // Clipboard API unavailable in restricted context
    }
  };

  const handleDownloadZip = async () => {
    if (zipDownloading) return;
    setZipDownloading(true);
    setZipStatus(null);
    const result = await downloadVerifiedReleaseZip();
    setZipDownloading(false);
    if (result.ok) {
      setZipStatus({
        kind: 'ok',
        text: `ZIP terverifikasi utuh (${formatBytes(result.bytes ?? RELEASE_META.zipBytes)} · SHA-256 cocok 100%)`,
      });
    } else {
      setZipStatus({
        kind: 'err',
        text: result.error || 'Gagal memverifikasi arsip ZIP.',
      });
    }
  };

  const handleDownloadFile = async (file: ReleaseFileEntry) => {
    if (downloadingFile) return;
    setDownloadingFile(file.name);
    const result = await downloadVerifiedReleaseFile(file);
    setDownloadingFile(null);
    if (!result.ok) {
      setZipStatus({
        kind: 'err',
        text: result.error || `Gagal mengunduh ${file.name}.`,
      });
    }
  };

  return (
    <div className="space-y-6">
      {/* Primary Release Hero Card */}
      <section className="rounded-lg border border-slate-200 bg-white p-6 shadow-xs">
        <div className="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
          <div className="max-w-2xl space-y-2.5">
            <div className="flex items-center gap-2 text-xs font-semibold tracking-wide text-blue-700 uppercase">
              <Package className="h-3.5 w-3.5" />
              <span>Find Data Verbatim Fixed-Width Spacing + Variabel Data Bersih Setara Excel + Input Angka 100% Bebas Edit</span>
            </div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              RPA AS/400 Studio {RELEASE_META.version}
            </h1>
            <p className="text-sm leading-relaxed text-slate-600">
              Pembaruan <b>Spasi Fixed-Width 100% Verbatim</b> pada <code className="font-mono text-xs">TempDataStore</code> (<code className="font-mono text-xs">CL_1</code>, <code className="font-mono text-xs">SQL_1</code>) &amp; grid/variabel <b>Find Data</b> agar pemotongan posisi (<code className="font-mono text-xs">pos:</code>) dan rumus angka tidak pernah bergeser, dilengkapi <b>6 Variabel Data Bersih Setara Excel</b> (<code className="font-mono text-xs">[CL_CLEAN_OUT/JSON/ROW_COUNT]</code>, <code className="font-mono text-xs">[SQL_CLEAN_OUT/JSON/ROW_COUNT]</code>) + opsi <code className="font-mono text-xs">Data View: Raw | Clean</code>, serta perbaikan <b>input angka 100% bebas hapus &amp; edit seperti string</b> (termasuk digit pertama) di seluruh form &amp; Visual Pick &amp; Extract.
            </p>
            <div className="flex flex-wrap items-center gap-2 pt-1">
              <button
                type="button"
                onClick={() => onNavigate('sql-sim')}
                className="inline-flex cursor-pointer items-center gap-2 rounded-md border border-blue-200 bg-blue-50 px-3.5 py-2 text-xs font-semibold text-blue-800 transition-colors hover:bg-blue-100"
              >
                <Database className="h-3.5 w-3.5" />
                <span>Coba Langsung di Tab Simulasi Live SQL</span>
              </button>
              <a
                href={RELEASE_META.releasesUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 transition-colors hover:bg-slate-50"
              >
                <ExternalLink className="h-3.5 w-3.5" />
                <span>GitHub Releases (.EXE)</span>
              </a>
              <a
                href={RELEASE_META.actionsUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 transition-colors hover:bg-slate-50"
              >
                <ExternalLink className="h-3.5 w-3.5" />
                <span>Actions Build</span>
              </a>
            </div>
          </div>

          <div className="flex shrink-0 flex-col gap-2.5 sm:items-end">
            <button
              type="button"
              onClick={handleDownloadZip}
              disabled={zipDownloading}
              data-testid="download-zip-primary"
              className="inline-flex cursor-pointer items-center justify-center gap-2.5 rounded-md bg-blue-700 px-5 py-3 text-sm font-semibold text-white shadow-xs transition-colors hover:bg-blue-800 focus:ring-2 focus:ring-blue-600 focus:ring-offset-2 focus:outline-none disabled:cursor-wait disabled:opacity-75"
            >
              {zipDownloading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}
              <span>{zipDownloading ? 'Memverifikasi SHA-256...' : `Download ${RELEASE_META.zipName}`}</span>
            </button>
            <div className="flex items-center gap-2 text-xs text-slate-500 tabular-nums">
              <span>{formatBytes(RELEASE_META.zipBytes)}</span>
              <span>·</span>
              <span>10 file lengkap (Kode + README + Changelog + Unit Test)</span>
            </div>
            {zipStatus && (
              <div
                className={`flex items-center gap-1.5 text-xs font-medium ${
                  zipStatus.kind === 'ok' ? 'text-emerald-700' : 'text-red-700'
                }`}
              >
                {zipStatus.kind === 'ok' ? (
                  <ShieldCheck className="h-3.5 w-3.5 shrink-0" />
                ) : (
                  <AlertCircle className="h-3.5 w-3.5 shrink-0" />
                )}
                <span>{zipStatus.text}</span>
              </div>
            )}
          </div>
        </div>

        {/* Verified SHA-256 Bar */}
        <div className="mt-5 flex flex-wrap items-center justify-between gap-3 rounded-md border border-slate-200 bg-slate-50 px-3.5 py-2.5">
          <div className="flex min-w-0 items-center gap-2 text-xs text-slate-600">
            <ShieldCheck className="h-4 w-4 shrink-0 text-emerald-600" />
            <span className="font-medium text-slate-700">SHA-256 ZIP:</span>
            <code className="truncate font-mono text-[11px] text-slate-700">{RELEASE_META.zipSha256}</code>
          </div>
          <button
            type="button"
            onClick={() => handleCopy(RELEASE_META.zipSha256, setCopiedSha)}
            className="inline-flex items-center gap-1.5 rounded border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 transition-colors hover:bg-slate-100"
          >
            {copiedSha ? <Check className="h-3.5 w-3.5 text-emerald-600" /> : <Copy className="h-3.5 w-3.5" />}
            <span>{copiedSha ? 'Tersalin' : 'Salin Hash'}</span>
          </button>
        </div>
      </section>

      {/* 4-Column Verification KPI Strip */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <button
          type="button"
          onClick={() => onNavigate('fixes')}
          className="rounded-lg border border-slate-200 bg-white p-4 text-left transition-colors hover:border-blue-300"
        >
          <p className="text-xs font-medium text-slate-500">Bug Audit Diperbaiki</p>
          <p className="mt-1.5 text-2xl font-bold text-slate-900 tabular-nums">
            {RELEASE_META.totalFixes} / {RELEASE_META.totalFixes}
          </p>
          <p className="mt-1 text-xs text-slate-600">Excel, OWA, 5250, DSL, Studio &amp; UI</p>
        </button>

        <button
          type="button"
          onClick={() => onNavigate('tests')}
          className="rounded-lg border border-slate-200 bg-white p-4 text-left transition-colors hover:border-emerald-300"
        >
          <p className="text-xs font-medium text-slate-500">Unit Test Suite</p>
          <p className="mt-1.5 text-2xl font-bold text-emerald-700 tabular-nums">
            {RELEASE_META.passedTests} / {RELEASE_META.totalTests} PASS
          </p>
          <p className="mt-1 text-xs text-slate-600 tabular-nums">
            Dijalankan otomatis oleh GitHub Actions CI
          </p>
        </button>

        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <p className="text-xs font-medium text-slate-500">Quality Gate UI (HTML/JS)</p>
          <p className="mt-1.5 text-2xl font-bold text-slate-900 tabular-nums">{RELEASE_META.uiGateDivs} div</p>
          <p className="mt-1 text-xs text-slate-600 tabular-nums">
            {RELEASE_META.uiGateUniqueIds} unique IDs · node --check {RELEASE_META.uiGateNodeCheck}
          </p>
        </div>

        <button
          type="button"
          onClick={() => onNavigate('readme')}
          className="rounded-lg border border-slate-200 bg-white p-4 text-left transition-colors hover:border-blue-300"
        >
          <p className="text-xs font-medium text-slate-500">Target Lingkungan</p>
          <p className="mt-1.5 text-2xl font-bold text-slate-900">100% Offline</p>
          <p className="mt-1 text-xs text-slate-600">Python 3.14 · Pillow + openpyxl · 1-EXE</p>
        </button>
      </section>

      {/* Release Manifest Table */}
      <section className="overflow-hidden rounded-lg border border-slate-200 bg-white shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-5 py-4">
          <div>
            <h2 className="text-sm font-semibold text-slate-900">Isi Paket {RELEASE_META.zipName}</h2>
            <p className="text-xs text-slate-500">
              Seluruh file terverifikasi di dalam arsip ZIP — dapat juga diunduh satu per satu.
            </p>
          </div>
          <span className="font-mono text-xs text-slate-500 tabular-nums">{RELEASE_FILES.length} berkas</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-xs font-semibold text-slate-600">
                <th className="px-5 py-2.5">Nama Berkas</th>
                <th className="px-4 py-2.5">Fungsi &amp; Cakupan</th>
                <th className="px-4 py-2.5 text-right">Baris</th>
                <th className="px-4 py-2.5 text-right">Ukuran</th>
                <th className="px-4 py-2.5">SHA-256 (16)</th>
                <th className="px-5 py-2.5 text-right">Unduh</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {RELEASE_FILES.map((file) => {
                const isDoc = file.name.endsWith('.md') || file.name.endsWith('.txt');
                const isBusy = downloadingFile === file.name;
                return (
                  <tr key={file.name} className="transition-colors hover:bg-slate-50/80">
                    <td className="px-5 py-3 whitespace-nowrap">
                      <div className="flex items-center gap-2 font-mono text-xs font-semibold text-slate-900">
                        {isDoc ? (
                          <FileText className="h-3.5 w-3.5 shrink-0 text-slate-400" />
                        ) : (
                          <FileCode2 className="h-3.5 w-3.5 shrink-0 text-blue-600" />
                        )}
                        <span>{file.name}</span>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-600">{file.role}</td>
                    <td className="px-4 py-3 text-right font-mono text-xs whitespace-nowrap text-slate-600 tabular-nums">
                      {file.lines.toLocaleString('id-ID')}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-xs whitespace-nowrap text-slate-700 tabular-nums">
                      {formatBytes(file.bytes)}
                    </td>
                    <td className="px-4 py-3 font-mono text-[11px] whitespace-nowrap text-slate-500">{file.sha256}</td>
                    <td className="px-5 py-3 text-right whitespace-nowrap">
                      <button
                        type="button"
                        onClick={() => handleDownloadFile(file)}
                        disabled={Boolean(downloadingFile)}
                        className="inline-flex cursor-pointer items-center gap-1 rounded border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 transition-colors hover:border-blue-300 hover:text-blue-700 disabled:cursor-wait disabled:opacity-60"
                      >
                        {isBusy ? <Loader2 className="h-3 w-3 animate-spin" /> : <Download className="h-3 w-3" />}
                        <span>{isBusy ? 'Cek...' : 'Unduh'}</span>
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      {/* Quick Compile Card */}
      <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Terminal className="h-4 w-4 text-slate-600" />
            <h2 className="text-sm font-semibold text-slate-900">Perintah Cepat Uji &amp; Compile 1-EXE (PowerShell)</h2>
          </div>
          <button
            type="button"
            onClick={() => handleCopy(COMPILE_CMD, setCopiedCmd)}
            className="inline-flex items-center gap-1.5 rounded border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 transition-colors hover:bg-slate-100"
          >
            {copiedCmd ? <Check className="h-3.5 w-3.5 text-emerald-600" /> : <Copy className="h-3.5 w-3.5" />}
            <span>{copiedCmd ? 'Tersalin' : 'Salin Perintah'}</span>
          </button>
        </div>
        <pre className="mt-3 overflow-x-auto rounded-md bg-slate-900 p-4 font-mono text-xs leading-relaxed text-slate-100">
          {COMPILE_CMD}
        </pre>
      </section>
    </div>
  );
}
