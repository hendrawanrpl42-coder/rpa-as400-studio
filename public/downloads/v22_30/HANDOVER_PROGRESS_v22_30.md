# Handover & Progres Pengembangan — RPA AS/400 Studio (v22.30 Final)

**Dokumen Ringkasan Proyek untuk Melanjutkan Pengembangan di Chat Baru**  
**Copyright (c) Hendrawan CBS 2026. All Rights Reserved.**

---

## 1. Profil & Aturan Wajib Proyek (WAJIB Dibaca di Awal Chat Baru)

| Aspek | Ketentuan Wajib |
|---|---|
| **Nama Aplikasi** | **RPA AS/400 Studio** |
| **Hak Cipta (WAJIB)** | `Copyright (c) Hendrawan CBS 2026. All Rights Reserved.` — WAJIB tetap ada di seluruh file kode, dokumentasi, dan footer UI. |
| **Versi Terakhir** | **`v22.30 Final`** (Teruji **201/201 Unit Test PASS** / 72 Test Classes). Setiap perubahan/rilis baru wajib naikkan nomor versi pada nama ZIP, `README.md`, `CARA_COMPILE_1EXE.txt`, suite unit test, dan laporan hasil uji. |
| **Aturan Versi di UI** | **DILARANG menampilkan nomor versi (`v22.x` / `v23.x`) di antarmuka aplikasi yang terlihat user** (`studio_ui.py` title, sidebar, header, footer, tooltip). Antarmuka harus bersih bergaya aplikasi *enterprise* perbankan. |
| **Aturan Excel-Only AS/400 Page-Break Cleaner (v22.30)** | Pembersihan pembatas halaman AS/400 (`parse_ibmi_cl_output_table(..., clean_page_breaks=True)` + `clean_as400_excel_rows()`) **WAJIB HANYA berjalan saat ekspor ke Excel (`.xlsx`)** dan saat `export_clean_pages` aktif (default `yes` untuk `.xlsx`, bisa dimatikan lewat checkbox `Clean AS/400 Page Breaks (Excel only)` → DSL `export_clean_pages=no`). **DILARANG mengubah data mentah `[CL_OUT]`, ekspor `.txt`, `.csv`, `.json`, `[CL_JSON]`, maupun `Find Data`**. Wajib konservatif (0 false positive pada tabel DB2 normal maupun baris data yang teksnya memuat `"Web Page 2"`). |
| **Aturan Temp SQLite Store & `Find Data` (v22.29)** | **1 Shared In-Memory SQLite (`TempDataStore`) per Run** (bukan 1 DB per kartu; replace-in-place di `[LOOP]` untuk O(1) RAM; wajib `close()` di `finally:`; opsional `save_temp_db: yes` melakukan atomic `backup_to_file()` ke `logs\temp_db\*.db`). **DILARANG menambahkan antarmuka SQL query/inquiry untuk SQLite** (SQLite murni penampung output internal). Dropdown **`Data Source`** pada kartu `Find Data` (`find_data:`) WAJIB ketat hanya menampilkan sumber nyata yang ada di config (auto-sequenced `CL_1`, `SQL_1`, `MFT_1`, `HTTP_1`, `TCP_1` + live custom `Temp Name`) dan divalidasi Pre-Flight Gate. |
| **Aturan Blocking Play Overlay & Zero-Spinner Numeric Inputs (v22.29)** | Seluruh aksi Play di Designer (`runIntegrationTestStep`, `runSqlGroupTest`, `runStepsInDesigner`, `playStepInDesigner`) WAJIB mengunci UI dengan **`#play-busy-overlay`** (non-dismissible, timer live, console live bergaya Debug, tombol Stop/Cancel via `AbortController`/`stopRunner`). **DILARANG menggunakan `<input type="number">` atau `inp.type = "number"`** di `studio_ui.py` — gunakan `<input type="text" inputmode="numeric|decimal" data-num-type="int|float" data-num-min="..." data-num-max="...">` yang divalidasi global oleh `initNumericTextValidation()`. |
| **Aturan Export `Text (.txt)` Integrasi (v22.28)** | Berlaku untuk **semua kartu integrasi yang memiliki Export (`cl_cmd:` dan `sql_exec:`)**: (1) `cl_cmd:` format `Text (.txt)` WAJIB menulis output layar/spool AS/400 persis verbatim (`primary_out`, menjaga spasi awal baris-1 via `strip("\r\n")`, nol `|`, nol `,`, identik dengan `dump:`); (2) `sql_exec:` format `Text (.txt)` saat `export_delim` kosong (default) WAJIB menghasilkan dump fixed-width sejajar spasi (`_format_fixed_width_text_dump`, tanpa `|` / `,`); (3) Di UI (`studio_ui.py`), kotak `Delimiter` WAJIB disembunyikan saat `Format = Text (.txt)` atau `JSON (.json)` (hanya tampil untuk `CSV (.csv)`). |
| **Aturan AS/400 CL Command (v22.25–v22.30)** | Kartu **`AS/400 CL Command`** (`cl_cmd:`) memakai profil koneksi SQL/DB2 yang sama (`4. Assets → Connections`), kotak perintah **WAJIB polos tanpa tombol cepat / tanpa preset**, **WAJIB pop-up konfirmasi saat Play / Test & Pick**, dan **0 warning saat Run**. **DILARANG keras menanyakan `QSYS2.OUTPUT_QUEUE_ENTRIES_BASIC` / `OUTPUT_QUEUE_ENTRIES`**. WAJIB memakai `QSYS2.SPOOLED_FILE_INFO(USER_NAME => '*CURRENT', STARTING_TIMESTAMP => CURRENT_TIMESTAMP - 10 MINUTES)` + diff 3-tuple `(name, num, qualified_job)` agar menangkap penuh spool `QPRTJOB` dari `QZDASOINIT`. Kamus offline mencakup 10 perintah interaktif `WRK*`. |
| **Aturan Admin Force-Lock & Studio Settings (v22.24–v22.25)** | Tombol **`Lock Session Now`** / ikon gembok kiri bawah mengunci sesi Admin seketika (`_ADMIN_FORCE_LOCKED_USERS`) meski Windows User ID ada di `admin_users` (memerlukan Sandi Admin PBKDF2-HMAC-SHA256). |
| **Aturan Istilah & UI SQL (KRITIS)** | **DILARANG menggunakan kata "Transaction" / "transaksi"** di antarmuka SQL — gunakan **`Query (SELECT)`**, **`Execute (INSERT / UPDATE / DELETE)`**, dan **`Group Control (Begin / Commit / Rollback)`**. **DILARANG menaruh setup login / Direct Login di dalam kartu SQL** — tombol **`+ Setup SQL Login`** hanya berada di **`4. Assets → Connections`**. |
| **Aturan Keamanan SQL & CL (KRITIS)** | **DILARANG keras memanggil PowerShell / `cmd.exe` / `wscript` / `SysWOW64` / binary blob Base64 / crawling direktori sistem / `OpenProcess` di modul integrasi (`rpa_integrations.py`)**. Seluruh query SQLite `TempDataStore` & `QCMDEXC` WAJIB menggunakan parameter binding `?`. |
| **Target Lingkungan & Dependensi** | Laptop kantor **Windows 100% offline & terkunci AppLocker/EDR**, Python Embedded 3.14.10 (`python.exe rpa_studio.py`), PyInstaller `--onedir`, atau 1-EXE. Dependensi wajib HANYA **`Pillow` + `openpyxl` + Python Standard Library** (`sqlite3` built-in; `pyodbc` 100% opsional). |
| **Backlog Tersimpan** | Ide **Web Picker (Edge CDP Background)** disimpan untuk rilis mendatang (sengaja belum diimplementasikan di `v22.30`). |

