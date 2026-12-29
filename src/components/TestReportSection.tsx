import { useEffect, useMemo, useState } from 'react';
import { CheckCircle2, Download, Search, XCircle } from 'lucide-react';
import { ParsedTestSummary, parseUnittestReport } from '../utils/releaseData';

export function TestReportSection() {
  const [rawText, setRawText] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [viewMode, setViewMode] = useState<'table' | 'raw'>('table');
  const [onlyLatest, setOnlyLatest] = useState(false);
  const [query, setQuery] = useState('');

  useEffect(() => {
    let cancelled = false;
    fetch('/downloads/v22_31/HASIL_UNIT_TEST_v22_31.txt')
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.text();
      })
      .then((txt) => {
        if (!cancelled) {
          setRawText(txt);
          setLoading(false);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setError('Gagal memuat HASIL_UNIT_TEST_v22_31.txt.');
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const summary: ParsedTestSummary = useMemo(() => parseUnittestReport(rawText), [rawText]);

  const filteredCases = useMemo(() => {
    const q = query.trim().toLowerCase();
    return summary.cases.filter((tc) => {
      if (onlyLatest && !tc.suite.includes('Test73')) return false;
      if (!q) return true;
      return tc.method.toLowerCase().includes(q) || tc.suite.toLowerCase().includes(q);
    });
  }, [summary.cases, onlyLatest, query]);

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-slate-900">
            Hasil Eksekusi Unit Test (HASIL_UNIT_TEST_v22_31.txt)
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Keluaran asli eksekusi <code className="font-mono text-xs">test_rpa_v22_31_suite.py</code> — seluruh regresi
            v18–v22.30 dan skenario baru v22.31 untuk spasi fixed-width 100% verbatim di <code className="font-mono text-xs">TempDataStore</code> &amp; <code className="font-mono text-xs">Find Data</code> (kasus <code className="font-mono text-xs">DSPFF</code> &amp; <code className="font-mono text-xs">SQL_1</code>), 6 variabel bersih setara Excel (<code className="font-mono text-xs">[CL_CLEAN_*]</code> &amp; <code className="font-mono text-xs">[SQL_CLEAN_*]</code>), mode <code className="font-mono text-xs">data_view=clean</code>, serta input angka 100% bebas hapus/edit pada <code className="font-mono text-xs">Test73</code>.
          </p>
        </div>

        <a
          href="/downloads/v22_31/HASIL_UNIT_TEST_v22_31.txt"
          download="HASIL_UNIT_TEST_v22_31.txt"
          className="inline-flex items-center gap-1.5 rounded-md bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800"
        >
          <Download className="h-3.5 w-3.5" />
          <span>Unduh HASIL_UNIT_TEST_v22_31.txt</span>
        </a>
      </div>

      {/* Summary Bar */}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div className="rounded-lg border border-emerald-200 bg-emerald-50/70 px-4 py-3">
          <p className="text-xs font-medium text-emerald-800">Status Akhir</p>
          <p className="mt-1 text-lg font-bold text-emerald-800 tabular-nums">
            {summary.passed} / {summary.total} PASS ({summary.overallOk ? 'OK' : 'FAILED'})
          </p>
        </div>
        <div className="rounded-lg border border-slate-200 bg-white px-4 py-3">
          <p className="text-xs font-medium text-slate-500">Waktu Eksekusi</p>
          <p className="mt-1 text-lg font-bold text-slate-900 tabular-nums">{summary.durationSec} detik</p>
        </div>
        <div className="rounded-lg border border-slate-200 bg-white px-4 py-3">
          <p className="text-xs font-medium text-slate-500">Kegagalan / Error</p>
          <p className="mt-1 text-lg font-bold text-slate-900 tabular-nums">{summary.failed}</p>
        </div>
      </div>

      {/* Controls & Report */}
      <div className="overflow-hidden rounded-lg border border-slate-200 bg-white shadow-xs">
        <div className="flex flex-col gap-3 border-b border-slate-200 bg-slate-50 px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-wrap items-center gap-1.5">
            <button
              type="button"
              onClick={() => setViewMode('table')}
              className={`rounded-md px-3 py-1.5 text-xs font-semibold ${
                viewMode === 'table'
                  ? 'bg-white text-slate-900 shadow-xs ring-1 ring-slate-200'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Tabel Terstruktur ({summary.cases.length})
            </button>
            <button
              type="button"
              onClick={() => setViewMode('raw')}
              className={`rounded-md px-3 py-1.5 text-xs font-semibold ${
                viewMode === 'raw'
                  ? 'bg-white text-slate-900 shadow-xs ring-1 ring-slate-200'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Log Mentah (.txt)
            </button>

            {viewMode === 'table' && (
              <label className="ml-2 inline-flex cursor-pointer items-center gap-1.5 text-xs font-medium text-slate-700">
                <input
                  type="checkbox"
                  checked={onlyLatest}
                  onChange={(e) => setOnlyLatest(e.target.checked)}
                  className="h-3.5 w-3.5 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                />
                <span>Khusus Test73 (v22.31)</span>
              </label>
            )}
          </div>

          {viewMode === 'table' && (
            <div className="relative">
              <Search className="pointer-events-none absolute top-1/2 left-2.5 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Cari nama test / suite..."
                className="w-full rounded-md border border-slate-200 bg-white py-1.5 pr-3 pl-8 text-xs text-slate-800 placeholder:text-slate-400 focus:border-blue-500 focus:outline-none sm:w-60"
              />
            </div>
          )}
        </div>

        {loading ? (
          <div className="p-6 text-xs text-slate-500">Memuat hasil unit test...</div>
        ) : error ? (
          <div className="p-6 text-xs text-red-600">{error}</div>
        ) : viewMode === 'raw' ? (
          <pre className="max-h-[64vh] overflow-auto bg-slate-950 p-5 font-mono text-[11px] leading-relaxed text-slate-100">
            {rawText}
          </pre>
        ) : (
          <div className="max-h-[64vh] overflow-y-auto">
            <table className="w-full table-fixed border-collapse text-left text-xs">
              <thead className="sticky top-0 z-10 border-b border-slate-200 bg-slate-50 font-semibold text-slate-600">
                <tr>
                  <th className="w-14 px-4 py-2.5 text-right">#</th>
                  <th className="w-[36%] px-4 py-2.5">Suite Uji</th>
                  <th className="px-4 py-2.5">Kasus Uji</th>
                  <th className="w-24 px-4 py-2.5 text-right">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredCases.map((tc) => (
                  <tr key={`${tc.index}-${tc.method}`} className="hover:bg-slate-50/70">
                    <td className="px-4 py-2 text-right font-mono text-slate-400 tabular-nums">{tc.index}</td>
                    <td className="px-4 py-2 font-mono text-[11px] break-words text-slate-600">{tc.suite}</td>
                    <td className="px-4 py-2 font-mono text-[11px] break-words text-slate-900">{tc.method}</td>
                    <td className="px-4 py-2 text-right whitespace-nowrap">
                      {tc.status === 'PASS' ? (
                        <span className="inline-flex items-center gap-1 font-semibold text-emerald-700">
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          PASS
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 font-semibold text-red-600">
                          <XCircle className="h-3.5 w-3.5" />
                          {tc.status}
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
