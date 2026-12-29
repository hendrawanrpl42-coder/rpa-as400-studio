# Handover & Progres Pengembangan — RPA AS/400 Studio (v22.31 Final)

**Dokumen Ringkasan Proyek untuk Melanjutkan Pengembangan di Chat Baru**  
**Copyright (c) Hendrawan CBS 2026. All Rights Reserved.**

---

## 1. Profil & Aturan Wajib Proyek (WAJIB Dibaca di Awal Chat Baru)

| Aspek | Ketentuan Wajib |
|---|---|
| **Nama Aplikasi** | **RPA AS/400 Studio** |
| **Hak Cipta (WAJIB)** | `Copyright (c) Hendrawan CBS 2026. All Rights Reserved.` — WAJIB tetap ada di seluruh file kode, dokumentasi, dan footer UI. |
| **Versi Terakhir** | **`v22.31 Final`** (Teruji **206/206 Unit Test PASS** / 73 Test Classes). Setiap perubahan/rilis baru wajib naikkan nomor versi pada nama ZIP, `README.md`, `CARA_COMPILE_1EXE.txt`, suite unit test, dan laporan hasil uji. |
| **Aturan Versi di UI** | **DILARANG menampilkan nomor versi (`v22.x` / `v23.x`) di antarmuka aplikasi yang terlihat user** (`studio_ui.py` title, sidebar, header, footer, tooltip). Antarmuka harus bersih bergaya aplikasi *enterprise* perbankan. |
| **Aturan Verbatim Fixed-Width & Variabel Data Bersih (v22.31)** | (1) **`CL_1` & `[CL_OUT]` WAJIB selalu 100% raw verbatim** (spasi awal & spasi antar-kolom tidak pernah boleh dirapatkan). `TempDataStore` (`_lines.raw_text` & `_rows.raw_line`) WAJIB menyimpan baris fixed-width asli (bukan `"  ".join(...)`) dan UI grid `Matched Rows` (`.sql-grid-table tbody td`, `.sql-verbatim-td`), Auto-Populated Variables, dan Debug Vars WAJIB memakai `white-space: pre` / `pre-wrap`. (2) Data bersih setara Excel diekspos terpisah melalui **`[CL_CLEAN_OUT]`** (baris fixed-width identik tanpa kop/page-break), **`[CL_CLEAN_JSON]`**, **`[CL_CLEAN_ROW_COUNT]`**, serta **`[SQL_CLEAN_OUT]`**, **`[SQL_CLEAN_JSON]`**, **`[SQL_CLEAN_ROW_COUNT]`** + opsi `data_view=clean` pada kartu `Find Data`. (3) `_CL_KV_META_RE` mendukung metadata dot-leader IBM i dengan maupun tanpa titik dua (mis. `DSPFF`: `File . . . . .   SCPF`). |
| **Aturan Input Numerik String-Like (v22.29–v22.31)** | **DILARANG menggunakan `<input type="number">` atau `inp.type = "number"`** di `studio_ui.py`. Seluruh input angka memakai `<input type="text" inputmode="numeric|decimal" data-num-type="int|float">` dan **WAJIB mengizinkan hapus seluruh digit (termasuk angka pertama) bebas seperti input string biasa saat mengetik** (`wireDurationPickers` & `vp-pos-*` tidak boleh menimpa `el.value = "1"` di tengah `oninput`; normalisasi/clamp hanya pada `blur`). |
| **Aturan Excel-Only AS/400 Page-Break Cleaner (v22.30)** | Pembersihan pembatas halaman AS/400 pada file `.xlsx` (`export_clean_pages`, default `yes`, opt-out `export_clean_pages=no`) wajib konservatif (0 false positive pada tabel DB2 normal maupun teks `"Web Page 2"`) tanpa mengubah data mentah `[CL_OUT]` / `.txt` / `.csv` / `.json`. |
| **Aturan Temp SQLite Store & `Find Data` (v22.29–v22.31)** | **1 Shared In-Memory SQLite (`TempDataStore`) per Run** (replace-in-place di `[LOOP]` untuk O(1) RAM; wajib `close()` di `finally:`; opsional `save_temp_db: yes` -> `logs\temp_db\*.db`). **DILARANG menambahkan antarmuka SQL query/inquiry untuk SQLite**. Dropdown **`Data Source`** pada `Find Data` WAJIB ketat hanya menampilkan sumber nyata dari config & divalidasi Pre-Flight Gate. |
| **Aturan Blocking Play Overlay (v22.29)** | Seluruh aksi Play di Designer (`runIntegrationTestStep`, `runSqlGroupTest`, `runStepsInDesigner`, `playStepInDesigner`) WAJIB mengunci UI dengan **`#play-busy-overlay`** (non-dismissible, timer live, console live bergaya Debug, tombol Stop/Cancel via `AbortController`/`stopRunner`). |
| **Aturan Export `Text (.txt)` Integrasi (v22.28)** | `cl_cmd:` format `Text (.txt)` WAJIB menulis output spool verbatim `primary_out`; `sql_exec:` format `Text (.txt)` saat delimiter kosong memakai `_format_fixed_width_text_dump`; kotak `Delimiter` di UI disembunyikan saat `Format = txt/json`. |
| **Aturan AS/400 CL Command (v22.25–v22.31)** | Kotak perintah **WAJIB polos tanpa preset**, **WAJIB pop-up konfirmasi saat Play / Test & Pick**, **0 warning saat Run**, dilarang query `OUTPUT_QUEUE_ENTRIES*`, wajib pakai `QSYS2.SPOOLED_FILE_INFO(USER_NAME => '*CURRENT', ...)` + diff 3-tuple `(name, num, qualified_job)`. |
| **Aturan Istilah & Keamanan SQL/CL (KRITIS)** | **DILARANG kata "Transaction"/"transaksi"** di UI SQL (pakai `Query`, `Execute`, `Group Control`). **DILARANG memanggil PowerShell / `cmd.exe` / `wscript` / `SysWOW64` / binary blob Base64 / `OpenProcess` di `rpa_integrations.py`**. Seluruh query SQLite & `QCMDEXC` wajib parameterized `?`. |
| **Target Lingkungan & Dependensi** | Laptop kantor **Windows 100% offline & terkunci AppLocker/EDR**, Python Embedded 3.14.10 (`python.exe rpa_studio.py`), PyInstaller `--onedir`, atau 1-EXE. Dependensi wajib HANYA **`Pillow` + `openpyxl` + Python Standard Library**. |
| **Backlog Tersimpan** | Ide **Web Picker (Edge CDP Background)** disimpan untuk rilis mendatang (sengaja belum diimplementasikan di `v22.31`). |

