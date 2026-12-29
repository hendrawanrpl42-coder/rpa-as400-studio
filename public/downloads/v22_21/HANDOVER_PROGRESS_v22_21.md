# Handover & Progres Pengembangan — RPA AS/400 Studio (v22.21 Final)

**Dokumen Ringkasan Proyek untuk Melanjutkan Pengembangan di Chat Baru**  
**Copyright (c) Hendrawan CBS 2026. All Rights Reserved.**

---

## 1. Profil & Aturan Wajib Proyek (WAJIB Dibaca di Awal Chat Baru)

| Aspek | Ketentuan Wajib |
|---|---|
| **Nama Aplikasi** | **RPA AS/400 Studio** |
| **Hak Cipta (WAJIB)** | `Copyright (c) Hendrawan CBS 2026. All Rights Reserved.` — WAJIB tetap ada di seluruh file kode, dokumentasi, dan footer UI. |
| **Versi Terakhir** | **`v22.21 Final`** (Teruji **163/163 Unit Test PASS** / 63 Test Classes). Setiap perubahan/rilis baru wajib naikkan nomor versi pada nama ZIP, `README.md`, `CARA_COMPILE_1EXE.txt`, suite unit test, dan laporan hasil uji. |
| **Aturan Versi di UI** | **DILARANG menampilkan nomor versi (`v22.x` / `v23.x`) di antarmuka aplikasi yang terlihat user** (`studio_ui.py` title, sidebar, header, footer, tooltip). Antarmuka harus bersih bergaya aplikasi *enterprise* perbankan. |
| **Aturan Istilah SQL** | **DILARANG menggunakan kata "Transaction" / "transaksi"** di antarmuka kartu SQL, dropdown, simulator, maupun portal. Gunakan istilah 100% general: **`Query (SELECT)`**, **`Execute (INSERT / UPDATE / DELETE)`**, dan **`Group Control (Begin / Commit / Rollback)`**. |
| **Aturan Keamanan SQL (KRITIS)** | **DILARANG keras memanggil PowerShell / `cmd.exe` / `wscript` / `SysWOW64` / binary blob Base64 / crawling direktori sistem / `OpenProcess` di modul SQL (`rpa_integrations.py`)**. Modul SQL WAJIB memakai **Zero-Config Auto-Detection**: **`pyodbc`** (opsional bila terpasang) → **Native In-Process `ctypes odbc32.dll` (`SQLDriversW`)** → **JT400 / IBM ACS JDBC (`acsbundle.jar` / `jt400.jar` + Java 8–25)** berbasis teks polos agar 100% aman dari EDR/Antivirus laptop kantor. |
| **Target Lingkungan** | Laptop kantor **Windows 100% offline & terkunci AppLocker/EDR**, dijalankan via **Python Embedded 3.14.10** (`python.exe rpa_studio.py`), **PyInstaller `--onedir`**, atau **1-EXE (`RPA_AS400_Studio.exe`)**. |
| **Dependensi Runtime** | **Wajib HANYA `Pillow` + `openpyxl` + Python Standard Library** (tanpa CDN/npm). `pyodbc` bersifat **100% opsional** (*graceful import*, otomatis dipakai bila ada, otomatis fallback bila tidak ada). |
| **Dual-Backend 5250** | Auto-Detect otomatis antara **IBM Personal Communications (PCOMM / PC5250 COM)** dan **IBM i Access Client Solutions (IBM ACS / EHLLAPI Bridge)** — jangan merusak koneksi yang sudah stabil. |
| **Eksekusi Non-5250** | Workflow yang tidak memakai aksi layar 5250 (hanya `SQL (DB2)`, `TCP Send`, `HTTP Request`, `MFT / SFTP`, `For Each`, logic/file/email) **TIDAK WAJIB** membuka emulator PCOMM / IBM ACS. |
| **Bahasa Komunikasi** | Bahasa Indonesia, ringkas, praktis gaya operasional perbankan / AS400. |

---

## 2. Arsitektur & Daftar 11 File Rilis (`RPAHEND_v22.21_Final_Complete.zip`)

