import { useState } from 'react';
import {
  BookOpen,
  Bug,
  ClipboardList,
  Database,
  Download,
  FlaskConical,
  LayoutTemplate,
  Loader2,
  Menu,
  PackageCheck,
  X,
} from 'lucide-react';
import { DocViewerSection } from './components/DocViewerSection';
import { FixesSection } from './components/FixesSection';
import { FormAppsDesignerSection } from './components/FormAppsDesignerSection';
import { OverviewSection } from './components/OverviewSection';
import { SqlLiveSimulatorSection } from './components/SqlLiveSimulatorSection';
import { TestReportSection } from './components/TestReportSection';
import { UiConceptsSection } from './components/UiConceptsSection';
import { RELEASE_META } from './utils/releaseData';
import { downloadVerifiedReleaseZip } from './utils/verifiedDownload';

type TabKey = 'form-apps' | 'ui-concepts' | 'overview' | 'sql-sim' | 'fixes' | 'readme' | 'tests';

const NAV_ITEMS: Array<{ key: TabKey; label: string; count?: string; icon: typeof PackageCheck }> = [
  { key: 'overview', label: 'Paket & Download', count: '10 file', icon: PackageCheck },
  { key: 'form-apps', label: 'Form Apps', count: 'Desain', icon: ClipboardList },
  { key: 'sql-sim', label: 'Simulasi Live SQL', count: 'Live', icon: Database },
  { key: 'fixes', label: 'Audit 20 Perbaikan', count: '20', icon: Bug },
  { key: 'readme', label: 'README & Build', icon: BookOpen },
  { key: 'tests', label: 'Hasil Unit Test', count: '206 test', icon: FlaskConical },
  { key: 'ui-concepts', label: 'Konsep Rombak UI', count: '5 gambar', icon: LayoutTemplate },
];

export default function App() {
  const [activeTab, setActiveTab] = useState<TabKey>('form-apps');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [downloadingZip, setDownloadingZip] = useState(false);

  const selectTab = (key: TabKey) => {
    setActiveTab(key);
    setMobileMenuOpen(false);
  };

  const handleHeaderZipDownload = async () => {
    if (downloadingZip) return;
    setDownloadingZip(true);
    try {
      await downloadVerifiedReleaseZip();
    } finally {
      setDownloadingZip(false);
    }
  };

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-900">
      {/* Desktop Left Sidebar */}
      <aside className="sticky top-0 hidden h-screen w-64 shrink-0 flex-col border-r border-slate-200 bg-white lg:flex">
        <div className="border-b border-slate-200 px-5 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-md bg-slate-900 font-mono text-sm font-bold text-white">
              R
            </div>
            <div className="min-w-0">
              <div className="truncate text-sm font-bold text-slate-900">RPA AS/400 Studio</div>
              <div className="font-mono text-[11px] font-medium text-blue-700">{RELEASE_META.version}</div>
            </div>
          </div>
        </div>

        <nav className="flex-1 space-y-1 p-3" aria-label="Navigasi utama">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.key;
            return (
              <button
                key={item.key}
                type="button"
                onClick={() => selectTab(item.key)}
                className={`flex w-full items-center justify-between rounded-md px-3 py-2 text-left text-sm font-medium transition-colors ${
                  active
                    ? 'bg-blue-50 text-blue-800'
                    : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                }`}
              >
                <span className="flex items-center gap-2.5">
                  <Icon className={`h-4 w-4 ${active ? 'text-blue-700' : 'text-slate-400'}`} />
                  <span>{item.label}</span>
                </span>
                {item.count && (
                  <span
                    className={`font-mono text-[11px] tabular-nums ${
                      active ? 'font-semibold text-blue-700' : 'text-slate-400'
                    }`}
                  >
                    {item.count}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="border-t border-slate-200 p-4">
          <p className="text-[11px] leading-relaxed text-slate-500">
            Dual-Backend Auto-Detect (PCOMM COM + IBM i ACS EHLLAPI) · 100% Offline Windows 1-EXE.
          </p>
          <p className="mt-2 text-[11px] font-medium text-slate-600">{RELEASE_META.copyright}</p>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-900/40"
            onClick={() => setMobileMenuOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-10 flex w-64 flex-col bg-white shadow-xl">
            <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3.5">
              <span className="text-sm font-bold text-slate-900">RPA AS/400 Studio {RELEASE_META.version}</span>
              <button
                type="button"
                onClick={() => setMobileMenuOpen(false)}
                aria-label="Tutup menu"
                className="rounded p-1 text-slate-500 hover:bg-slate-100"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <nav className="flex-1 space-y-1 p-3">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const active = activeTab === item.key;
                return (
                  <button
                    key={item.key}
                    type="button"
                    onClick={() => selectTab(item.key)}
                    className={`flex w-full items-center justify-between rounded-md px-3 py-2 text-left text-sm font-medium ${
                      active ? 'bg-blue-50 text-blue-800' : 'text-slate-600 hover:bg-slate-100'
                    }`}
                  >
                    <span className="flex items-center gap-2.5">
                      <Icon className="h-4 w-4" />
                      <span>{item.label}</span>
                    </span>
                    {item.count && <span className="font-mono text-[11px] tabular-nums">{item.count}</span>}
                  </button>
                );
              })}
            </nav>
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-slate-200 bg-white/95 px-4 py-3 backdrop-blur-xs sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Buka navigasi"
              className="rounded-md border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-100 lg:hidden"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <span className="font-semibold text-slate-800">Rilis {RELEASE_META.version}</span>
              <span>/</span>
              <span>{NAV_ITEMS.find((i) => i.key === activeTab)?.label}</span>
            </div>
          </div>

          {activeTab !== 'overview' && (
            <button
              type="button"
              onClick={handleHeaderZipDownload}
              disabled={downloadingZip}
              className="inline-flex cursor-pointer items-center gap-1.5 rounded-md bg-blue-700 px-3 py-1.5 text-xs font-semibold text-white transition-colors hover:bg-blue-800 disabled:cursor-wait disabled:opacity-75"
            >
              {downloadingZip ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Download className="h-3.5 w-3.5" />}
              <span className="hidden sm:inline">{downloadingZip ? 'Memverifikasi...' : 'Download ZIP'}</span>
              <span className="sm:hidden">ZIP</span>
            </button>
          )}
        </header>

        <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
          {activeTab === 'form-apps' && <FormAppsDesignerSection />}
          {activeTab === 'ui-concepts' && <UiConceptsSection />}
          {activeTab === 'overview' && <OverviewSection onNavigate={(t) => selectTab(t)} />}
          {activeTab === 'sql-sim' && <SqlLiveSimulatorSection />}
          {activeTab === 'fixes' && <FixesSection />}
          {activeTab === 'readme' && <DocViewerSection />}
          {activeTab === 'tests' && <TestReportSection />}
        </main>

        <footer className="border-t border-slate-200 bg-white px-4 py-3 text-xs text-slate-500 sm:px-6">
          <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2">
            <span>RPA AS/400 Studio {RELEASE_META.version} · PCOMM COM &amp; IBM i ACS EHLLAPI</span>
            <span className="font-medium text-slate-700">{RELEASE_META.copyright}</span>
          </div>
        </footer>
      </div>
    </div>
  );
}