---

## 2. Arsitektur & Daftar 11 File Rilis (`RPAHEND_v22.31_Final_Complete.zip`)

| # | Nama File | Peran & Tanggung Jawab |
|---|---|---|
| 1 | `rpa_studio.py` | Web server lokal (`StudioHandler`), `_DESIGNER_TEMP_STORE` (LRU 20 dataset), endpoint `GET /api/integration/temp_datasets`, dukungan `find_data` & auto-ingest di `POST /api/integration/test_step`, Pre-Flight validation, Admin Force-Lock, Studio Settings, Connection Profiles API, Screen Picker & Control Terminal 5250, launcher dual-mode (`--engine`). *(100% identik SHA-256 dengan v22.29–v22.30)* |
| 2 | `rpa_engine_as400.py` | Engine eksekusi utama RPA (`[SETUP]`, `[LOOP]`, `[END]`, `[ON_ERROR]`, `[SUB]`), 1 Shared `TempDataStore` per Run + deterministic `assign_step_temp_names()`, auto-ingest hasil 5 kartu integrasi, `_exec_find_data()`, backup opsional `save_temp_db=yes`, Dual-Backend PCOMM + IBM ACS, Named SQL Groups, Excel Vertical Save, `_exec_for_each`, Debug Multi-Breakpoint, Audit Pack `.zip`. *(100% identik SHA-256 dengan v22.29–v22.30)* |
| 3 | `rpa_table_core.py` | Parser & serializer DSL `.txt` (**v22.31:** registrasi built-in vars `CL_CLEAN_OUT/JSON/ROW_COUNT` & `SQL_CLEAN_OUT/JSON/ROW_COUNT` + opsi `data_view` pada `find_data:`; v22.30 `export_clean_pages`; v22.29 `find_data:`, `save_temp_db`, `temp_name`, `collect_config_temp_sources()`), `scan_screen_form_fields()`, `find_flex_matches_in_line()`, Lookup Table CSV/Excel, dan Excel COM fallback. |
| 4 | `rpa_integrations.py` | Engine integrasi penuh (bebas PowerShell): **v22.31 Verbatim Fixed-Width `TempDataStore`** (`row_raw_lines`, `row_line_nos`, `source_line_no`, `is_clean` tanpa `"  ".join`), **Variabel Data Bersih Setara Excel** (`CL_CLEAN_OUT/JSON/ROW_COUNT`, `SQL_CLEAN_OUT/JSON/ROW_COUNT`, `clean_as400_spool_text_lines()`, dukungan dot-leader tanpa `:` untuk `DSPFF`, `find_in_dataset(..., data_view="clean")`), v22.30 Excel-Only Page-Break Cleaner, v22.28 Exact Screen Dump TXT Export, AS/400 CL Command Engine, SQL DB2, TCP, HTTP, MFT/SFTP, dan Extract Engine. |
| 5 | `studio_ui.py` | Seluruh HTML/CSS/JS SPA offline (Dark & Light Mode) untuk Tab 1 Run, Tab 2 Visual Designer (**26 Aksi Inti Terpadu**, **v22.31:** `.sql-grid-table tbody td` `white-space: pre` + `.sql-verbatim-td`, `white-space: pre-wrap` pada Auto-Vars & Debug Vars, chip & autocomplete `[CL_CLEAN_*]` / `[SQL_CLEAN_*]`, opsi `Data View: Raw / Clean` di `Find Data`, serta perbaikan total input angka string-like pada `wireDurationPickers` & `vp-pos-*` Visual Pick Ruler), Tab 3 Monitor, Tab 4 Assets, dan Tab 5 Studio Settings. |
| 6 | `rpa_mail_owa.py` | Pengirim email otomatis melalui Outlook Web (OWA) berbasis Microsoft Edge session tersimpan. *(100% identik SHA-256 dengan v22.19–v22.30)* |
| 7 | `test_rpa_v22_31_suite.py` | Comprehensive Unit Test Suite (**73 Test Classes, 206 unit test** mencakup seluruh regresi v18–v22.30 + **`Test73`** untuk `DSPFF` verbatim fixed-width spacing di `TempDataStore`/`Find Data` raw & `col_eq`, uniform fixed-width `SQL_1`, variabel bersih `[CL_CLEAN_*]` / `[SQL_CLEAN_*]` & `data_view=clean`, DSL roundtrip, serta CSS `white-space: pre` & string-like numeric editing gate). |
| 8 | `HASIL_UNIT_TEST_v22_31.txt` | Laporan hasil eksekusi verbatim seluruh **206/206 PASS**. |
| 9 | `README.md` | Dokumentasi lengkap fitur & riwayat pembaruan hingga **v22.31 Final**. |
| 10 | `CARA_COMPILE_1EXE.txt` | Panduan verifikasi unit test, cara jalankan aman via Python Embedded, build `--onedir`, maupun 1-EXE di laptop offline kantor. |
| 11 | `HANDOVER_PROGRESS_v22_31.md` | Dokumen handover & progres ini (siap disalin ke chat baru). |

---

## 3. Quality Gates & Verifikasi Terakhir (v22.31 Final)

- **Unit Test Suite (`test_rpa_v22_31_suite.py`):** **206 / 206 PASS** (`OK`, 0 fail, 0 error dalam `29.605s`).
- **Modul Stabil Tak Berubah (SHA-256 Verified):** `rpa_studio.py`, `rpa_engine_as400.py`, dan `rpa_mail_owa.py` **100% identik** dengan `v22.29`–`v22.30`.
- **UI Static & Syntax Gate (`studio_ui.py`):**
  - Disallowed `<input type="number">` / `.type = "number"` = `0 / 0`
  - Node.js `node --check` = `exit 0`
  - English `<option>` gate (`Test12`) = `PASS`
  - Mandatory Copyright (`Copyright (c) Hendrawan CBS 2026. All Rights Reserved.`) = `VERIFIED`
