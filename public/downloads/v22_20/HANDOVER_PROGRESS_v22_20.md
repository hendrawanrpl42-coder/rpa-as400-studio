# Handover & Progres Pengembangan — RPA AS/400 Studio (v22.20 Final)

**Dokumen Ringkasan Proyek untuk Melanjutkan Pengembangan di Chat Baru**  
**Copyright (c) Hendrawan CBS 2026. All Rights Reserved.**

---

## 1. Profil & Aturan Wajib Proyek (WAJIB Dibaca di Awal Chat Baru)

| Aspek | Ketentuan Wajib |
|---|---|
| **Nama Aplikasi** | **RPA AS/400 Studio** |
| **Hak Cipta (WAJIB)** | `Copyright (c) Hendrawan CBS 2026. All Rights Reserved.` — WAJIB tetap ada di seluruh file kode, dokumentasi, dan footer UI. |
| **Versi Terakhir** | **`v22.20 Final`** (Teruji **159/159 Unit Test PASS** / 62 Test Classes). Setiap perubahan/rilis baru wajib naikkan nomor versi pada nama ZIP, `README.md`, `CARA_COMPILE_1EXE.txt`, suite unit test, dan laporan hasil uji. |
| **Aturan Versi di UI** | **DILARANG menampilkan nomor versi (`v22.x` / `v23.x`) di antarmuka aplikasi yang terlihat user** (`studio_ui.py` title, sidebar, header, footer, tooltip). Antarmuka harus bersih bergaya aplikasi *enterprise* perbankan. |
| **Aturan Istilah SQL** | **DILARANG menggunakan kata "Transaction" / "transaksi"** di antarmuka kartu SQL, dropdown, simulator, maupun portal. Gunakan istilah 100% general: **`Query (SELECT)`**, **`Execute (INSERT / UPDATE / DELETE)`**, dan **`Group Control (Begin / Commit / Rollback)`**. |
| **Aturan Keamanan SQL (KRITIS)** | **DILARANG keras memanggil PowerShell / `cmd.exe` / `wscript` / `SysWOW64` / binary blob Base64 / crawling direktori sistem di modul SQL (`rpa_integrations.py`)**. Modul SQL WAJIB memakai **Native In-Process `ctypes odbc32.dll`** (mendukung driver ODBC PCOMM & IBM ACS) dan/atau **JT400 / IBM ACS JDBC (`jt400.jar` / `acsbundle.jar`)** berbasis teks polos agar tidak memicu EDR/Antivirus laptop kantor. |
| **Target Lingkungan** | Laptop kantor **Windows 100% offline & terkunci AppLocker/EDR**, dijalankan via **Python Embedded 3.14.10** (`python.exe rpa_studio.py`), **PyInstaller `--onedir`**, atau **1-EXE (`RPA_AS400_Studio.exe`)**. |
| **Dependensi Runtime** | **HANYA `Pillow` + `openpyxl` + Python Standard Library**. Dilarang menambah dependensi pihak ketiga (`pyodbc`, npm, CDN eksternal) di dalam RPA Studio. |
| **Dual-Backend 5250** | Auto-Detect otomatis antara **IBM Personal Communications (PCOMM / PC5250 COM)** dan **IBM i Access Client Solutions (IBM ACS / EHLLAPI Bridge)** — jangan merusak koneksi yang sudah stabil. |
| **Eksekusi Non-5250** | Workflow yang tidak memakai aksi layar 5250 (hanya `SQL (DB2)`, `TCP Send`, `HTTP Request`, `MFT / SFTP`, `For Each`, logic/file/email) **TIDAK WAJIB** membuka emulator PCOMM / IBM ACS. |
| **Bahasa Komunikasi** | Bahasa Indonesia, ringkas, praktis gaya operasional perbankan / AS400. |

---

## 2. Arsitektur & Daftar 11 File Rilis (`RPAHEND_v22.20_Final_Complete.zip`)

