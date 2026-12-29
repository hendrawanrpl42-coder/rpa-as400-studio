export type FixCategory = 'Excel & Data' | 'OWA Mail' | 'Engine 5250 & DSL' | 'Studio & UI';
export type FixSeverity = 'Kritis' | 'Tinggi' | 'Menengah';

export interface ReleaseFileEntry {
  name: string;
  role: string;
  bytes: number;
  lines: number;
  sha256: string;
  href: string;
}

export interface BugFixEntry {
  id: string;
  title: string;
  category: FixCategory;
  severity: FixSeverity;
  files: string[];
  rootCause: string;
  resolution: string;
  testCoverage: string;
}

export interface ParsedTestCase {
  index: number;
  method: string;
  suite: string;
  status: 'PASS' | 'FAIL' | 'ERROR';
}

export interface ParsedTestSummary {
  total: number;
  passed: number;
  failed: number;
  durationSec: string;
  overallOk: boolean;
  cases: ParsedTestCase[];
}

export const RELEASE_META = {
  version: 'v22.31 Final',
  previousVersion: 'v22.30 Final',
  zipName: 'RPAHEND_v22.31_Final_Complete.zip',
  zipHref: '/downloads/RPAHEND_v22.31_Final_Complete.zip',
  zipBytes: 757896,
  zipSha256: '40e9067096e44b4f2ba57d02f9c94532220838b4f9f5001f5fa570098bc65920',
  totalFixes: 20,
  totalTests: 206,
  passedTests: 206,
  testDurationSec: '29.605',
  uiGateDivs: '709/709',
  uiGateUniqueIds: 626,
  uiGateNodeCheck: 'PASS',
  copyright: 'Copyright (c) Hendrawan CBS 2026. All Rights Reserved.',
} as const;