| # | Nama File | Peran & Tanggung Jawab |
|---|---|---|
| 1 | `rpa_studio.py` | Web server lokal (`StudioHandler`), manajemen config `configs\`, Live Test API (`/api/integration/test_step`), Connection Profiles API (`DB2 / SQL` + DPAPI vault + `/api/connections/test` + read-only **`GET /api/connections/sql_env`**), Screen Picker & Control Terminal worker 5250, Preflight Validator, dan launcher dual-mode (`--engine`). *(Seluruh kode 5250/PCOMM/ACS/runner 100% tidak diubah)* |
| 2 | `rpa_engine_as400.py` | Engine eksekusi utama RPA (`[SETUP]`, `[LOOP]`, `[END]`, `[ON_ERROR]`, `[SUB]`), Dual-Backend PCOMM + IBM ACS, `_exec_sql_exec` + `SqlSessionManager` persisten lintas kartu & Anti-Lock Auto-Rollback di `finally:`, Excel Vertical Save + Auto-Shift `Insert Row`, `_exec_for_each`, Debug Multi-Breakpoint, Audit Pack `.zip`, dan mode mandiri non-5250. *(Identik SHA-256 dari v22.19/v22.20)* |
| 3 | `rpa_table_core.py` | Parser & serializer DSL `.txt` (termasuk `sql_exec:`, `mft_sftp:`, `for_each:`, vertical `save:`/`save_img:`/`snap:`, `tcp_send:`, `http_req:`, `fill_row:`, `if`/`while`/`do_while`), fungsi ekspresi `sql_cell([SQL_JSON], row, "COL")`, built-in vars `SQL_*`, AST variable extractor lengkap, Lookup Table CSV/Excel, dan Excel COM fallback. *(Identik SHA-256 dari v22.19/v22.20)* |
| 4 | `rpa_integrations.py` | Engine integrasi penuh: **SQL DB2 Zero-Config Auto-Detect & Fallback Engine** (**`PyodbcSqlSession`** opsional + **`NativeOdbcSqlSession`** in-process `ctypes odbc32.dll SQLDriversW` ketat 64/32-bit + **`Jt400JdbcSqlSession`** auto-detect `acsbundle.jar`/`jt400.jar` dari IBM ACS/PCOMM & Java 8–25 via JEP 330 / `javac` / Nashorn + **`AutoFallbackSqlSession`** + **`detect_sql_environment()`** + **`SqliteSqlSession`** + `SqlSessionManager` + 4-Format Exporter), **TCP Send**, **HTTP Request**, **MFT / SFTP IFS**, **Connection Profiles**, dan **Extract Engine**. |
| 5 | `studio_ui.py` | Seluruh HTML/CSS/JS SPA offline (Dark & Light Mode) untuk Tab 1 Run, Tab 2 Visual Designer (**24 Aksi Inti dalam 5 Kelompok** termasuk kartu **`SQL (DB2)`** ringkas & Modal Profil SQL super simpel cukup **Host / IP** + **Login Auth Vault Asset** dengan banner status deteksi otomatis `#cp-sql-auto-env`, 3 mode general `Query` / `Execute` / `Group Control`, serta Interactive SQL Data Grid), Tab 3 Monitor, dan Tab 4 Assets. |
| 6 | `rpa_mail_owa.py` | Pengirim email otomatis melalui Outlook Web (OWA) berbasis Microsoft Edge session tersimpan. *(Identik SHA-256 dari v22.19/v22.20)* |
| 7 | `test_rpa_v22_21_suite.py` | Comprehensive Unit Test Suite (**63 Test Classes, 163 unit test** mencakup seluruh regresi v18–v22.20 + `Test63` untuk verifikasi Zero-Config `odbc_driver=""`, `PyodbcSqlSession` & `AutoFallbackSqlSession`, ranking driver 64-bit, ekstraksi path IBM ACS/PCOMM & `.lnk`, Java 8–25 Nashorn fallback, serta API `/api/connections/sql_env` + modal SQL simpel). |
| 8 | `HASIL_UNIT_TEST_v22_21.txt` | Laporan hasil eksekusi verbatim seluruh **163/163 PASS**. |
| 9 | `README.md` | Dokumentasi lengkap fitur & riwayat pembaruan hingga **v22.21 Final**. |
| 10 | `CARA_COMPILE_1EXE.txt` | Panduan verifikasi unit test, cara jalankan aman via Python Embedded, build `--onedir`, maupun 1-EXE di laptop offline kantor. |
| 11 | `HANDOVER_PROGRESS_v22_21.md` | Dokumen handover & progres ini (siap disalin ke chat baru). |