---

## 2. Arsitektur & Daftar 11 File Rilis (`RPAHEND_v22.30_Final_Complete.zip`)

| # | Nama File | Peran & Tanggung Jawab |
|---|---|---|
| 1 | `rpa_studio.py` | Web server lokal (`StudioHandler`), `_DESIGNER_TEMP_STORE` (LRU 20 dataset), endpoint `GET /api/integration/temp_datasets`, dukungan `find_data` & auto-ingest di `POST /api/integration/test_step`, Pre-Flight validation sumber `find_data` & `col_name`, Direct Admin Force-Lock, Studio Settings + PBKDF2 Admin Lock, Connection Profiles API, Screen Picker & Control Terminal 5250, dan launcher dual-mode (`--engine`). *(100% identik SHA-256 dengan v22.29)* |
| 2 | `rpa_engine_as400.py` | Engine eksekusi utama RPA (`[SETUP]`, `[LOOP]`, `[END]`, `[ON_ERROR]`, `[SUB]`), 1 Shared `TempDataStore` per Run + deterministic `assign_step_temp_names()`, auto-ingest hasil 5 kartu integrasi, eksekutor `_exec_find_data()`, backup opsional `save_temp_db=yes` (`[TEMP_DB_FILE]`) + wajib `temp_store.close()` di `finally:`, Dual-Backend PCOMM + IBM ACS, Named SQL Groups, Excel Vertical Save, `_exec_for_each`, Debug Multi-Breakpoint, Audit Pack `.zip`. *(100% identik SHA-256 dengan v22.29)* |
| 3 | `rpa_table_core.py` | Parser & serializer DSL `.txt` (**v22.30:** opsi `export_clean_pages` pada `cl_cmd:` & `sql_exec:`, default `yes`, hanya diserialisasi bila `export_clean_pages=no`; **v22.29:** `find_data:`, `save_temp_db`, `temp_name`, `collect_config_temp_sources()`), `scan_screen_form_fields()`, `find_flex_matches_in_line()`, Lookup Table CSV/Excel, dan Excel COM fallback. |
| 4 | `rpa_integrations.py` | Engine integrasi penuh (bebas PowerShell): **v22.30 Excel-Only AS/400 Page-Break Cleaner** (`_normalize_as400_header_sig`, `clean_as400_excel_rows`, `parse_ibmi_cl_output_table(..., clean_page_breaks=True)`, `export_sql_result(..., clean_pages=...)` khusus `.xlsx` saja dengan `export_cleaned_rows` trace & stats), v22.29 `TempDataStore` & `execute_find_data_step()`, v22.28 Exact Screen Dump TXT Export, AS/400 CL Command Engine (`QPRTJOB` + 10 kamus `WRK*`), SQL DB2 (`pyodbc` / Native `odbc32.dll` / JT400), TCP, HTTP, MFT/SFTP, dan Extract Engine. |
| 5 | `studio_ui.py` | Seluruh HTML/CSS/JS SPA offline (Dark & Light Mode) untuk Tab 1 Run, Tab 2 Visual Designer (**26 Aksi Inti Terpadu**, **v22.30:** checkbox **`Clean AS/400 Page Breaks (Excel only)`** pada panel Export Excel `cl_cmd` & `sql_exec` + badge **`Excel Cleaned (-N page breaks)`** di modal Test Response; v22.29 `Find Data`, `#play-busy-overlay`, 0 `<input type="number">`), Tab 3 Monitor, Tab 4 Assets, dan Tab 5 Studio Settings. |
| 6 | `rpa_mail_owa.py` | Pengirim email otomatis melalui Outlook Web (OWA) berbasis Microsoft Edge session tersimpan. *(100% identik SHA-256 dengan v22.19–v22.29)* |
| 7 | `test_rpa_v22_30_suite.py` | Comprehensive Unit Test Suite (**72 Test Classes, 201 unit test** mencakup seluruh regresi v18–v22.29 + **`Test72`** untuk pembersih pembatas halaman AS/400 khusus Excel: kasus screenshot `DSPOBJD Page 2`, laporan kustom RPG + `\f` + `------CPU------`, 0 false positive pada SQL normal & teks `"Web Page 2"`, pembersihan row-level & `SPOOLED_FILE_DATA`, serta roundtrip DSL & UI checkbox). |
| 8 | `HASIL_UNIT_TEST_v22_30.txt` | Laporan hasil eksekusi verbatim seluruh **201/201 PASS**. |
| 9 | `README.md` | Dokumentasi lengkap fitur & riwayat pembaruan hingga **v22.30 Final**. |
| 10 | `CARA_COMPILE_1EXE.txt` | Panduan verifikasi unit test, cara jalankan aman via Python Embedded, build `--onedir`, maupun 1-EXE di laptop offline kantor. |
| 11 | `HANDOVER_PROGRESS_v22_30.md` | Dokumen handover & progres ini (siap disalin ke chat baru). |

---

## 3. Quality Gates & Verifikasi Terakhir (v22.30 Final)

- **Unit Test Suite (`test_rpa_v22_30_suite.py`):** **201 / 201 PASS** (`OK`, 0 fail, 0 error dalam `26.818s`).
- **Modul Stabil Tak Berubah (SHA-256 Verified):** `rpa_studio.py`, `rpa_engine_as400.py`, dan `rpa_mail_owa.py` **100% identik** dengan `v22.29`.
- **UI Static & Syntax Gate (`studio_ui.py`):**
  - Balanced `<div>` (HTML body) = `709 / 709`
  - Unique static DOM IDs = `626` (Duplicate static IDs = `0`)
  - Unified Core Actions (`CMD_DEFS`) = `26` (`input=3`, `read=3`, `out=8`, `flow=6`, `integ=6`)
  - Disallowed `<input type="number">` / `.type = "number"` = `0 / 0`
  - Node.js `node --check` = `exit 0`
  - English `<option>` gate (`Test12`) = `PASS`
  - Mandatory Copyright (`Copyright (c) Hendrawan CBS 2026. All Rights Reserved.`) = `VERIFIED`
