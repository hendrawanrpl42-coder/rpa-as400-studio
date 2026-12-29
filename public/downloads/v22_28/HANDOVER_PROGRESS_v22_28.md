# Handover & Progres Pengembangan — RPA AS/400 Studio (v22.28 Final)

**Dokumen Ringkasan Proyek untuk Melanjutkan Pengembangan di Chat Baru**  
**Copyright (c) Hendrawan CBS 2026. All Rights Reserved.**

---

## 1. Profil & Aturan Wajib Proyek (WAJIB Dibaca di Awal Chat Baru)

| Aspek | Ketentuan Wajib |
|---|---|
| **Nama Aplikasi** | **RPA AS/400 Studio** |
| **Hak Cipta (WAJIB)** | `Copyright (c) Hendrawan CBS 2026. All Rights Reserved.` — WAJIB tetap ada di seluruh file kode, dokumentasi, dan footer UI. |
| **Versi Terakhir** | **`v22.28 Final`** (Teruji **191/191 Unit Test PASS** / 70 Test Classes). Setiap perubahan/rilis baru wajib naikkan nomor versi pada nama ZIP, `README.md`, `CARA_COMPILE_1EXE.txt`, suite unit test, dan laporan hasil uji. |
| **Aturan Versi di UI** | **DILARANG menampilkan nomor versi (`v22.x` / `v23.x`) di antarmuka aplikasi yang terlihat user** (`studio_ui.py` title, sidebar, header, footer, tooltip). Antarmuka harus bersih bergaya aplikasi *enterprise* perbankan. |
| **Aturan Export `Text (.txt)` Integrasi (v22.28)** | Berlaku untuk **semua kartu integrasi yang memiliki Export (`cl_cmd:` dan `sql_exec:`)**: (1) `cl_cmd:` format `Text (.txt)` WAJIB menulis output layar/spool AS/400 persis verbatim (`primary_out`, menjaga spasi awal baris-1 via `strip("\r\n")`, nol `|`, nol `,`, identik dengan `dump:` bahkan jika `export_delim` lama terisi); (2) `sql_exec:` format `Text (.txt)` saat `export_delim` kosong (default) WAJIB menghasilkan dump fixed-width sejajar spasi (`_format_fixed_width_text_dump`, tanpa `|` / `,`); (3) Di UI (`studio_ui.py`), kotak `Delimiter` WAJIB disembunyikan saat `Format = Text (.txt)` atau `JSON (.json)` (hanya tampil untuk `CSV (.csv)`). |
| **Aturan AS/400 CL Command (v22.25–v22.28)** | Kartu **`AS/400 CL Command`** (`cl_cmd:`) memakai profil koneksi SQL/DB2 yang sama (`4. Assets → Connections`), kotak perintah **WAJIB polos tanpa tombol cepat / tanpa preset**, **WAJIB pop-up konfirmasi saat Play / Test & Pick** untuk semua perintah, dan **0 warning saat Run**. **DILARANG keras menanyakan `QSYS2.OUTPUT_QUEUE_ENTRIES_BASIC` / `OUTPUT_QUEUE_ENTRIES`** (full-system spool scan). WAJIB memakai `QSYS2.SPOOLED_FILE_INFO(USER_NAME => '*CURRENT', STARTING_TIMESTAMP => CURRENT_TIMESTAMP - 10 MINUTES)` dengan kolom **`SPOOLED_FILE_NUMBER`** & **`QUALIFIED_JOB_NAME`** + diff 3-tuple `(name, num, qualified_job)` agar menangkap penuh spool **`<job>/USER/QPRTJOB`** dari sesi swapped-user `QZDASOINIT` (plus fallback `FETCH FIRST 200` → `JOB_NAME => '*'` → `DSPJOB JOB(*) OPTION(*SPLF)`). Kamus offline menerjemahkan 10 perintah interaktif `WRK*` (`WRKOBJ`, `WRKLIB`, `WRKUSRPRF`, `WRKOBJPDM`, `WRKMBRPDM`, `WRKLIBPDM`, `WRKJOBD`, `WRKMSGQ`, `WRKDTAARA`, `WRKAUTL`) ke padanan batch IBM i. |
| **Aturan Admin Force-Lock (v22.25)** | Tombol **`Lock Session Now`** / ikon gembok kiri bawah WAJIB mengunci sesi Admin seketika (`_ADMIN_FORCE_LOCKED_USERS`) **meski Windows User ID ada di `admin_users`**, dengan proteksi wajib memiliki Sandi Admin PBKDF2 terlebih dahulu. |
| **Aturan Record AS/400 (v22.24)** | Recorder (`scan_screen_form_fields`, `_extract_subfile_row_anchor`, `resolve_field_record_hint`) WAJIB mempertahankan **seluruh karakter label sebelum field** hingga karakter non-spasi terakhir (termasuk `:`, `.`, `=`, `-`, simbol) + auto `occurrence` untuk label kembar & auto-expand jangkar `fill_row:` subfile. |
| **Aturan Studio Settings & Security (v22.24–v22.28)** | Pengaturan kustom disimpan di `data\studio_settings.json`. Sandi Admin WAJIB menggunakan **PBKDF2-HMAC-SHA256 + salt acak** (tidak pernah plaintext & tidak pernah dikirim ke client), sesi unlock Admin disimpan di memori server + JS memory (bukan `localStorage`), Export JSON WAJIB menghapus semua field rahasia/password, dan Import Snippet WAJIB menolak *path traversal*. |
| **Aturan Istilah SQL** | **DILARANG menggunakan kata "Transaction" / "transaksi"** di antarmuka kartu SQL, dropdown, simulator, maupun portal. Gunakan istilah 100% general: **`Query (SELECT)`**, **`Execute (INSERT / UPDATE / DELETE)`**, dan **`Group Control (Begin / Commit / Rollback)`**. |
| **Aturan UI SQL (KRITIS)** | **DILARANG menaruh setup login / Direct Login / tombol `+ Setup Login` di dalam kartu SQL** — tombol **`+ Setup SQL Login`** WAJIB hanya berada di **`4. Assets → Connections`**, dan modal profil SQL hanya menampilkan **Host / IP** + **Login (Auth Vault)** tanpa pilihan manual driver. |
| **Aturan Keamanan SQL & CL (KRITIS)** | **DILARANG keras memanggil PowerShell / `cmd.exe` / `wscript` / `SysWOW64` / binary blob Base64 / crawling direktori sistem / `OpenProcess` di modul integrasi (`rpa_integrations.py`)**. Eksekusi `QCMDEXC` WAJIB menggunakan parameter binding `?` (termasuk fallback `CALL QSYS.QCMDEXC(?, 00000000XX.00000)`), dan nama spool serta qualified job sebelum `CPYSPLF`/`DLTSPLF` WAJIB lolos validasi regex ketat (`_CL_SAFE_SPLF_NAME_RE`, `_CL_SAFE_QUAL_JOB_RE`). |
| **Target Lingkungan** | Laptop kantor **Windows 100% offline & terkunci AppLocker/EDR**, dijalankan via **Python Embedded 3.14.10** (`python.exe rpa_studio.py`), **PyInstaller `--onedir`**, atau **1-EXE (`RPA_AS400_Studio.exe`)**. |
| **Dependensi Runtime** | **Wajib HANYA `Pillow` + `openpyxl` + Python Standard Library** (tanpa CDN/npm). `pyodbc` bersifat **100% opsional** (*graceful import*). |
| **Backlog Tersimpan** | Ide **Web Picker (Edge CDP Background)** disimpan untuk rilis mendatang (sengaja belum diimplementasikan di `v22.28`). |

