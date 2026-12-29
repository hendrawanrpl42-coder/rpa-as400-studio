# Handover & Progres Pengembangan — RPA AS/400 Studio (v22.22 Final)

**Dokumen Ringkasan Proyek untuk Melanjutkan Pengembangan di Chat Baru**  
**Copyright (c) Hendrawan CBS 2026. All Rights Reserved.**

---

## 1. Profil & Aturan Wajib Proyek (WAJIB Dibaca di Awal Chat Baru)

| Aspek | Ketentuan Wajib |
|---|---|
| **Nama Aplikasi** | **RPA AS/400 Studio** |
| **Hak Cipta (WAJIB)** | `Copyright (c) Hendrawan CBS 2026. All Rights Reserved.` — WAJIB tetap ada di seluruh file kode, dokumentasi, dan footer UI. |
| **Versi Terakhir** | **`v22.22 Final`** (Teruji **167/167 Unit Test PASS** / 64 Test Classes). Setiap perubahan/rilis baru wajib naikkan nomor versi pada nama ZIP, `README.md`, `CARA_COMPILE_1EXE.txt`, suite unit test, dan laporan hasil uji. |
| **Aturan Versi di UI** | **DILARANG menampilkan nomor versi (`v22.x` / `v23.x`) di antarmuka aplikasi yang terlihat user** (`studio_ui.py` title, sidebar, header, footer, tooltip). Antarmuka harus bersih bergaya aplikasi *enterprise* perbankan. |
| **Aturan Istilah SQL** | **DILARANG menggunakan kata "Transaction" / "transaksi"** di antarmuka kartu SQL, dropdown, simulator, maupun portal. Gunakan istilah 100% general: **`Query (SELECT)`**, **`Execute (INSERT / UPDATE / DELETE)`**, dan **`Group Control (Begin / Commit / Rollback)`**. |
| **Aturan UI SQL (KRITIS)** | **DILARANG menampilkan pilihan driver/DSN/JAR/Java/Commit/Naming/Library/SQLite di UI SQL** — user hanya mengisi **Host / IP** dan memilih **Login (Auth Vault — User & Pass)**, sementara seluruh deteksi driver berjalan 100% otomatis di background. |
| **Aturan Keamanan SQL (KRITIS)** | **DILARANG keras memanggil PowerShell / `cmd.exe` / `wscript` / `SysWOW64` / binary blob Base64 / crawling direktori sistem / `OpenProcess` di modul SQL (`rpa_integrations.py`)**. Modul SQL WAJIB memakai **Zero-Config Auto-Detection**: **`pyodbc`** (opsional) → **Native In-Process `ctypes odbc32.dll` (`SQLDriversW`)** → **JT400 / IBM ACS JDBC (`acsbundle.jar` / `jt400.jar` + Java 8–25 via `URLClassLoader` + `Driver.connect()`)**. |
| **Target Lingkungan** | Laptop kantor **Windows 100% offline & terkunci AppLocker/EDR**, dijalankan via **Python Embedded 3.14.10** (`python.exe rpa_studio.py`), **PyInstaller `--onedir`**, atau **1-EXE (`RPA_AS400_Studio.exe`)**. |
| **Dependensi Runtime** | **Wajib HANYA `Pillow` + `openpyxl` + Python Standard Library** (tanpa CDN/npm). `pyodbc` bersifat **100% opsional** (*graceful import*). |
| **Dual-Backend 5250** | Auto-Detect otomatis antara **IBM Personal Communications (PCOMM / PC5250 COM)** dan **IBM i Access Client Solutions (IBM ACS / EHLLAPI Bridge)** — jangan merusak koneksi yang sudah stabil. |
| **Eksekusi Non-5250** | Workflow yang tidak memakai aksi layar 5250 (hanya `SQL (DB2)`, `TCP Send`, `HTTP Request`, `MFT / SFTP`, `For Each`, logic/file/email) **TIDAK WAJIB** membuka emulator PCOMM / IBM ACS. |
| **Bahasa Komunikasi** | Bahasa Indonesia, ringkas, praktis gaya operasional perbankan / AS400. |

