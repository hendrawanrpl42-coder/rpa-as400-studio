# Handover & Progres Pengembangan — RPA AS/400 Studio (v22.18 Final)

**Dokumen Ringkasan Proyek untuk Melanjutkan Pengembangan di Chat Baru**  
**Copyright (c) Hendrawan CBS 2026. All Rights Reserved.**

---

## 1. Profil & Aturan Wajib Proyek (WAJIB Dibaca di Awal Chat Baru)

| Aspek | Ketentuan Wajib |
|---|---|
| **Nama Aplikasi** | **RPA AS/400 Studio** |
| **Hak Cipta (WAJIB)** | `Copyright (c) Hendrawan CBS 2026. All Rights Reserved.` — WAJIB tetap ada di seluruh file kode, dokumentasi, dan footer UI. |
| **Versi Terakhir** | **`v22.18 Final`** (Teruji **151/151 Unit Test PASS** / 60 Test Classes). Setiap perubahan/rilis baru wajib naikkan nomor versi pada nama ZIP, `README.md`, `CARA_COMPILE_1EXE.txt`, suite unit test, dan laporan hasil uji. |
| **Aturan Versi di UI** | **DILARANG menampilkan nomor versi (`v22.x` / `v23.x`) di antarmuka aplikasi yang terlihat user** (`studio_ui.py` title, sidebar, header, footer, tooltip). Antarmuka harus bersih bergaya aplikasi *enterprise* perbankan. |
| **Target Lingkungan** | Laptop kantor **Windows 100% offline & terkunci AppLocker**, dijalankan dengan **Python Embedded 3.14.10** atau **PyInstaller 1-EXE (`RPA_AS400_Studio.exe`)**. |
| **Dependensi Runtime** | **HANYA `Pillow` + `openpyxl` + Python Standard Library**. Dilarang menambah dependensi pihak ketiga (`pyodbc`, npm, CDN eksternal) di dalam RPA Studio. |
| **Keamanan AppLocker** | Dilarang membuat file sementara `.ps1` atau `.bat` di disk. PowerShell P/Invoke & ODBC DB2 SQL worker berjalan *in-memory* (`_RPA_PS_GZ_0..N` + bootstrap `-EncodedCommand`); SFTP berjalan via `sftp.exe` OpenSSH bawaan Windows dengan `SSH_ASKPASS` *in-process*. |
| **Dual-Backend 5250** | Auto-Detect otomatis antara **IBM Personal Communications (PCOMM / PC5250 COM)** dan **IBM i Access Client Solutions (IBM ACS / EHLLAPI Bridge)**. |
| **Eksekusi Non-5250** | Workflow yang tidak memakai aksi layar 5250 (hanya `SQL (DB2)`, `TCP Send`, `HTTP Request`, `MFT / SFTP`, `For Each`, logic/file/email) **TIDAK WAJIB** membuka emulator PCOMM / IBM ACS. |
| **Bahasa Komunikasi** | Bahasa Indonesia, ringkas, praktis gaya operasional perbankan / AS400. |

---

## 2. Arsitektur & Daftar 11 File Rilis (`RPAHEND_v22.18_Final_Complete.zip`)