---

## 2. Arsitektur & Daftar 11 File Rilis (`RPAHEND_v22.28_Final_Complete.zip`)

| # | Nama File | Peran & Tanggung Jawab |
|---|---|---|
| 1 | `rpa_studio.py` | Web server lokal (`StudioHandler`), Direct Admin Force-Lock (`_ADMIN_FORCE_LOCKED_USERS`, `force_lock_admin_session()`), `cl_cmd` Live Test API (`/api/integration/test_step`) & Pre-Flight Validator (0 warning saat Run), Full-Label Record Disambiguator, Studio Settings + Per-User-ID Profile Resolver + PBKDF2-HMAC-SHA256 Admin Lock + Portable JSON Export/Import, manajemen config `configs\`, Connection Profiles API, Screen Picker & Control Terminal 5250, dan launcher dual-mode (`--engine`). *(100% identik SHA-256 dengan v22.25–v22.27)* |
| 2 | `rpa_engine_as400.py` | Engine eksekusi utama RPA (`[SETUP]`, `[LOOP]`, `[END]`, `[ON_ERROR]`, `[SUB]`), eksekutor `_exec_cl_cmd()` & trace status `cl_cmd`, Dual-Backend PCOMM + IBM ACS, Named SQL Groups + Anti-Lock Auto-Rollback, Excel Vertical Save, `_exec_for_each`, Debug Multi-Breakpoint, Audit Pack `.zip`. *(100% identik SHA-256 dengan v22.25–v22.27)* |
| 3 | `rpa_table_core.py` | Parser & serializer DSL `.txt` (termasuk `cl_cmd:`, built-in vars `CL_*` / `CL_COL_*` / `CL_R<N>_*`, AST extractor, dan `workflow_requires_5250` non-5250 support), `scan_screen_form_fields()` full-label preservation, `find_flex_matches_in_line()`, Lookup Table CSV/Excel, dan Excel COM fallback. *(100% identik SHA-256 dengan v22.25–v22.27)* |
| 4 | `rpa_integrations.py` | Engine integrasi penuh (bebas PowerShell): **Exact Screen Dump TXT Export v22.28** (`export_sql_result(..., raw_text=...)` verbatim untuk `cl_cmd:` menjaga indentasi baris-1 via `strip("\r\n")`, serta `_format_fixed_width_text_dump()` sejajar spasi tanpa `|`/`/`/`delimiter` untuk `sql_exec:`), AS/400 CL Command Engine (`translate_interactive_cl_to_batch` 10 perintah `WRK*` interaktif; `_list_current_job_spools` menangkap penuh spool `QPRTJOB` dari `QZDASOINIT` + diff 3-tuple tanpa full-system scan; `_run_qcmdexc_on_session` berparameter; Job Log bebas kebocoran SQL internal), SQL DB2 (`pyodbc` / Native `odbc32.dll` / JT400 Java 8–25), `SQL7008` / `WITH NC`, `LIB.OBJ` ↔ `LIB/OBJ`, Named Commit Groups, TCP Send, HTTP Request, MFT / SFTP IFS, Connection Profiles, dan Extract Engine. |
| 5 | `studio_ui.py` | Seluruh HTML/CSS/JS SPA offline (Dark & Light Mode) untuk Tab 1 Run, Tab 2 Visual Designer (25 Aksi Inti Terpadu; **v22.28:** default `export_delim: ""` & sembunyikan kotak `Delimiter` otomatis saat format `Text (.txt)` atau `JSON (.json)` pada semua kartu export `sql_exec` & `cl_cmd` + placeholder ekstensi dinamis + petunjuk `dump:`, kartu polos `AS/400 CL Command` tanpa preset, modal konfirmasi wajib Play `#cl-cmd-confirm-modal`, tab Auto Table Grid + Job Log di `#integ-test-modal`), Tab 3 Monitor, Tab 4 Assets, dan Tab 5 Studio Settings (Direct Admin Force-Lock + Admin Unlock `Ctrl+Shift+A` + Preview UI Banner). |
| 6 | `rpa_mail_owa.py` | Pengirim email otomatis melalui Outlook Web (OWA) berbasis Microsoft Edge session tersimpan. *(100% identik SHA-256 dengan v22.19–v22.27)* |
| 7 | `test_rpa_v22_28_suite.py` | Comprehensive Unit Test Suite (**70 Test Classes, 191 unit test** mencakup seluruh regresi v18–v22.27 + **`Test70`** untuk export `Text (.txt)` verbatim layar AS/400 di `cl_cmd`, dump fixed-width sejajar spasi tanpa `|` di `sql_exec`, serta UI menyembunyikan `Delimiter` untuk TXT/JSON di seluruh kartu integrasi). |
| 8 | `HASIL_UNIT_TEST_v22_28.txt` | Laporan hasil eksekusi verbatim seluruh **191/191 PASS**. |
| 9 | `README.md` | Dokumentasi lengkap fitur & riwayat pembaruan hingga **v22.28 Final**. |
| 10 | `CARA_COMPILE_1EXE.txt` | Panduan verifikasi unit test, cara jalankan aman via Python Embedded, build `--onedir`, maupun 1-EXE di laptop offline kantor. |
| 11 | `HANDOVER_PROGRESS_v22_28.md` | Dokumen handover & progres ini (siap disalin ke chat baru). |

---

## 3. Quality Gates & Verifikasi Terakhir (v22.28 Final)

- **Unit Test Suite (`test_rpa_v22_28_suite.py`):** **191 / 191 PASS** (`OK`, 0 fail, 0 error dalam `25.429s`).
- **Modul Stabil Tak Berubah (SHA-256 Verified):** `rpa_studio.py`, `rpa_engine_as400.py`, `rpa_table_core.py`, dan `rpa_mail_owa.py` **100% identik** dengan `v22.25`–`v22.27`.
- **UI Static & Syntax Gate (`studio_ui.py`):**
  - Balanced `<div>` (HTML body) = `699 / 699`
  - Unique static DOM IDs = `619` (Duplicate static IDs = `0`)
  - Unified Core Actions (`CMD_DEFS`) = `25` (`input=3`, `read=3`, `out=8`, `flow=6`, `integ=5`)
  - Node.js `node --check` = `exit 0`
  - English `<option>` gate (`Test12`) = `PASS`
  - Mandatory Copyright (`Copyright (c) Hendrawan CBS 2026. All Rights Reserved.`) = `VERIFIED`