export const RELEASE_FILES: ReleaseFileEntry[] = [
  {
    name: 'rpa_studio.py',
    role: 'Web server lokal: Designer Temp SQLite Store (LRU 20 dataset), endpoint GET /api/integration/temp_datasets, eksekusi Live Test find_data & auto-ingest, Pre-Flight validation sumber Find Data, Direct Admin Force-Lock, Studio Settings Per-User-ID & PBKDF2 Admin Lock (identik SHA-256 dengan v22.29–v22.30)',
    bytes: 244006,
    lines: 5258,
    sha256: '269c6fa5b66b5056',
    href: '/downloads/v22_31/rpa_studio.py',
  },
  {
    name: 'rpa_engine_as400.py',
    role: 'Dual-Backend 5250 Engine: 1 Shared In-Memory TempDataStore per Run, auto-ingest 5 kartu integrasi, eksekutor _exec_find_data(), backup opsional save_temp_db=yes (.db) + wajib close() di finally:, cl_cmd:, Named SQL Groups, Excel Vertical Save & For Each (identik SHA-256 dengan v22.29–v22.30)',
    bytes: 328912,
    lines: 7181,
    sha256: '33d933bfeb7094e7',
    href: '/downloads/v22_31/rpa_engine_as400.py',
  },
  {
    name: 'rpa_table_core.py',
    role: 'DSL Parser/Serializer v22.31: registrasi 6 variabel bersih bawaan ([CL_CLEAN_OUT/JSON/ROW_COUNT] & [SQL_CLEAN_OUT/JSON/ROW_COUNT]), opsi data_view (raw/clean) pada find_data:, export_clean_pages pada cl_cmd: & sql_exec:, temp_name, save_temp_db, collect_config_temp_sources() & AST Variable Extractor',
    bytes: 189609,
    lines: 4341,
    sha256: '8c7975295e4a6122',
    href: '/downloads/v22_31/rpa_table_core.py',
  },
  {
    name: 'rpa_integrations.py',
    role: 'Engine Integrasi Zero-PowerShell v22.31: Spasi Fixed-Width 100% Verbatim di TempDataStore & Find Data (semua mode + SQL_1 uniform), Variabel Data Bersih Setara Excel ([CL_CLEAN_*] & [SQL_CLEAN_*]) + pembersih dot-leader tanpa titik dua (DSPFF) + mode data_view=clean, Excel-Only AS/400 Page-Break Cleaner, CL Command, SQL DB2, TCP/HTTP/MFT',
    bytes: 399356,
    lines: 9025,
    sha256: 'f6fb8217caf5b33e',
    href: '/downloads/v22_31/rpa_integrations.py',
  },
  {
    name: 'studio_ui.py',
    role: 'SPA Offline v22.31 (Zero Version in UI, 26 Aksi Inti Terpadu: tampilan grid Find Data & tabel variabel white-space: pre persis teks asli, opsi Data View Raw/Clean + 6 variabel bersih otomatis, perbaikan input angka 100% bebas hapus/edit termasuk digit pertama di Duration Picker & Visual Pick & Extract, Blocking Play Console Overlay & 0 <input type="number">)',
    bytes: 1120607,
    lines: 19439,
    sha256: '4f1c4b9647ebc4fe',
    href: '/downloads/v22_31/studio_ui.py',
  },
  {
    name: 'rpa_mail_owa.py',
    role: 'OWA Web Mail Automation via Microsoft Edge CDP (Profile Isolation, Upload & Send Verify — identik bit-exact dari v22.19–v22.30)',
    bytes: 66409,
    lines: 1676,
    sha256: 'a24e78269e1dce22',
    href: '/downloads/v22_31/rpa_mail_owa.py',
  },
  {
    name: 'test_rpa_v22_31_suite.py',
    role: 'Comprehensive Automated Unit Test Suite (Test01–Test73 · 206 skenario uji termasuk Test73 untuk Verbatim Fixed-Width Spacing pada DSPFF & SQL_1 di semua mode Find Data, 6 variabel data bersih setara Excel 1:1, mode data_view=clean, DSL round-trip, serta CSS pre-spacing & numeric input delete-all gate)',
    bytes: 614326,
    lines: 12042,
    sha256: 'f66b959ac41ff508',
    href: '/downloads/v22_31/test_rpa_v22_31_suite.py',
  },
  {
    name: 'HASIL_UNIT_TEST_v22_31.txt',
    role: 'Bukti eksekusi verbatim penuh 206/206 unit test PASS pada Python & Node.js runtime',
    bytes: 122655,
    lines: 1135,
    sha256: 'ba883f5e615c9c28',
    href: '/downloads/v22_31/HASIL_UNIT_TEST_v22_31.txt',
  },
  {
    name: 'README.md',
    role: 'Dokumentasi lengkap fitur & catatan rilis v22.31 Final (Find Data Verbatim Fixed-Width Spacing, Variabel Data Bersih Setara Excel, Free-Edit Numeric Inputs & Excel-Only Page-Break Cleaner)',
    bytes: 148890,
    lines: 1001,
    sha256: 'b1ac247992e9b831',
    href: '/downloads/v22_31/README.md',
  },
  {
    name: 'CARA_COMPILE_1EXE.txt',
    role: 'Panduan verifikasi 206 unit test, cara jalankan aman via Python Embedded (anti-EDR), build --onedir & 1-EXE offline',
    bytes: 6943,
    lines: 130,
    sha256: '938c18d9c96509db',
    href: '/downloads/v22_31/CARA_COMPILE_1EXE.txt',
  },
  {
    name: 'HANDOVER_PROGRESS_v22_31.md',
    role: 'Dokumen handover & ringkasan progres proyek v22.31 Final siap dilanjutkan ke versi berikutnya',
    bytes: 9202,
    lines: 55,
    sha256: '44b7051db9d4f4d0',
    href: '/downloads/v22_31/HANDOVER_PROGRESS_v22_31.md',
  },
];