---

## 2. Arsitektur & Daftar 11 File Rilis (`RPAHEND_v22.22_Final_Complete.zip`)

| # | Nama File | Peran & Tanggung Jawab |
|---|---|---|
| 1 | `rpa_studio.py` | Web server lokal (`StudioHandler`), manajemen config `configs\`, Live Test API (`/api/integration/test_step`), Connection Profiles API (`DB2 / SQL` + DPAPI vault + `/api/connections/test` + `/api/connections/sql_env`), Screen Picker & Control Terminal worker 5250, Preflight Validator, dan launcher dual-mode (`--engine`). *(Identik SHA-256 dari v22.21)* |
| 2 | `rpa_engine_as400.py` | Engine eksekusi utama RPA (`[SETUP]`, `[LOOP]`, `[END]`, `[ON_ERROR]`, `[SUB]`), Dual-Backend PCOMM + IBM ACS, `_exec_sql_exec` + `SqlSessionManager` persisten lintas kartu & Anti-Lock Auto-Rollback di `finally:`, Excel Vertical Save + Auto-Shift `Insert Row`, `_exec_for_each`, Debug Multi-Breakpoint, Audit Pack `.zip`, dan mode mandiri non-5250. *(Identik SHA-256 dari v22.19–v22.21)* |
| 3 | `rpa_table_core.py` | Parser & serializer DSL `.txt` (termasuk `sql_exec:`, `mft_sftp:`, `for_each:`, vertical `save:`/`save_img:`/`snap:`, `tcp_send:`, `http_req:`, `fill_row:`, `if`/`while`/`do_while`), fungsi ekspresi `sql_cell([SQL_JSON], row, "COL")`, built-in vars `SQL_*`, AST variable extractor lengkap, Lookup Table CSV/Excel, dan Excel COM fallback. *(Identik SHA-256 dari v22.19–v22.21)* |
| 4 | `rpa_integrations.py` | Engine integrasi penuh: **SQL DB2 Zero-PowerShell & Zero-Config Auto-Detect Engine** (`PyodbcSqlSession` opsional + `NativeOdbcSqlSession` in-process `odbc32.dll SQLDriversW` ketat 64/32-bit + **`Jt400JdbcSqlSession`** dengan **`_resolve_jdbc_driver_jars()`** nested-JAR auto-extract untuk `acsbundle.jar` & explicit **`URLClassLoader` + `Driver.connect(url, props)`** untuk Java 8–25 + `AutoFallbackSqlSession` + `SqliteSqlSession` + `SqlSessionManager` + 4-Format Exporter), **TCP Send**, **HTTP Request**, **MFT / SFTP IFS**, **Connection Profiles**, dan **Extract Engine**. |
| 5 | `studio_ui.py` | Seluruh HTML/CSS/JS SPA offline (Dark & Light Mode) untuk Tab 1 Run, Tab 2 Visual Designer (**24 Aksi Inti dalam 5 Kelompok** termasuk kartu **`SQL (DB2)`** & Modal Profil SQL **100% Zero-Choice** yang hanya menampilkan **Host / IP** + **Login Auth Vault**, 3 mode general `Query` / `Execute` / `Group Control`, serta Interactive SQL Data Grid), Tab 3 Monitor, dan Tab 4 Assets. |
| 6 | `rpa_mail_owa.py` | Pengirim email otomatis melalui Outlook Web (OWA) berbasis Microsoft Edge session tersimpan. *(Identik SHA-256 dari v22.19–v22.21)* |
| 7 | `test_rpa_v22_22_suite.py` | Comprehensive Unit Test Suite (**64 Test Classes, 167 unit test** mencakup seluruh regresi v18–v22.21 + **`Test64`** untuk `_resolve_jdbc_driver_jars` flat/nested/sibling, Java 8 Nashorn & Java 11–25 `URLClassLoader` + `Driver.connect()`, transmisi `_RPA_SQL_JAR` & RPC `JAR=`, serta verifikasi Zero-Choice UI). |
| 8 | `HASIL_UNIT_TEST_v22_22.txt` | Laporan hasil eksekusi verbatim seluruh **167/167 PASS**. |
| 9 | `README.md` | Dokumentasi lengkap fitur & riwayat pembaruan hingga **v22.22 Final**. |
| 10 | `CARA_COMPILE_1EXE.txt` | Panduan verifikasi unit test, cara jalankan aman via Python Embedded, build `--onedir`, maupun 1-EXE di laptop offline kantor. |
| 11 | `HANDOVER_PROGRESS_v22_22.md` | Dokumen handover & progres ini (siap disalin ke chat baru). |

---

## 3. Ringkasan Pembaruan Terkini (v22.22 Final)

1. **Fix Total `java.lang.ClassNotFoundException: com.ibm.as400.access.AS400JDBCDriver` pada Java 8 + IBM ACS `acsbundle.jar` (`rpa_integrations.py`):**
   - Memperbaiki `_JT400_BRIDGE_NASHORN_JS` (Java 8 JRE) dan `_JT400_BRIDGE_JAVA_SRC` (Java 11–25) untuk memuat JAR secara eksplisit via **`URLClassLoader`** (`_RPA_SQL_JAR` / `req.JAR`), menyetel `Thread.currentThread().setContextClassLoader(cl)`, dan memanggil **`driverObj.connect(url, props)`** secara langsung agar tidak pernah terblokir `ExtClassLoader` maupun `DriverManager` Java 8.
   - Menambahkan **`_resolve_jdbc_driver_jars()`** berbasis `zipfile` Python murni yang otomatis memeriksa keberadaan `com/ibm/as400/access/AS400JDBCDriver.class` di root JAR, di dalam nested `*.jar` pada One-JAR `acsbundle.jar` (ekstrak sekali ke `data/jdbc/acs_jt400_driver.jar` dengan cache stamp), maupun pada file sibling `jt400*.jar`.
2. **Buang Semua Pilihan Driver / Opsi Teknis di UI SQL (`studio_ui.py`):**
   - Menghapus total blok `<details>`, `Driver Mode`, `ODBC DSN`, `Naming`, `JT400/ACS JAR Path`, `Java Path`, `Commitment Control`, `ODBC Driver Name`, `SQLite DB Path`, `Custom String`, `Library`, `Username Override`, `Timeout`, dan banner status dari modal profil SQL (`#cp-fields-sql`), serta menghapus `Library (Optional)` dari Direct Login kartu `SQL (DB2)`.
   - User kini cukup mengisi **Host / IP** dan memilih **Login (Auth Vault — User & Pass)**; sistem selalu menjalankan `driver="auto"` di background.
