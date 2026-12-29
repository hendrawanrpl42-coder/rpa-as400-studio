# Handover & Progres Pengembangan — RPA AS/400 Studio (v22.19 Final)

**Dokumen Ringkasan Proyek untuk Melanjutkan Pengembangan di Chat Baru**  
**Copyright (c) Hendrawan CBS 2026. All Rights Reserved.**

---

## 1. Profil & Aturan Wajib Proyek (WAJIB Dibaca di Awal Chat Baru)

| Aspek | Ketentuan Wajib |
|---|---|
| **Nama Aplikasi** | **RPA AS/400 Studio** |
| **Hak Cipta (WAJIB)** | `Copyright (c) Hendrawan CBS 2026. All Rights Reserved.` — WAJIB tetap ada di seluruh file kode, dokumentasi, dan footer UI. |
| **Versi Terakhir** | **`v22.19 Final`** (Teruji **155/155 Unit Test PASS** / 61 Test Classes). Setiap perubahan/rilis baru wajib naikkan nomor versi pada nama ZIP, `README.md`, `CARA_COMPILE_1EXE.txt`, suite unit test, dan laporan hasil uji. |
| **Aturan Versi di UI** | **DILARANG menampilkan nomor versi (`v22.x` / `v23.x`) di antarmuka aplikasi yang terlihat user** (`studio_ui.py` title, sidebar, header, footer, tooltip). Antarmuka harus bersih bergaya aplikasi *enterprise* perbankan. |
| **Aturan Istilah SQL** | **DILARANG menggunakan kata "Transaction" / "transaksi"** di antarmuka kartu SQL, dropdown, simulator, maupun portal. Gunakan istilah 100% general: **`Query (SELECT)`**, **`Execute (INSERT / UPDATE / DELETE)`**, dan **`Group Control (Begin / Commit / Rollback)`**. |
| **Target Lingkungan** | Laptop kantor **Windows 100% offline & terkunci AppLocker**, dijalankan dengan **Python Embedded 3.14.10** atau **PyInstaller 1-EXE (`RPA_AS400_Studio.exe`)**. |
| **Dependensi Runtime** | **HANYA `Pillow` + `openpyxl` + Python Standard Library**. Dilarang menambah dependensi pihak ketiga (`pyodbc`, npm, CDN eksternal) di dalam RPA Studio. |
| **Keamanan AppLocker** | Dilarang membuat file sementara `.ps1` atau `.bat` di disk, dan dilarang mengirim flag `-ExecutionPolicy Bypass`. PowerShell P/Invoke & ODBC DB2 SQL worker berjalan *in-memory* via `SysWOW64\WindowsPowerShell\v1.0\powershell.exe` (dengan fallback `System32`) memakai `-NoProfile -EncodedCommand`; SFTP berjalan via `sftp.exe` OpenSSH bawaan Windows dengan `SSH_ASKPASS` *in-process*. |
| **Dual-Backend 5250** | Auto-Detect otomatis antara **IBM Personal Communications (PCOMM / PC5250 COM)** dan **IBM i Access Client Solutions (IBM ACS / EHLLAPI Bridge)**. |
| **Eksekusi Non-5250** | Workflow yang tidak memakai aksi layar 5250 (hanya `SQL (DB2)`, `TCP Send`, `HTTP Request`, `MFT / SFTP`, `For Each`, logic/file/email) **TIDAK WAJIB** membuka emulator PCOMM / IBM ACS. |
| **Bahasa Komunikasi** | Bahasa Indonesia, ringkas, praktis gaya operasional perbankan / AS400. |

---

## 2. Arsitektur & Daftar 11 File Rilis (`RPAHEND_v22.19_Final_Complete.zip`)