export const BUG_FIXES: BugFixEntry[] = [
  {
    id: 'BUG-01',
    title: 'Baris kosong di tengah sheet Excel menghentikan pembacaan sisa data',
    category: 'Excel & Data',
    severity: 'Kritis',
    files: ['rpa_engine_as400.py', 'rpa_studio.py'],
    rootCause: 'Loop pemuatan baris memakai break pada baris kosong pertama di openpyxl, Excel COM, metadata preview, dan validator spec.',
    resolution: 'Mengubah break menjadi continue di DataStore.load() (openpyxl & COM), read_excel_metadata(), dan _validate_excel_field_specs().',
    testCoverage: 'Test43.test_v22_5_excel_blank_rows_formulas_com_types_and_double_flush',
  },
  {
    id: 'BUG-02',
    title: 'Sel berisi rumus Excel terbaca sebagai string "=..." mentah ke AS/400',
    category: 'Excel & Data',
    severity: 'Kritis',
    files: ['rpa_engine_as400.py'],
    rootCause: 'Workbook dibuka dengan data_only=False saja agar bisa disimpan kembali, sehingga openpyxl mengembalikan teks formula mentah.',
    resolution: 'Membuka pembacaan sekunder read_only=True, data_only=True untuk mengambil hasil kalkulasi rumus sambil mempertahankan workbook utama data_only=False.',
    testCoverage: 'Test43.test_v22_5_excel_blank_rows_formulas_com_types_and_double_flush',
  },
  {
    id: 'BUG-03',
    title: 'Excel COM mengubah tanggal menjadi serial number & memangkas leading zero rekening',
    category: 'Excel & Data',
    severity: 'Kritis',
    files: ['rpa_table_core.py'],
    rootCause: '_PS_EXCEL_READ_SCRIPT memakai $rng.Value2 (serial float) dan _PS_EXCEL_WRITE_SCRIPT tidak menyetel NumberFormat teks sebelum menulis string.',
    resolution: 'Mengganti $rng.Value2 -> $rng.Value (DateTime asli YYYY-MM-DD) dan menyetel $cObj.NumberFormat = "@" pada cell_writes & subfile_sheets.',
    testCoverage: 'Test43.test_v22_5_excel_blank_rows_formulas_com_types_and_double_flush',
  },
  {
    id: 'BUG-04',
    title: 'Double-flush (auto-flush email di [END] + flush akhir) menggandakan Subfile_Data',
    category: 'Excel & Data',
    severity: 'Kritis',
    files: ['rpa_engine_as400.py'],
    rootCause: 'DataStore.flush() tidak mengosongkan subfile_rows dan buffer tulis COM setelah selesai menyimpan ke disk.',
    resolution: 'Membersihkan subfile_rows, _com_new_headers, _com_cell_writes, _com_img_writes setelah flush sukses serta menyinkronkan src_path = out_path.',
    testCoverage: 'Test43.test_v22_5_excel_blank_rows_formulas_com_types_and_double_flush',
  },
  {
    id: 'BUG-05',
    title: 'Output-Only Excel (mode: none + output_path) gagal auto-flush sebelum email/ZIP',
    category: 'Excel & Data',
    severity: 'Tinggi',
    files: ['rpa_engine_as400.py'],
    rootCause: '_flush_store_if_referenced() hanya mengecek self.store.mode != "none", sehingga mode Output-Only dilewati saat melampirkan @EXCEL di [END].',
    resolution: 'Memperluas kondisi menjadi (self.store.mode != "none" or self.store._output_only) agar file Excel langsung ditulis sebelum email/ZIP.',
    testCoverage: 'Test43.test_v22_5_engine_5250_paths_pcomm_bracket_fill_at_subfile_automark_and_status',
  },
  {
    id: 'BUG-06',
    title: 'Live Data Preview gagal membuka Excel ber-Sensitivity Label / .xls / .xlsb',
    category: 'Excel & Data',
    severity: 'Menengah',
    files: ['rpa_table_core.py'],
    rootCause: 'read_excel_preview_rows() hanya memakai openpyxl tanpa jalur cadangan ke Microsoft Excel COM.',
    resolution: 'Menambahkan fallback otomatis ke excel_com_read_workbook() ketika openpyxl gagal membuka file terproteksi/legacy.',
    testCoverage: 'Test43.test_v22_5_excel_blank_rows_formulas_com_types_and_double_flush',
  },
  {
    id: 'BUG-07',
    title: 'Tabrakan profil Edge CDP saat nama profil berbagi prefix (edge_MAIL vs edge_MAIL_OPS)',
    category: 'OWA Mail',
    severity: 'Kritis',
    files: ['rpa_mail_owa.py'],
    rootCause: '_PS_INSPECT_EDGE_DIR menggunakan .Contains($needle) substring tanpa batas path sehingga profil pendek cocok dengan profil lebih panjang.',
    resolution: 'Mengganti pencocokan dengan regex batas path [regex]::Escape($needle) yang tepat pada argumen --user-data-dir.',
    testCoverage: 'Test43.test_v22_5_owa_mail_profile_boundary_and_timeout_failures',
  },
  {
    id: 'BUG-08',
    title: 'Timeout upload lampiran & verifikasi klik Send OWA tetap melaporkan sukses palsu',
    category: 'OWA Mail',
    severity: 'Kritis',
    files: ['rpa_mail_owa.py'],
    rootCause: '_attach_files_via_cdp() mengembalikan True saat deadline habis dan send_email_owa() tidak menandai gagal jika modal compose masih terbuka.',
    resolution: 'Mengembalikan False, "ATTACH_UPLOAD_TIMEOUT" dan False, "SEND_VERIFY_TIMEOUT_COMPOSE_STILL_OPEN" secara eksplisit.',
    testCoverage: 'Test43.test_v22_5_owa_mail_profile_boundary_and_timeout_failures',
  },
  {
    id: 'BUG-09',
    title: 'Path Windows & UNC (C:\\data\\new_file.txt) terpotong menjadi baris baru oleh \\n',
    category: 'Engine 5250 & DSL',
    severity: 'Tinggi',
    files: ['rpa_engine_as400.py'],
    rootCause: 'Regex (?<![A-Za-z]:)\\n hanya melindungi folder tepat setelah C:\\, bukan subfolder lebih dalam atau path UNC \\\\server\\share\\new.',
    resolution: 'Memproteksi token drive Windows & UNC penuh pada expand_text_newlines() dan PowerShell Send-ActiveText sambil tetap memproses \\n SQL/email.',
    testCoverage: 'Test43.test_v22_5_engine_5250_paths_pcomm_bracket_fill_at_subfile_automark_and_status',
  },
  {
    id: 'BUG-10',
    title: 'Karakter literal "[" dalam teks hilang/error saat dikirim via PCOMM SendKeys',
    category: 'Engine 5250 & DSL',
    severity: 'Tinggi',
    files: ['rpa_engine_as400.py'],
    rootCause: 'PCOMM SendKeys menafsirkan "[" sebagai awal kode mnemonic (mis. [enter]), sehingga teks seperti [URGENT] gagal diketik utuh.',
    resolution: 'Menambahkan Send-PcommLiteralSegment yang otomatis memakai $script:ps.SetText() + reposisi kursor ketika segmen mengandung "[".',
    testCoverage: 'Test43.test_v22_5_engine_5250_paths_pcomm_bracket_fill_at_subfile_automark_and_status',
  },
  {
    id: 'BUG-11',
    title: 'fill_at memicu Field Exit ke field sebelah ketika input tepat memenuhi panjang field',
    category: 'Engine 5250 & DSL',
    severity: 'Tinggi',
    files: ['rpa_engine_as400.py'],
    rootCause: 'Kondisi $cp.col -le ($sc + $flen) tetap True saat kursor sudah melompat keluar ke kolom $sc + $flen.',
    resolution: 'Mengubah batas menjadi strict less-than ($cp.col -lt ($sc + $flen)) agar [fldext] hanya dikirim saat kursor masih di dalam field.',
    testCoverage: 'Test43.test_v22_5_engine_5250_paths_pcomm_bracket_fill_at_subfile_automark_and_status',
  },
  {
    id: 'BUG-12',
    title: 'read_subfile error pada baris/kolom tunggal, loop 50x di layar statis, & abaikan out_file',
    category: 'Engine 5250 & DSL',
    severity: 'Tinggi',
    files: ['rpa_engine_as400.py'],
    rootCause: 'Split wajib karakter "-", tidak ada pemeriksaan perubahan layar setelah PAGEDOWN, dan parameter out_file belum ditulis ke disk.',
    resolution: 'Mendukung rows="8"/cols="ACC=5", menambah screen-change guard penuh agar berhenti bersih di layar statis, serta ekspor CSV ke out_file.',
    testCoverage: 'Test43.test_v22_5_engine_5250_paths_pcomm_bracket_fill_at_subfile_automark_and_status',
  },
  {
    id: 'BUG-13',
    title: '[SUMMARY_FILE] masih kosong di blok [END] & variabel SCROLL_KEY/DUMP_* tidak terdaftar',
    category: 'Engine 5250 & DSL',
    severity: 'Tinggi',
    files: ['rpa_engine_as400.py', 'rpa_table_core.py'],
    rootCause: 'File summary_*.txt baru ditulis di finally: setelah [END] selesai, dan SCROLL_KEY/DUMP_* belum ada di BUILTIN_VARS_SET.',
    resolution: 'Memanggil _refresh_summary_vars(write_file=True) sebelum [END] (reusing file path sama di finally:) & menambahkan 4 variabel ke BUILTIN_VARS_SET.',
    testCoverage: 'Test43.test_v22_5_engine_5250_paths_pcomm_bracket_fill_at_subfile_automark_and_status',
  },
  {
    id: 'BUG-14',
    title: 'Parser DSL memotong SQL "||", menggandakan backslash, mereset end="", & gagal eval \\n',
    category: 'Engine 5250 & DSL',
    severity: 'Tinggi',
    files: ['rpa_table_core.py'],
    rootCause: '_extract_trailing_pipe_opts memecah "||" & memakai _unquote(), end="" ter-reset ke "Bottom", compile_expr_tokens tidak escape \\n, dan @disabled ikut diekstrak.',
    resolution: 'Memecah "|" tunggal saja + _unesc_dsl_quoted(), melestarikan end="" round-trip, escape \\r/\\n/\\t di compile_expr_tokens(), & skip @disabled di extract_ast_variables().',
    testCoverage: 'Test43.test_v22_5_dsl_sql_concat_backslash_empty_end_multiline_expr_and_builtins',
  },
  {
    id: 'BUG-15',
    title: 'Auto-Mark ambil foto kosong saat slot/label tak ada; fill_row/fill_at abaikan spec; STATUS error tak terdeteksi',
    category: 'Engine 5250 & DSL',
    severity: 'Menengah',
    files: ['rpa_engine_as400.py'],
    rootCause: 'Multi-slot kosong tetap masuk _exec_auto_mark_fill, label tidak ditemukan tetap snap Before, spec= hanya dicek di fill:, dan HAS_ERROR hanya cek == "GAGAL".',
    resolution: 'Melewati snap kosong pada slot/label kosong, menambahkan validate_value_against_spec di fill_row/fill_at, & mendeteksi GAGAL/FAIL/ERROR/ERR* pada STATUS.',
    testCoverage: 'Test43.test_v22_5_engine_5250_paths_pcomm_bracket_fill_at_subfile_automark_and_status',
  },
  {
    id: 'BUG-16',
    title: 'import_module_package rawan crash entri direktori ZIP & path absolut/drive Windows',
    category: 'Studio & UI',
    severity: 'Kritis',
    files: ['rpa_studio.py'],
    rootCause: 'Loop ekstraksi ZIP memanggil open(dest, "wb") pada entri folder dan tidak memblokir drive Windows C:\\ atau memastikan tujuan di dalam BASE_DIR.',
    resolution: 'Melewati info.is_dir(), memblokir path absolut/drive/.., serta memverifikasi dest.startswith(base_abs + os.sep).',
    testCoverage: 'Test43.test_v22_5_studio_zip_security_preflight_scroll_sub_log_counts_and_parallel_guard',
  },
  {
    id: 'BUG-17',
    title: 'Pre-Flight tidak memeriksa keberadaan [SUB] target pada fill_row After Scroll',
    category: 'Studio & UI',
    severity: 'Menengah',
    files: ['rpa_studio.py'],
    rootCause: '_validate_steps_safety() hanya memvalidasi perintah call:, sehingga typo nama [SUB] di scroll_sub baru error saat runtime di tengah proses.',
    resolution: 'Menambahkan pengecekan target scroll_sub terhadap sub_names saat scroll != "off" dan after_scroll aktif.',
    testCoverage: 'Test43.test_v22_5_studio_zip_security_preflight_scroll_sub_log_counts_and_parallel_guard',
  },
  {
    id: 'BUG-18',
    title: 'Counter sukses UI membengkak 2x karena Before & After SNAP dan baris log identik terbuang',
    category: 'Studio & UI',
    severity: 'Tinggi',
    files: ['rpa_studio.py'],
    rootCause: 'JobInstance._ingest_log_line menambah success_count pada setiap "[SNAP] (" dan membuang baris yang sama dalam 40 baris terakhir tanpa membedakan stdout vs tail.',
    resolution: 'Memisahkan deduplikasi stdout vs tail serta menghitung success_count/fail_count per transisi [PROGRESS] baris (disinkronkan penuh saat SELESAI).',
    testCoverage: 'Test43.test_v22_5_studio_zip_security_preflight_scroll_sub_log_counts_and_parallel_guard',
  },
  {
    id: 'BUG-19',
    title: 'Multi-Job Paralel mengizinkan 2 job berebut sesi 5250 & file output Excel yang sama',
    category: 'Studio & UI',
    severity: 'Kritis',
    files: ['rpa_studio.py'],
    rootCause: 'POST /api/runner/start tidak memvalidasi tabrakan sesi konkret maupun file output_path antar-job sebelum meluncurkan paralel.',
    resolution: 'Menolak batch paralel dengan pesan jelas jika 2 job menargetkan sesi non-AUTO yang sama atau menulis ke output_path yang sama.',
    testCoverage: 'Test43.test_v22_5_studio_zip_security_preflight_scroll_sub_log_counts_and_parallel_guard',
  },
  {
    id: 'BUG-20',
    title: 'Subfile Mapper default "More...", Runner/Multi-Job menghapus output_sheet/output_path & skip Production Gate',
    category: 'Studio & UI',
    severity: 'Tinggi',
    files: ['studio_ui.py'],
    rootCause: 'openSubfileMapperModal mengisi "More..." di halaman 1, Runner menghapus output_sheet & row range CSV/TXT, Multi-Job menimpa output_path, dan Production Gate hanya mengecek job pertama.',
    resolution: 'Menetapkan default "Bottom", mempertahankan output_sheet/output_path & row range, serta mengecek Production Safety Gate untuk seluruh sesi unik batch.',
    testCoverage: 'Test43.test_v22_5_ui_subfile_mapper_runner_and_multijob_fixes',
  },
];

