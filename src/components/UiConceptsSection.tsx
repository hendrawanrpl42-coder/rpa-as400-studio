import { useEffect, useState } from 'react';
import { Columns2, Expand, LayoutGrid, Search, Sparkles, SlidersHorizontal, X } from 'lucide-react';
import calmLightImg from '../assets/images/v23_full_calm_light_1797179663313.jpg';
import calmDarkImg from '../assets/images/v23_full_calm_dark_1797179668747.jpg';
import cardAnatomyImg from '../assets/images/v23_card_anatomy_detail_1797179667294.jpg';
import searchImg from '../assets/images/universal_search_modal_1797179200343.jpg';
import operatorImg from '../assets/images/operator_simple_mode_1797179197843.jpg';

interface ConceptItem {
  id: string;
  group: 'redesign' | 'supporting';
  badge: string;
  title: string;
  subtitle: string;
  img: string;
  highlights: string[];
  pros: string;
}

const CONCEPTS: ConceptItem[] = [
  {
    id: 'card-anatomy',
    group: 'redesign',
    badge: 'Detail Kartu · 1-Klik Anti-Ribet',
    title: 'Anatomi Kartu Langkah Baru (Play · Dup · ON/OFF · Delete)',
    subtitle: 'Tidak polos dan tidak tersembunyi — seluruh aksi harian langsung tampil rapi di sisi kanan setiap kartu.',
    img: cardAnatomyImg,
    highlights: [
      'Sisi kiri kartu: drag handle (6 titik), checkbox bulk-select, titik breakpoint, nomor urut (#01), dan badge kategori warna kalem.',
      'Sisi kanan kartu: tombol langsung 1-klik ▶ Play, ⧉ Duplicate, saklar ON/OFF (Disable), dan 🗑 Delete dengan jarak lega.',
      'Saat diklik untuk edit, isi kartu dibagi 2 tab bersih (Dasar & Lanjutan); saat OFF, kartu meredup lembut agar langsung kentara.',
    ],
    pros: 'Cepat dijangkau tanpa klik menu titik tiga, namun tetap terasa lega dan nyaman dibaca.',
  },
  {
    id: 'full-light',
    group: 'redesign',
    badge: 'Rombak Full · Calm Light Modern',
    title: 'Layout Rombak Full — Tema Light Kalem (Inspector Kanan)',
    subtitle: 'Warna netral lembut (tanpa neon menyala), sidebar kiri ramping, search global di tengah, dan Inspector di kanan.',
    img: calmLightImg,
    highlights: [
      'Palet lembut mata kantor (#F6F7F9 + putih bersih + biru baja kalem), nol warna mencolok.',
      'Sidebar kiri ramping (Home, Run, Designer, Monitor, Assets, Trace) + Search Bar utama Ctrl+K di header.',
      'Daftar kartu lega di tengah dengan kontrol 1-klik langsung di tiap kartu; Layar 5250 & Property Inspector (Dasar/Lanjutan) di kanan.',
    ],
    pros: 'Cocok untuk layar kantor terang 8 jam kerja — bersih, lega, dan sangat mudah dipahami user baru.',
  },
  {
    id: 'full-dark',
    group: 'redesign',
    badge: 'Rombak Full · Soft Matte Dark',
    title: 'Layout Rombak Full — Tema Dark Matte (5250 Tinggi Penuh + Accordion)',
    subtitle: 'Dark mode matte yang tenang (bukan hitam pekat neon), edit kartu di tempat (Dasar/Lanjutan) agar layar 5250 penuh.',
    img: calmDarkImg,
    highlights: [
      'Kontras lembut (#131720 matte charcoal + aksen biru pudar) tanpa efek cahaya menyala.',
      'Kartu edit langsung terbuka rapi di tempat (Dasar / Lanjutan), sehingga layar 5250 + F1–F24 di kanan tetap tinggi penuh.',
      'Laci tipis di bawah layar untuk Live Log & Screen Trace yang bisa dibuka-tutup kapan saja.',
    ],
    pros: 'Layar 5250 maksimal untuk kerja subfile/picker intensif, sambil tetap dapat tombol 1-klik Play/Dup/ON-OFF/Delete.',
  },
  {
    id: 'search',
    group: 'supporting',
    badge: 'Pencarian Full Fitur · Ctrl+K',
    title: 'Universal Search Palette (6 Kategori + Sinonim Bahasa Kerja)',
    subtitle: 'Satu pencarian untuk menemukan fitur, modul .cfg, langkah aktif, pengaturan, aset, hingga riwayat Screen Trace.',
    img: searchImg,
    highlights: [
      'Ketik istilah sehari-hari (mis. "bukti skip") langsung memunculkan Auto-Mark, snap:, Custom Skip, hingga step terkait.',
      'Filter tab cepat: All, Features, Modules, Steps, Settings, Trace — navigasi penuh pakai keyboard.',
      'Terpasang langsung di header atas baik di tema Light maupun Dark.',
    ],
    pros: 'Tidak ada lagi fitur tersembunyi — user tidak perlu hafal posisi tombol atau sintaks DSL.',
  },
  {
    id: 'operator',
    group: 'supporting',
    badge: 'Mode Operator · Harian Tanpa Ribet',
    title: 'Operator Mode (Simple Run) — 1-Klik Pindah dari Builder',
    subtitle: 'Tampilan bersih khusus staf operasional untuk menjalankan job harian tanpa terdistraksi tombol teknis.',
    img: operatorImg,
    highlights: [
      'Alur 3 langkah: Pilih Modul Favorit → Pilih Excel → tombol besar Run Automation.',
      'Progress bar langsung + mini layar 5250 + 1-klik Open Result Folder & Copy Summary.',
      'Geser toggle Operator | Builder di pojok kanan atas kapan saja untuk masuk Designer penuh.',
    ],
    pros: 'Mengurangi salah klik pada staf operasional sambil menjaga seluruh fitur lengkap di Builder Mode.',
  },
];