| # | Nama File | Peran & Tanggung Jawab |
|---|---|---|
| 1 | `rpa_studio.py` | Web server lokal (`StudioHandler`), manajemen config `configs\`, Live Test API (`/api/integration/test_step` termasuk `sql_exec` dengan `dry_run`, Data Grid rows/columns, `sqlstate`/`sqlcode`), Connection Profiles API (termasuk `DB2 / SQL` + DPAPI vault), Screen Picker & Control Terminal worker 5250, Preflight Validator (termasuk peringatan Modify berbahaya), dan launcher dual-mode (`--engine` untuk 1-EXE). |
| 2 | `rpa_engine_as400.py` | Engine eksekusi utama RPA (`[SETUP]`, `[LOOP]`, `[END]`, `[ON_ERROR]`, `[SUB]`), Dual-Backend PCOMM + IBM ACS, **`_exec_sql_exec` + `SqlSessionManager` persisten lintas kartu & Anti-Lock Auto-Rollback di `finally:`**, Excel Vertical Save + Auto-Shift `Insert Row`, `_exec_for_each` (Text Lines & Nested JSON), pencatatan file MFT & SQL export ke `artifacts`, Debug Multi-Breakpoint, Audit Pack `.zip`, dan mode mandiri non-5250. |
| 3 | `rpa_table_core.py` | Parser & serializer DSL `.txt` (termasuk `sql_exec:` multi-baris `{NL}`, `mft_sftp:` dengan `ready_pattern`, `for_each:`, vertical `save:`/`save_img:`/`snap:`, `tcp_send:`, `http_req:`, `fill_row:`, `if`/`while`/`do_while`), fungsi ekspresi `sql_cell([SQL_JSON], row, "COL")`, built-in vars `SQL_*` / `SQL_COL_*` / `SQL_R<N>_*`, AST variable extractor lengkap, Lookup Table CSV/Excel, dan Excel COM fallback. |
| 4 | `rpa_integrations.py` | Engine integrasi penuh: **SQL DB2 Engine (`PS_ODBC_SQL_WORKER` in-memory .NET ODBC untuk IBM i / AS400 DB2 + `SqliteSqlSession` + `SqlSessionManager` + `execute_sql_step` + 4-Format Exporter `xlsx`/`csv`/`txt`/`json` + `sql_cell:` extract rule + Read-Only/Danger guards)**, **TCP Send**, **HTTP Request**, **MFT / SFTP IFS** (`OpenSshSftpTransport` + `FtpsTransport`), **Connection Profiles**, dan **Extract Engine**. |
| 5 | `studio_ui.py` | Seluruh HTML/CSS/JS SPA offline (Dark & Light Mode) untuk Tab 1 Run, Tab 2 Visual Designer (**24 Aksi Inti dalam 5 Kelompok** termasuk **`SQL (DB2)`** dengan line-numbered SQL editor, Snippets, Format, Expand modal, dynamic hidden-by-default Export toggle, **Interactive Clickable SQL Data Grid**, dan **Mandatory Modify Dry-Run Confirmation Dialog**, plus Connection Profile `DB2 / SQL`, kartu MFT dinamis, Universal Auto-Detect Variable Autocomplete `[` / `Ctrl+Space`, `For Each`, Excel Vertical Save, Screen Picker, Record Mode, Debug Workbench, 2D Ruler), Tab 3 Monitor, dan Tab 4 Assets. |
| 6 | `rpa_mail_owa.py` | Pengirim email otomatis melalui Outlook Web (OWA) berbasis Microsoft Edge session tersimpan (tanpa SMTP password). |
| 7 | `test_rpa_v22_18_suite.py` | Comprehensive Unit Test Suite (**60 Test Classes, 151 unit test** mencakup seluruh regresi v18–v22.17 + `Test60` untuk SQL DB2 Query/Modify/5-Card & 100-Row Commit-Rollback/Anti-Lock/Dry-Run/4-Format Export/ODBC/UI Quality Gates + runtime JS via Node.js). |
| 8 | `HASIL_UNIT_TEST_v22_18.txt` | Laporan hasil eksekusi verbatim seluruh **151/151 PASS**. |
| 9 | `README.md` | Dokumentasi lengkap fitur & riwayat pembaruan hingga **v22.18 Final**. |
| 10 | `CARA_COMPILE_1EXE.txt` | Panduan langkah demi langkah verifikasi unit test dan build PyInstaller 1-EXE (`RPA_AS400_Studio.exe`) di laptop offline kantor. |
| 11 | `HANDOVER_PROGRESS_v22_18.md` | Dokumen handover & progres ini (siap disalin ke chat baru). |

---

## 3. Ringkasan Pembaruan Terkini (v22.18 Final)

1. **1 Kartu Terpadu `SQL (DB2)` (`sql_exec:`) — 100% General:**
   - User bebas menulis script SQL dan menentukan sendiri apakah setiap kartu berjalan *Auto-Commit* atau digabung dalam transaksi manual (`Transaction: Begin` → beberapa kartu `Query`/`Modify` → `IF [SQL_OK]` → `Commit` / `Rollback`).
   - Mendukung 4 cara baca & ekspor data: (a) Auto-Var Baris 1 `[SQL_COL_*]`, (b) `For Each` loop atas `[SQL_JSON]`, (c) Akses per sel `[SQL_R<1..20>_*]` / `sql_cell([SQL_JSON], N, "COL")` / Extract Rule `sql_cell:N,COL` (`*` vertikal), (d) Export langsung 4 format (`xlsx` leading-zero safe, `csv`, `txt`, `json`) via checkbox dinamis tersembunyi by default.
2. **Keamanan Eksekusi & Transaksi Lintas Kartu:**
   - Mode `Query` menerapkan *Read-Only guard*; mode `Modify` menampilkan dialog konfirmasi wajib saat Live Test (`Test Dry-Run (Rollback)` vs `Execute & Commit`) dengan peringatan merah untuk `UPDATE`/`DELETE` tanpa `WHERE` atau `DROP`/`TRUNCATE`.
   - `SqlSessionManager` menjaga 1 sesi persisten untuk 5 kartu maupun 100+ iterasi loop, dan `RPAEngine.run()` otomatis menjalankan **Anti-Lock Rollback** di blok `finally:` jika workflow terhenti sebelum `Commit`.
3. **Interactive SQL Data Grid di Live Test (`studio_ui.py`):**
   - Tabel hasil query dapat difilter dan diklik per kolom maupun per sel untuk langsung menyalin variabel atau menambahkan Extract Rule ke kartu SQL tanpa mengetik manual.

---

## 4. Quality Gates & Verifikasi Terakhir (v22.18 Final)

- **Unit Test Suite (`test_rpa_v22_18_suite.py`):** **151 / 151 PASS** (`Ran 151 tests in 23.931s`, `OK`, 0 fail, 0 error).
- **UI Static & Syntax Gate (`studio_ui.py`):**
  - Balanced `<div>` = `553 / 553`
  - Unique DOM IDs = `518` (0 duplicate)
  - Node.js `node --check` = `exit 0`
  - English `<option>` gate (`Test12`) = `PASS`
  - Visible version numbers in UI = `0`
  - Mandatory Copyright (`Copyright (c) Hendrawan CBS 2026. All Rights Reserved.`) = `VERIFIED`