3. **Koneksi Stabil Eksisting 100% Tidak Berubah:**
   - `rpa_studio.py`, `rpa_engine_as400.py`, `rpa_table_core.py`, dan `rpa_mail_owa.py` terverifikasi SHA-256 **100% identik**.

---

## 4. Quality Gates & Verifikasi Terakhir (v22.22 Final)

- **Unit Test Suite (`test_rpa_v22_22_suite.py`):** **167 / 167 PASS** (`OK`, 0 fail, 0 error dalam `23.716s`).
- **UI Static & Syntax Gate (`studio_ui.py`):**
  - Balanced `<div>` (HTML body) = `540 / 540`
  - Unique DOM IDs = `507` (0 duplicate)
  - Node.js `node --check` = `exit 0` (termasuk `_JT400_BRIDGE_NASHORN_JS`)
  - English `<option>` gate (`Test12`) = `PASS`
  - Zero PowerShell / Shell / Binary Blob / `OpenProcess` in `rpa_integrations.py` (`Test62` & `Test63`) = `PASS`
  - Zero Manual Driver Options in SQL Modal & Card (`Test64`) = `PASS`
  - Zero `"Transaction"` / `"transaksi"` wording in UI = `PASS`
  - Visible version numbers in UI = `0`
  - Mandatory Copyright (`Copyright (c) Hendrawan CBS 2026. All Rights Reserved.`) = `VERIFIED`
