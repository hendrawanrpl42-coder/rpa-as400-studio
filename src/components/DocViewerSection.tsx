import { useEffect, useState } from 'react';
import { Check, Copy, Download, Search } from 'lucide-react';

type DocChoice = 'readme' | 'compile' | 'handover';

const DOC_CONFIG: Record<DocChoice, { title: string; filename: string; href: string }> = {
  readme: {
    title: 'README.md (Dokumentasi Lengkap v22.31)',
    filename: 'README.md',
    href: '/downloads/v22_31/README.md',
  },
  compile: {
    title: 'CARA_COMPILE_1EXE.txt (Panduan Jalankan Aman & PyInstaller Offline)',
    filename: 'CARA_COMPILE_1EXE.txt',
    href: '/downloads/v22_31/CARA_COMPILE_1EXE.txt',
  },
  handover: {
    title: 'HANDOVER_PROGRESS_v22_31.md (Ringkasan Handover)',
    filename: 'HANDOVER_PROGRESS_v22_31.md',
    href: '/downloads/v22_31/HANDOVER_PROGRESS_v22_31.md',
  },
};

export function DocViewerSection() {
  const [docKey, setDocKey] = useState<DocChoice>('readme');
  const [content, setContent] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string>('');
  const [searchTerm, setSearchTerm] = useState('');
  const [copied, setCopied] = useState(false);

  const activeDoc = DOC_CONFIG[docKey];

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError('');
    fetch(activeDoc.href)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.text();
      })
      .then((txt) => {
        if (!cancelled) {
          setContent(txt);
          setLoading(false);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setError(`Gagal memuat ${activeDoc.filename}.`);
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [activeDoc.href, activeDoc.filename]);

  const displayedText = (() => {
    const q = searchTerm.trim().toLowerCase();
    if (!q) return content;
    const matchedLines = content
      .split(/\r?\n/)
      .filter((line) => line.toLowerCase().includes(q));
    return matchedLines.length > 0
      ? matchedLines.join('\n')
      : `Tidak ditemukan baris yang mengandung "${searchTerm}".`;
  })();

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(content);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      // Clipboard unavailable
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-slate-900">Dokumentasi &amp; Panduan Build</h1>
          <p className="mt-1 text-sm text-slate-600">
            Baca langsung isi file <code className="font-mono text-xs">README.md</code> dan{' '}
            <code className="font-mono text-xs">CARA_COMPILE_1EXE.txt</code> yang disertakan dalam ZIP.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleCopy}
            className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            {copied ? <Check className="h-3.5 w-3.5 text-emerald-600" /> : <Copy className="h-3.5 w-3.5" />}
            <span>{copied ? 'Tersalin' : 'Salin Teks'}</span>
          </button>
          <a
            href={activeDoc.href}
            download={activeDoc.filename}
            className="inline-flex items-center gap-1.5 rounded-md bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
          >
            <Download className="h-3.5 w-3.5" />
            <span>Unduh {activeDoc.filename}</span>
          </a>
        </div>
      </div>

      <div className="overflow-hidden rounded-lg border border-slate-200 bg-white shadow-xs">
        <div className="flex flex-col gap-3 border-b border-slate-200 bg-slate-50 px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={() => setDocKey('readme')}
              className={`rounded-md px-3 py-1.5 text-xs font-semibold transition-colors ${
                docKey === 'readme'
                  ? 'bg-white text-slate-900 shadow-xs ring-1 ring-slate-200'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              README.md
            </button>
            <button
              type="button"
              onClick={() => setDocKey('compile')}
              className={`rounded-md px-3 py-1.5 text-xs font-semibold transition-colors ${
                docKey === 'compile'
                  ? 'bg-white text-slate-900 shadow-xs ring-1 ring-slate-200'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              CARA_COMPILE_1EXE.txt
            </button>
            <button
              type="button"
              onClick={() => setDocKey('handover')}
              className={`rounded-md px-3 py-1.5 text-xs font-semibold transition-colors ${
                docKey === 'handover'
                  ? 'bg-white text-slate-900 shadow-xs ring-1 ring-slate-200'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              HANDOVER_PROGRESS_v22_31.md
            </button>
          </div>

          <div className="relative">
            <Search className="pointer-events-none absolute top-1/2 left-2.5 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Saring baris dokumen..."
              className="w-full rounded-md border border-slate-200 bg-white py-1.5 pr-3 pl-8 text-xs text-slate-800 placeholder:text-slate-400 focus:border-blue-500 focus:outline-none sm:w-64"
            />
          </div>
        </div>

        <div className="max-h-[68vh] overflow-auto p-5">
          {loading ? (
            <p className="text-xs text-slate-500">Memuat {activeDoc.filename}...</p>
          ) : error ? (
            <p className="text-xs text-red-600">{error}</p>
          ) : (
            <pre className="whitespace-pre-wrap font-mono text-xs leading-relaxed text-slate-800">
              {displayedText}
            </pre>
          )}
        </div>
      </div>
    </div>
  );
}