| # | Nama File | Peran & Tanggung Jawab |
|---|---|---|
| 1 | `rpa_studio.py` | Web server lokal (`StudioHandler`), manajemen config `configs\`, Live Test API (`/api/integration/test_step`), Connection Profiles API (`DB2 / SQL` + DPAPI vault + `/api/connections/test`), Screen Picker & Control Terminal worker 5250, Preflight Validator, dan launcher dual-mode (`--engine`). *(Identik & tidak disentuh dari v22.19)* |
| 2 | `rpa_engine_as400.py` | Engine eksekusi utama RPA (`[SETUP]`, `[LOOP]`, `[END]`, `[ON_ERROR]`, `[SUB]`), Dual-Backend PCOMM + IBM ACS, `_exec_sql_exec` + `SqlSessionManager` persisten lintas kartu & Anti-Lock Auto-Rollback di `finally:`, Excel Vertical Save + Auto-Shift `Insert Row`, `_exec_for_each`, Debug Multi-Breakpoint, Audit Pack `.zip`, dan mode mandiri non-5250. *(Identik & tidak disentuh dari v22.19)* |
| 3 | `rpa_table_core.py` | Parser & serializer DSL `.txt` (termasuk `sql_exec:`, `mft_sftp:`, `for_each:`, vertical `save:`/`save_img:`/`snap:`, `tcp_send:`, `http_req:`, `fill_row:`, `if`/`while`/`do_while`), fungsi ekspresi `sql_cell([SQL_JSON], row, "COL")`, built-in vars `SQL_*`, AST variable extractor lengkap, Lookup Table CSV/Excel, dan Excel COM fallback. *(Identik & tidak disentuh dari v22.19)* |
| 4 | `rpa_integrations.py` | Engine integrasi penuh: **SQL DB2 Zero-PowerShell Engine** (**`NativeOdbcSqlSession`** in-process `ctypes odbc32.dll` auto-detect PCOMM & IBM ACS ODBC driver via `winreg` + **`Jt400JdbcSqlSession`** via `jt400.jar`/`acsbundle.jar` & plain-text `RpaJt400Bridge.java` + **`SqliteSqlSession`** + `SqlSessionManager` + `execute_sql_step` + 4-Format Exporter), **TCP Send**, **HTTP Request**, **MFT / SFTP IFS**, **Connection Profiles**, dan **Extract Engine**. |
| 5 | `studio_ui.py` | Seluruh HTML/CSS/JS SPA offline (Dark & Light Mode) untuk Tab 1 Run, Tab 2 Visual Designer (**24 Aksi Inti dalam 5 Kelompok** termasuk kartu **`SQL (DB2)`** ringkas dengan Login IP + Auth Vault langsung terlihat, `+ Setup Login`, `Test Login`, 3 mode general `Query` / `Execute` / `Group Control`, Interactive SQL Data Grid, serta opsi profil koneksi `Native ODBC DLL` & `JT400 / IBM ACS JDBC`), Tab 3 Monitor, dan Tab 4 Assets. |
| 6 | `rpa_mail_owa.py` | Pengirim email otomatis melalui Outlook Web (OWA) berbasis Microsoft Edge session tersimpan. *(Identik & tidak disentuh dari v22.19)* |
| 7 | `test_rpa_v22_20_suite.py` | Comprehensive Unit Test Suite (**62 Test Classes, 159 unit test** mencakup seluruh regresi v18–v22.19 + `Test62` untuk verifikasi Zero-PowerShell/Zero-Shell/Zero-Binary-Blob, Native In-Process `odbc32.dll` Query/Execute/Group Control, dan live OpenJDK `RpaJt400Bridge.java` ping). |
| 8 | `HASIL_UNIT_TEST_v22_20.txt` | Laporan hasil eksekusi verbatim seluruh **159/159 PASS**. |
| 9 | `README.md` | Dokumentasi lengkap fitur & riwayat pembaruan hingga **v22.20 Final**. |
| 10 | `CARA_COMPILE_1EXE.txt` | Panduan verifikasi unit test, cara jalankan aman via Python Embedded, build `--onedir`, maupun 1-EXE di laptop offline kantor. |
| 11 | `HANDOVER_PROGRESS_v22_20.md` | Dokumen handover & progres ini (siap disalin ke chat baru). |

---

## 3. Ringkasan Pembaruan Terkini (v22.20 Final)

1. **Penghapusan Total PowerShell dari Modul SQL (`rpa_integrations.py`):**
   - Menghapus total `PS_ODBC_SQL_WORKER` dan seluruh pemanggilan `powershell.exe` / `-EncodedCommand` / `-ExecutionPolicy` / `SysWOW64` / binary blob / disk crawling dari modul SQL agar EDR/Antivirus laptop kantor tidak memblokir atau mengkarantina aplikasi.
2. **Native In-Process Windows ODBC DLL (`NativeOdbcSqlSession` via `ctypes odbc32.dll`):**
   - Berjalan **100% di dalam proses Python (0 child process, 0 file temp)** dan otomatis mendeteksi driver ODBC dari **PCOMM (`Client Access` / `iSeries Access ODBC Driver`)** maupun **IBM ACS (`IBM i Access ODBC Driver`)** via `winreg`.
   - Mendukung penuh `Query (SELECT)`, `Execute (INSERT / UPDATE / DELETE)`, *parameterized binding*, dan `Group Control` (`Begin / Commit / Rollback`) via `SQL_ATTR_AUTOCOMMIT` & `SQLEndTran`.
3. **Mode Dinamis `JT400 / IBM ACS JDBC` (`Jt400JdbcSqlSession`):**
   - Mendukung koneksi langsung memakai `jt400.jar` atau `acsbundle.jar` (bawaan IBM ACS) melalui jembatan teks polos `data/jdbc/RpaJt400Bridge.java` (tanpa binary terkompresi di dalam `.exe`, pencarian lokasi jar terbatas pada path eksplisit yang aman).
4. **Koneksi Stabil Eksisting 100% Tidak Berubah:**
   - `rpa_studio.py`, `rpa_engine_as400.py`, `rpa_table_core.py`, dan `rpa_mail_owa.py` terverifikasi SHA-256 **100% identik** dengan versi stabil sebelumnya.

---

## 4. Quality Gates & Verifikasi Terakhir (v22.20 Final)

- **Unit Test Suite (`test_rpa_v22_20_suite.py`):** **159 / 159 PASS** (`OK`, 0 fail, 0 error — termasuk uji live OpenJDK `RpaJt400Bridge.java` & Native ODBC DLL mock).
- **UI Static & Syntax Gate (`studio_ui.py`):**
  - Balanced `<div>` = `1108 / 1108`
  - Unique DOM IDs = `554` (0 duplicate)
  - Node.js `node --check` = `exit 0`
  - English `<option>` gate (`Test12`) = `PASS`
  - Zero PowerShell / Shell / Binary Blob in `rpa_integrations.py` (`Test62`) = `PASS`
  - Zero `"Transaction"` / `"transaksi"` wording in UI = `PASS`
  - Visible version numbers in UI = `0`
  - Mandatory Copyright (`Copyright (c) Hendrawan CBS 2026. All Rights Reserved.`) = `VERIFIED`