export function formatBytes(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes < 0) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  const kb = bytes / 1024;
  if (kb < 1024) return `${kb.toFixed(1)} KB`;
  return `${(kb / 1024).toFixed(2)} MB`;
}

export function filterBugFixes(
  fixes: BugFixEntry[],
  category: FixCategory | 'Semua',
  severity: FixSeverity | 'Semua',
  query: string
): BugFixEntry[] {
  const q = query.trim().toLowerCase();
  return fixes.filter((item) => {
    if (category !== 'Semua' && item.category !== category) return false;
    if (severity !== 'Semua' && item.severity !== severity) return false;
    if (!q) return true;
    const haystack = [
      item.id,
      item.title,
      item.category,
      item.severity,
      item.files.join(' '),
      item.rootCause,
      item.resolution,
      item.testCoverage,
    ]
      .join(' ')
      .toLowerCase();
    return haystack.includes(q);
  });
}

export function parseUnittestReport(rawText: string): ParsedTestSummary {
  const cases: ParsedTestCase[] = [];
  const lineRegex = /^(test_[A-Za-z0-9_]+)\s+\(__main__\.([^)]+)\)\s+\.\.\.\s*(.*)$/;
  const lines = rawText.split(/\r?\n/);

  let pending: { method: string; suite: string } | null = null;
  for (const rawLine of lines) {
    const line = rawLine.trim();
    const match = lineRegex.exec(line);
    if (match) {
      const method = match[1];
      const suitePath = match[2];
      const suite = suitePath.split('.')[0] || suitePath;
      const tail = match[3].trim();
      if (tail === 'ok' || tail.endsWith('ok')) {
        cases.push({ index: cases.length + 1, method, suite, status: 'PASS' });
        pending = null;
      } else if (tail === 'FAIL' || tail.endsWith('FAIL')) {
        cases.push({ index: cases.length + 1, method, suite, status: 'FAIL' });
        pending = null;
      } else if (tail === 'ERROR' || tail.endsWith('ERROR')) {
        cases.push({ index: cases.length + 1, method, suite, status: 'ERROR' });
        pending = null;
      } else {
        pending = { method, suite };
      }
      continue;
    }

    if (pending) {
      if (line === 'ok' || line.endsWith('ok')) {
        cases.push({ index: cases.length + 1, method: pending.method, suite: pending.suite, status: 'PASS' });
        pending = null;
      } else if (line === 'FAIL' || line.endsWith('FAIL')) {
        cases.push({ index: cases.length + 1, method: pending.method, suite: pending.suite, status: 'FAIL' });
        pending = null;
      } else if (line === 'ERROR' || line.endsWith('ERROR')) {
        cases.push({ index: cases.length + 1, method: pending.method, suite: pending.suite, status: 'ERROR' });
        pending = null;
      }
    }
  }

  const ranMatch = /Ran\s+(\d+)\s+tests?\s+in\s+([0-9.]+)s/.exec(rawText);
  const total = ranMatch ? Number.parseInt(ranMatch[1], 10) : cases.length;
  const durationSec = ranMatch ? ranMatch[2] : '0.000';
  const passed = cases.filter((c) => c.status === 'PASS').length;
  const failed = cases.filter((c) => c.status !== 'PASS').length;
  const overallOk = /\nOK\s*$/.test(rawText.trim()) || (total > 0 && failed === 0 && passed === total);

  return {
    total,
    passed: overallOk && passed === 0 ? total : passed,
    failed,
    durationSec,
    overallOk,
    cases,
  };
}