---

## 3. Ringkasan Pembaruan Terkini (v22.21 Final)

1. **Fix Akar Masalah `[IM002/0]` Saat Test Connection (`rpa_integrations.py`):**
   - `normalize_connection_profile()` tidak lagi mengisi `odbc_driver` kosong dengan `"IBM i Access ODBC Driver"` secara *hardcoded* (sebelumnya selalu mem-bypass *auto-detect*).
   - `list_installed_ibm_odbc_drivers()` kini ketat sesuai arsitektur proses Python (`64-bit` vs `32-bit`) memakai `pyodbc.drivers()`, `odbc32.dll SQLDriversW`, dan `winreg` (`KEY_WOW64_64KEY`/`KEY_WOW64_32KEY`) serta memprioritaskan **`IBM i Access ODBC Driver 64-bit`** di Python 64-bit.
2. **Dukungan Otomatis `pyodbc` (Opsional) + Multi-Driver & Multi-Engine Fallback (`AutoFallbackSqlSession`):**
   - Jika `pyodbc` terpasang (seperti proyek sebelumnya), otomatis dipakai lewat `PyodbcSqlSession`; jika tidak, otomatis jatuh ke `NativeOdbcSqlSession` (`odbc32.dll`) lalu `Jt400JdbcSqlSession` (`acsbundle.jar` / `jt400.jar`).
   - Melakukan *multi-driver retry* otomatis pada `IM002`/`IM003`/`IM014` bahkan untuk profil lama yang sempat tersimpan dengan nama driver *hardcoded*, tanpa pernah menelan error autentikasi asli (`28000`).
3. **Auto-Discovery IBM ACS (`acsbundle.jar`) & PCOMM (`jt400.jar`) + Java 8–25 (Zero-Shell):**
   - Membaca path standar IBM ACS & PCOMM, *read-only* Windows Registry (`ClientSolutions`, `EHLLAPI`, `App Paths\pcsws.exe`, `MuiCache`, `Uninstall`), dan shortcut `.lnk` Desktop/Start Menu (murni Python, 0 PowerShell, 0 `OpenProcess`).
   - Mendukung Java 11+ (JEP 330 `.java`), Java 8–10 JDK (`javac`), maupun Java 8–10 JRE-only (`jdk.nashorn.tools.Shell` + `data/jdbc/RpaJt400Bridge.js`).
4. **Modal Profil SQL Ringkas + Status Auto-Detect Live (`/api/connections/sql_env` & `#cp-sql-auto-env`):**
   - Baris utama modal SQL hanya meminta **Host / IP (AS400 / DB2)** dan **Login (Auth Vault Asset)**, ditambah banner status deteksi driver otomatis secara real-time.

---

## 4. Quality Gates & Verifikasi Terakhir (v22.21 Final)

- **Unit Test Suite (`test_rpa_v22_21_suite.py`):** **163 / 163 PASS** (`OK`, 0 fail, 0 error dalam `24.633s`).
- **UI Static & Syntax Gate (`studio_ui.py`):**
  - Balanced `<div>` (HTML body) = `557 / 557`
  - Unique DOM IDs = `521` (0 duplicate)
  - Node.js `node --check` = `exit 0`
  - English `<option>` gate (`Test12`) = `PASS`
  - Zero PowerShell / Shell / Binary Blob / `OpenProcess` in `rpa_integrations.py` (`Test62` & `Test63`) = `PASS`
  - Zero `"Transaction"` / `"transaksi"` wording in UI = `PASS`
  - Visible version numbers in UI = `0`
  - Mandatory Copyright (`Copyright (c) Hendrawan CBS 2026. All Rights Reserved.`) = `VERIFIED`