type ViewFilter = 'redesign' | 'compare' | 'all' | 'search';

export function UiConceptsSection() {
  const [filter, setFilter] = useState<ViewFilter>('redesign');
  const [zoomed, setZoomed] = useState<ConceptItem | null>(null);

  useEffect(() => {
    if (!zoomed) return;
    const onKey = (ev: KeyboardEvent) => {
      if (ev.key === 'Escape') setZoomed(null);
      if (ev.key === 'ArrowRight') {
        const idx = CONCEPTS.findIndex((c) => c.id === zoomed.id);
        setZoomed(CONCEPTS[(idx + 1) % CONCEPTS.length]);
      }
      if (ev.key === 'ArrowLeft') {
        const idx = CONCEPTS.findIndex((c) => c.id === zoomed.id);
        setZoomed(CONCEPTS[(idx - 1 + CONCEPTS.length) % CONCEPTS.length]);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [zoomed]);

  const visibleItems =
    filter === 'redesign'
      ? CONCEPTS.filter((c) => c.group === 'redesign')
      : filter === 'compare'
        ? CONCEPTS.filter((c) => c.id === 'full-light' || c.id === 'full-dark')
        : filter === 'search'
          ? CONCEPTS.filter((c) => c.group === 'supporting')
          : CONCEPTS;

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-2xl">
            <div className="inline-flex items-center gap-1.5 rounded bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-700">
              <Sparkles className="h-3.5 w-3.5 text-blue-700" />
              <span>Revisi Desain v2 · Calm Modern &amp; Kartu 1-Klik (Kode v22.7 Masih Ditahan)</span>
            </div>
            <h1 className="mt-2 text-xl font-bold text-slate-900">
              Desain Rombak Full — Lega, Warna Kalem &amp; Tombol Kartu 1-Klik
            </h1>
            <p className="mt-1 text-sm text-slate-600">
              Seluruh aksi penting di kartu (<strong>Play, Duplicate, ON/OFF Disable, Delete</strong>) langsung terlihat rapi tanpa warna menyala. Klik gambar untuk zoom layar penuh (geser pakai <kbd className="rounded border border-slate-300 bg-slate-100 px-1 py-0.5 font-mono text-[11px]">←</kbd> <kbd className="rounded border border-slate-300 bg-slate-100 px-1 py-0.5 font-mono text-[11px]">→</kbd>).
            </p>
          </div>

          <div className="flex flex-wrap gap-1.5">
            <button
              type="button"
              onClick={() => setFilter('redesign')}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-semibold transition-colors ${
                filter === 'redesign'
                  ? 'bg-slate-900 text-white'
                  : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-100'
              }`}
            >
              <SlidersHorizontal className="h-3.5 w-3.5" />
              <span>Rombak Full Baru (3)</span>
            </button>
            <button
              type="button"
              onClick={() => setFilter('compare')}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-semibold transition-colors ${
                filter === 'compare'
                  ? 'bg-blue-700 text-white'
                  : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-100'
              }`}
            >
              <Columns2 className="h-3.5 w-3.5" />
              <span>Light vs Dark Matte</span>
            </button>
            <button
              type="button"
              onClick={() => setFilter('search')}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-semibold transition-colors ${
                filter === 'search'
                  ? 'bg-blue-700 text-white'
                  : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-100'
              }`}
            >
              <Search className="h-3.5 w-3.5" />
              <span>Search &amp; Operator (2)</span>
            </button>
            <button
              type="button"
              onClick={() => setFilter('all')}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-semibold transition-colors ${
                filter === 'all'
                  ? 'bg-blue-700 text-white'
                  : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-100'
              }`}
            >
              <LayoutGrid className="h-3.5 w-3.5" />
              <span>Semua (5)</span>
            </button>
          </div>
        </div>
      </div>

      {/* Cards Grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {visibleItems.map((item, idx) => (
          <article
            key={item.id}
            className={`flex flex-col overflow-hidden rounded-lg border border-slate-200 bg-white shadow-xs transition-shadow hover:shadow-md ${
              filter === 'redesign' && idx === 0 ? 'lg:col-span-2' : ''
            }`}
          >
            <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
              <div>
                <span className="inline-block rounded bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700">
                  {item.badge}
                </span>
                <h2 className="mt-1 text-base font-bold text-slate-900">{item.title}</h2>
              </div>
              <button
                type="button"
                onClick={() => setZoomed(item)}
                className="inline-flex shrink-0 items-center gap-1 rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
              >
                <Expand className="h-3.5 w-3.5" />
                <span>Perbesar</span>
              </button>
            </div>

            <button
              type="button"
              onClick={() => setZoomed(item)}
              className="group relative block w-full overflow-hidden bg-slate-900 text-left focus:outline-none"
              aria-label={`Perbesar gambar ${item.title}`}
            >
              <img
                src={item.img}
                alt={item.title}
                referrerPolicy="no-referrer"
                className={`w-full object-cover transition-transform duration-200 group-hover:scale-[1.01] ${
                  filter === 'redesign' && idx === 0 ? 'max-h-[480px] object-contain bg-slate-100' : 'aspect-video'
                }`}
              />
              <span className="pointer-events-none absolute right-3 bottom-3 rounded bg-slate-900/80 px-2.5 py-1 text-[11px] font-semibold text-white opacity-0 transition-opacity group-hover:opacity-100">
                Klik untuk zoom penuh
              </span>
            </button>

            <div className="flex flex-1 flex-col justify-between p-4">
              <div>
                <p className="text-xs leading-relaxed text-slate-600">{item.subtitle}</p>
                <ul className="mt-3 space-y-1.5 text-xs text-slate-700">
                  {item.highlights.map((h) => (
                    <li key={h} className="flex items-start gap-2">
                      <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-slate-500" />
                      <span>{h}</span>
                    </li>
                  ))}
                </ul>
              </div>
              <div className="mt-4 rounded-md border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-700">
                <strong className="font-semibold text-slate-900">Nilai Utama:</strong> {item.pros}
              </div>
            </div>
          </article>
        ))}
      </div>

      {/* Lightbox Zoom Modal */}
      {zoomed && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/85 p-4 backdrop-blur-xs"
          onClick={() => setZoomed(null)}
        >
          <div
            className="relative flex max-h-[94vh] w-full max-w-6xl flex-col overflow-hidden rounded-lg border border-slate-700 bg-slate-900 shadow-2xl"
            onClick={(ev) => ev.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-slate-800 px-4 py-3 text-white">
              <div>
                <span className="text-[11px] font-semibold uppercase tracking-wide text-slate-400">
                  {zoomed.badge}
                </span>
                <h3 className="text-sm font-bold">{zoomed.title}</h3>
              </div>
              <div className="flex items-center gap-2">
                {CONCEPTS.map((c, idx) => (
                  <button
                    key={c.id}
                    type="button"
                    onClick={() => setZoomed(c)}
                    className={`rounded px-2 py-1 text-xs font-semibold ${
                      c.id === zoomed.id
                        ? 'bg-slate-200 text-slate-900'
                        : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
                    }`}
                  >
                    #{idx + 1}
                  </button>
                ))}
                <button
                  type="button"
                  onClick={() => setZoomed(null)}
                  aria-label="Tutup pratinjau"
                  className="ml-2 rounded-md bg-slate-800 p-1.5 text-slate-300 hover:bg-slate-700 hover:text-white"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            </div>
            <div className="overflow-auto bg-black p-2">
              <img
                src={zoomed.img}
                alt={zoomed.title}
                referrerPolicy="no-referrer"
                className="mx-auto max-h-[76vh] w-auto rounded object-contain"
              />
            </div>
            <div className="border-t border-slate-800 bg-slate-900 px-4 py-2.5 text-xs text-slate-300">
              {zoomed.subtitle} — <span className="text-slate-100">{zoomed.pros}</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