| # | Nama File | Peran & Tanggung Jawab |
|---|---|---|
| 1 | `rpa_studio.py` | Web server lokal (`StudioHandler`), manajemen config `configs\`, Live Test API (`/api/integration/test_step` termasuk `sql_exec` dengan `dry_run`, Data Grid rows/columns, `sqlstate`/`sqlcode`), Connection Profiles API (`DB2 / SQL` + DPAPI vault + `/api/connections/test`), Screen Picker & Control Terminal worker 5250, Preflight Validator, dan launcher dual-mode (`--engine` untuk 1-EXE). |
| 2 | `rpa_engine_as400.py` | Engine eksekusi utama RPA (`[SETUP]`, `[LOOP]`, `[END]`, `[ON_ERROR]`, `[SUB]`), Dual-Backend PCOMM + IBM ACS, **`_exec_sql_exec` + `SqlSessionManager` persisten lintas kartu & Anti-Lock Auto-Rollback di `finally:`**, Excel Vertical Save + Auto-Shift `Insert Row`, `_exec_for_each` (Text Lines & Nested JSON), pencatatan file MFT & SQL export ke `artifacts`, Debug Multi-Breakpoint, Audit Pack `.zip`, dan mode mandiri non-5250. |
| 3 | `rpa_table_core.py` | Parser & serializer DSL `.txt` (termasuk `sql_exec:` multi-baris `{NL}`, `mft_sftp:` dengan `ready_pattern`, `for_each:`, vertical `save:`/`save_img:`/`snap:`, `tcp_send:`, `http_req:`, `fill_row:`, `if`/`while`/`do_while`), fungsi ekspresi `sql_cell([SQL_JSON], row, "COL")`, built-in vars `SQL_*` / `SQL_COL_*` / `SQL_R<N>_*`, AST variable extractor lengkap, Lookup Table CSV/Excel, dan Excel COM fallback. |
| 4 | `rpa_integrations.py` | Engine integrasi penuh: **SQL DB2 Engine (`PS_ODBC_SQL_WORKER` in-memory .NET ODBC via `SysWOW64`/`System32` PowerShell tanpa `-ExecutionPolicy Bypass` + validasi pra-jalan `LOGIN_REQ` + `SqliteSqlSession` + `SqlSessionManager` + `execute_sql_step` dengan alias `group`/`execute` + 4-Format Exporter `xlsx`/`csv`/`txt`/`json` + `sql_cell:` extract rule)**, **TCP Send**, **HTTP Request**, **MFT / SFTP IFS** (`OpenSshSftpTransport` + `FtpsTransport`), **Connection Profiles**, dan **Extract Engine**. |
| 5 | `studio_ui.py` | Seluruh HTML/CSS/JS SPA offline (Dark & Light Mode) untuk Tab 1 Run, Tab 2 Visual Designer (**24 Aksi Inti dalam 5 Kelompok** termasuk kartu **`SQL (DB2)`** ringkas dengan Login IP + Auth Vault langsung terlihat, **`+ Setup Login`**, **`Test Login`**, 3 mode general `Query` / `Execute` / `Group Control`, editor bernomor baris, Export opsional tersembunyi, **Interactive Clickable SQL Data Grid**, dan **Mandatory Dry-Run Confirmation Dialog**), Tab 3 Monitor, dan Tab 4 Assets. |
| 6 | `rpa_mail_owa.py` | Pengirim email otomatis melalui Outlook Web (OWA) berbasis Microsoft Edge session tersimpan (tanpa SMTP password). |
| 7 | `test_rpa_v22_19_suite.py` | Comprehensive Unit Test Suite (**61 Test Classes, 155 unit test** mencakup seluruh regresi v18–v22.18 + `Test61` untuk fix `[WinError 5]` launcher, pre-run login validation `LOGIN_REQ`, alias `group`/`execute`, dan UI kartu SQL ringkas bebas kata Transaction). |
| 8 | `HASIL_UNIT_TEST_v22_19.txt` | Laporan hasil eksekusi verbatim seluruh **155/155 PASS**. |
| 9 | `README.md` | Dokumentasi lengkap fitur & riwayat pembaruan hingga **v22.19 Final**. |
| 10 | `CARA_COMPILE_1EXE.txt` | Panduan langkah demi langkah verifikasi unit test dan build PyInstaller 1-EXE (`RPA_AS400_Studio.exe`) di laptop offline kantor. |
| 11 | `HANDOVER_PROGRESS_v22_19.md` | Dokumen handover & progres ini (siap disalin ke chat baru). |

---

## 3. Ringkasan Pembaruan Terkini (v22.19 Final)

1. **Fix `[WinError 5] Access is denied` pada SQL ODBC Worker:**
   - Mengganti pemanggilan `powershell.exe -NonInteractive -ExecutionPolicy Bypass` menjadi jalur eksplisit `C:\Windows\SysWOW64\WindowsPowerShell\v1.0\powershell.exe` dengan argumen `-NoProfile -EncodedCommand` (sama persis dengan PCOMM/OWA yang aman di laptop terkunci) + *auto-fallback* otomatis ke `System32` pada `PermissionError` maupun mismatch bitness ODBC (`IM014`/`IM002`).
2. **Kartu `SQL (DB2)` Ringkas + Login (IP & Auth Vault) Langsung Terlihat:**
   - Pilihan `Server / Login (DB2)` + tombol `+ Setup Login` + `Test Login` selalu tampil di atas kartu; saat memilih `Direct Login (IP + Auth Vault)`, kolom `Host / IP (AS400)`, `Login (Auth Vault)`, dan `Library (Optional)` langsung tampil di kartu.
   - Validasi pra-jalan memastikan Host/IP dan Login terisi sebelum menyalakan PowerShell (`SQLSTATE: LOGIN_REQ`).
   - Menghapus opsi kartu yang bikin sesak (`Insert Snippet...`, `Variable Binding`, `Driver Override`, `Override ODBC DSN`, `SQLite DB Path`).
3. **Istilah 100% General (`Group Control`):**
   - Seluruh label `"Transaction"` / `"transaksi"` dibersihkan total dan diganti dengan **`Query (SELECT)`**, **`Execute (INSERT / UPDATE / DELETE)`**, dan **`Group Control (Begin / Commit / Rollback)`** (`Begin Group` / `Commit Group` / `Rollback Group`).

---

## 4. Quality Gates & Verifikasi Terakhir (v22.19 Final)

- **Unit Test Suite (`test_rpa_v22_19_suite.py`):** **155 / 155 PASS** (`OK`, 0 fail, 0 error).
- **UI Static & Syntax Gate (`studio_ui.py`):**
  - Balanced `<div>` = `553 / 553`
  - Unique DOM IDs = `518` (0 duplicate)
  - Node.js `node --check` = `exit 0`
  - English `<option>` gate (`Test12`) = `PASS`
  - Zero `"Transaction"` / `"transaksi"` wording in UI = `PASS`
  - Visible version numbers in UI = `0`
  - Mandatory Copyright (`Copyright (c) Hendrawan CBS 2026. All Rights Reserved.`) = `VERIFIED`
