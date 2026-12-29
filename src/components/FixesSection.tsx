import { useMemo, useState } from 'react';
import { CheckCircle2, Search } from 'lucide-react';
import {
  BUG_FIXES,
  FixCategory,
  FixSeverity,
  filterBugFixes,
} from '../utils/releaseData';

const CATEGORIES: Array<FixCategory | 'Semua'> = [
  'Semua',
  'Excel & Data',
  'OWA Mail',
  'Engine 5250 & DSL',
  'Studio & UI',
];

const SEVERITIES: Array<FixSeverity | 'Semua'> = ['Semua', 'Kritis', 'Tinggi', 'Menengah'];

function severityBadgeClass(sev: FixSeverity): string {
  if (sev === 'Kritis') return 'border-red-200 bg-red-50 text-red-700';
  if (sev === 'Tinggi') return 'border-amber-200 bg-amber-50 text-amber-800';
  return 'border-slate-200 bg-slate-100 text-slate-700';
}

export function FixesSection() {
  const [category, setCategory] = useState<FixCategory | 'Semua'>('Semua');
  const [severity, setSeverity] = useState<FixSeverity | 'Semua'>('Semua');
  const [query, setQuery] = useState('');

  const filtered = useMemo(
    () => filterBugFixes(BUG_FIXES, category, severity, query),
    [category, severity, query]
  );

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-slate-900">
            Daftar 20 Perbaikan Bug Audit (v22.4 &rarr; v22.5)
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Setiap temuan dilengkapi akar masalah, perbaikan kode yang diterapkan, serta uji regresi otomatis di{' '}
            <code className="font-mono text-xs text-slate-800">Test43V225BugFixesAuditHardening</code>.
          </p>
        </div>
        <div className="text-xs font-medium text-slate-500 tabular-nums">
          Menampilkan {filtered.length} dari {BUG_FIXES.length} perbaikan
        </div>
      </div>

      {/* Filter Toolbar */}
      <div className="rounded-lg border border-slate-200 bg-white p-4 shadow-xs">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap items-center gap-1.5" role="tablist" aria-label="Filter kategori perbaikan">
            {CATEGORIES.map((cat) => {
              const active = category === cat;
              return (
                <button
                  key={cat}
                  type="button"
                  onClick={() => setCategory(cat)}
                  className={`rounded-md px-3 py-1.5 text-xs font-semibold transition-colors ${
                    active
                      ? 'bg-slate-900 text-white'
                      : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50 hover:text-slate-900'
                  }`}
                >
                  {cat}
                </button>
              );
            })}
          </div>

          <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
            <select
              aria-label="Filter tingkat keparahan"
              value={severity}
              onChange={(e) => setSeverity(e.target.value as FixSeverity | 'Semua')}
              className="rounded-md border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 focus:border-blue-500 focus:outline-none"
            >
              {SEVERITIES.map((sev) => (
                <option key={sev} value={sev}>
                  Prioritas: {sev}
                </option>
              ))}
            </select>

            <div className="relative">
              <Search className="pointer-events-none absolute top-1/2 left-2.5 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Cari bug, file, fungsi..."
                className="w-full rounded-md border border-slate-200 bg-white py-1.5 pr-3 pl-8 text-xs text-slate-800 placeholder:text-slate-400 focus:border-blue-500 focus:outline-none sm:w-56"
              />
            </div>
          </div>
        </div>
      </div>

      {/* Fix Cards */}
      <div className="space-y-3">
        {filtered.length === 0 ? (
          <div className="rounded-lg border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
            Tidak ada perbaikan yang cocok dengan filter pencarian saat ini.
          </div>
        ) : (
          filtered.map((fix) => (
            <article
              key={fix.id}
              className="rounded-lg border border-slate-200 bg-white p-4 shadow-xs transition-colors hover:border-slate-300"
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-xs font-semibold text-blue-700">{fix.id}</span>
                  <span
                    className={`rounded border px-2 py-0.5 text-[11px] font-semibold ${severityBadgeClass(fix.severity)}`}
                  >
                    {fix.severity}
                  </span>
                  <span className="text-xs font-medium text-slate-500">{fix.category}</span>
                </div>
                <div className="flex flex-wrap items-center gap-1.5">
                  {fix.files.map((fn) => (
                    <code
                      key={fn}
                      className="rounded border border-slate-200 bg-slate-50 px-2 py-0.5 font-mono text-[11px] text-slate-700"
                    >
                      {fn}
                    </code>
                  ))}
                </div>
              </div>

              <h2 className="mt-2 text-sm font-semibold text-slate-900">{fix.title}</h2>

              <div className="mt-3 grid grid-cols-1 gap-3 border-t border-slate-100 pt-3 md:grid-cols-2">
                <div>
                  <p className="text-[11px] font-semibold tracking-wide text-slate-500 uppercase">Akar Masalah</p>
                  <p className="mt-1 text-xs leading-relaxed text-slate-600">{fix.rootCause}</p>
                </div>
                <div>
                  <p className="text-[11px] font-semibold tracking-wide text-emerald-700 uppercase">
                    Perbaikan v22.5
                  </p>
                  <p className="mt-1 text-xs leading-relaxed text-slate-700">{fix.resolution}</p>
                </div>
              </div>

              <div className="mt-3 flex items-center gap-1.5 border-t border-slate-100 pt-2.5 text-[11px] text-slate-500">
                <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-emerald-600" />
                <span>Teruji:</span>
                <code className="truncate font-mono text-slate-700">{fix.testCoverage}</code>
              </div>
            </article>
          ))
        )}
      </div>
    </div>
  );
}
