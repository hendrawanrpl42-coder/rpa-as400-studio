# Handover & Progres Pengembangan — RPA AS/400 Studio (v22.23 Final)

**Dokumen Ringkasan Proyek untuk Melanjutkan Pengembangan di Chat Baru**  
**Copyright (c) Hendrawan CBS 2026. All Rights Reserved.**

---

## 1. Profil & Aturan Wajib Proyek (WAJIB Dibaca di Awal Chat Baru)

| Aspek | Ketentuan Wajib |
|---|---|
| **Nama Aplikasi** | **RPA AS/400 Studio** |
| **Hak Cipta (WAJIB)** | `Copyright (c) Hendrawan CBS 2026. All Rights Reserved.` — WAJIB tetap ada di seluruh file kode, dokumentasi, dan footer UI. |
| **Versi Terakhir** | **`v22.23 Final`** (Teruji **172/172 Unit Test PASS** / 65 Test Classes). Setiap perubahan/rilis baru wajib naikkan nomor versi pada nama ZIP, `README.md`, `CARA_COMPILE_1EXE.txt`, suite unit test, dan laporan hasil uji. |
| **Aturan Versi di UI** | **DILARANG menampilkan nomor versi (`v22.x` / `v23.x`) di antarmuka aplikasi yang terlihat user** (`studio_ui.py` title, sidebar, header, footer, tooltip). Antarmuka harus bersih bergaya aplikasi *enterprise* perbankan. |
| **Aturan Istilah SQL** | **DILARANG menggunakan kata "Transaction" / "transaksi"** di antarmuka kartu SQL, dropdown, simulator, maupun portal. Gunakan istilah 100% general: **`Query (SELECT)`**, **`Execute (INSERT / UPDATE / DELETE)`**, dan **`Group Control (Begin / Commit / Rollback)`**. |
| **Aturan UI SQL (KRITIS)** | **DILARANG menaruh setup login / Direct Login / tombol `+ Setup Login` di dalam kartu SQL** — tombol **`+ Setup SQL Login`** WAJIB hanya berada di **`4. Assets → Connections`**, dan modal profil SQL hanya menampilkan **Host / IP** + **Login (Auth Vault)** tanpa pilihan manual driver. |
| **Aturan DB2 Non-Journaled & Naming** | Wajib mendukung tabel AS/400 **tanpa journal (`SQL7008` / `WITH NC`)** di mode Normal maupun `No Journal (WITH NC)` baik saat **Play** maupun **Run**, serta mendukung bebas penulisan **`LIBRARY.OBJECT` maupun `LIBRARY/OBJECT`** tanpa merusak pembagian matematika (`AMT / 100`) atau literal string (`'A/B'`). |
| **Aturan Keamanan SQL (KRITIS)** | **DILARANG keras memanggil PowerShell / `cmd.exe` / `wscript` / `SysWOW64` / binary blob Base64 / crawling direktori sistem / `OpenProcess` di modul SQL (`rpa_integrations.py`)**. Modul SQL WAJIB memakai **Zero-Config Auto-Detection**: **`pyodbc`** (opsional) → **Native In-Process `ctypes odbc32.dll` (`SQLDriversW`)** → **JT400 / IBM ACS JDBC (`acsbundle.jar` / `jt400.jar` + Java 8–25 via `URLClassLoader` + `Driver.connect()`)**. |
| **Target Lingkungan** | Laptop kantor **Windows 100% offline & terkunci AppLocker/EDR**, dijalankan via **Python Embedded 3.14.10** (`python.exe rpa_studio.py`), **PyInstaller `--onedir`**, atau **1-EXE (`RPA_AS400_Studio.exe`)**. |
| **Dependensi Runtime** | **Wajib HANYA `Pillow` + `openpyxl` + Python Standard Library** (tanpa CDN/npm). `pyodbc` bersifat **100% opsional** (*graceful import*). |
| **Dual-Backend 5250** | Auto-Detect otomatis antara **IBM Personal Communications (PCOMM / PC5250 COM)** dan **IBM i Access Client Solutions (IBM ACS / EHLLAPI Bridge)** — jangan merusak koneksi yang sudah stabil. |
| **Eksekusi Non-5250** | Workflow yang tidak memakai aksi layar 5250 (hanya `SQL (DB2)`, `TCP Send`, `HTTP Request`, `MFT / SFTP`, `For Each`, logic/file/email) **TIDAK WAJIB** membuka emulator PCOMM / IBM ACS. |
| **Bahasa Komunikasi** | Bahasa Indonesia, ringkas, praktis gaya operasional perbankan / AS400. |

---

## 2. Arsitektur & Daftar 11 File Rilis (`RPAHEND_v22.23_Final_Complete.zip`)

| # | Nama File | Peran & Tanggung Jawab |
|---|---|---|
| 1 | `rpa_studio.py` | Web server lokal (`StudioHandler`), manajemen config `configs\`, Live Test API (`/api/integration/test_step` mendukung single card & **`Play Group`** atomik via `execute_sql_group_steps`), Connection Profiles API (`DB2 / SQL` + DPAPI vault + `/api/connections/test` + `/api/connections/sql_env`), Screen Picker & Control Terminal worker 5250, Preflight Validator, dan launcher dual-mode (`--engine`). |
| 2 | `rpa_engine_as400.py` | Engine eksekusi utama RPA (`[SETUP]`, `[LOOP]`, `[END]`, `[ON_ERROR]`, `[SUB]`), Dual-Backend PCOMM + IBM ACS (tidak diubah), **`_build_sql_group_plan()`** + `_exec_sql_exec` + `SqlSessionManager` persisten per **`sql_group`** + `finalize_auto_groups()` & Anti-Lock Auto-Rollback di `finally:`, Excel Vertical Save + Auto-Shift `Insert Row`, `_exec_for_each`, Debug Multi-Breakpoint, Audit Pack `.zip`, dan mode mandiri non-5250. |
| 3 | `rpa_table_core.py` | Parser & serializer DSL `.txt` (termasuk `sql_exec:` dengan **`sql_group=`** & **`tx_mode=no_journal`**, `mft_sftp:`, `for_each:`, vertical `save:`/`save_img:`/`snap:`, `tcp_send:`, `http_req:`, `fill_row:`, `if`/`while`/`do_while`), fungsi ekspresi `sql_cell([SQL_JSON], row, "COL")`, built-in vars `SQL_*`, AST variable extractor lengkap, Lookup Table CSV/Excel, dan Excel COM fallback. |
| 4 | `rpa_integrations.py` | Engine integrasi penuh: **SQL DB2 Zero-PowerShell & Zero-Config Auto-Detect Engine** (`PyodbcSqlSession` opsional + `NativeOdbcSqlSession` + `Jt400JdbcSqlSession` Java 8–25 `URLClassLoader` + `Driver.connect()` + nested-JAR extract), **`normalize_ibmi_sql_naming()`** (`LIB.OBJ` ↔ `LIB/OBJ`), **`append_ibmi_with_nc()`** & **auto-fallback `SQL7008` reason code 3** (Play & Run, aman zero-double-exec), **Named `SqlSessionManager` Groups** + **`execute_sql_group_steps()`**, **TCP Send**, **HTTP Request**, **MFT / SFTP IFS**, **Connection Profiles**, dan **Extract Engine**. |
| 5 | `studio_ui.py` | Seluruh HTML/CSS/JS SPA offline (Dark & Light Mode) untuk Tab 1 Run, Tab 2 Visual Designer (**24 Aksi Inti dalam 5 Kelompok** termasuk kartu **`SQL (DB2)`** bersih tanpa setup login, **SQL Groups Overview Bar** dengan penghitung kartu + **`Play Group`**, modal **`+ New Group`**, badge posisi **`GROUP_1 · 1/3`** vs **`Standalone`**, mode **`Commit / Rollback (Auto)`** & **`No Journal (WITH NC)`**), Tab 3 Monitor, dan Tab 4 Assets (**`+ Setup SQL Login`** khusus di `Connections`). |
| 6 | `rpa_mail_owa.py` | Pengirim email otomatis melalui Outlook Web (OWA) berbasis Microsoft Edge session tersimpan. *(Identik SHA-256 dari v22.19–v22.22)* |
| 7 | `test_rpa_v22_23_suite.py` | Comprehensive Unit Test Suite (**65 Test Classes, 172 unit test** mencakup seluruh regresi v18–v22.22 + **`Test65`** untuk `normalize_ibmi_sql_naming`, `append_ibmi_with_nc`, `tx_mode=no_journal/none` Play & Run, auto-fallback `SQL7008` reason 3 standalone & active group zero-double-exec, Named SQL Groups + Standalone Commit/Rollback, serta UI Assets-Only Login & Group Overview). |
| 8 | `HASIL_UNIT_TEST_v22_23.txt` | Laporan hasil eksekusi verbatim seluruh **172/172 PASS**. |
| 9 | `README.md` | Dokumentasi lengkap fitur & riwayat pembaruan hingga **v22.23 Final**. |
| 10 | `CARA_COMPILE_1EXE.txt` | Panduan verifikasi unit test, cara jalankan aman via Python Embedded, build `--onedir`, maupun 1-EXE di laptop offline kantor. |
| 11 | `HANDOVER_PROGRESS_v22_23.md` | Dokumen handover & progres ini (siap disalin ke chat baru). |

---

## 3. Ringkasan Pembaruan Terkini (v22.23 Final)

1. **Fix Total `[SQL7008]` (SQLSTATE `55019`, reason code 3 — tabel tanpa journal) di Play & Run (`rpa_integrations.py`):**
   - Memperbaiki mode `No Journal (WITH NC)` (`tx_mode=no_journal` / `none` / `no_tx` / `nc`) agar benar-benar memakai `commit_mode="none"`, `use_tx=False`, dan menyisipkan `WITH NC` pada `INSERT`/`UPDATE`/`DELETE`/`MERGE`.
   - Menambahkan auto-fallback `SQL7008` reason code 3 di mode normal `tx_mode="auto"` (baik standalone maupun di dalam active Group — mengulang mulai statement gagal tanpa eksekusi ganda; `dry_run=True` tetap menolak aman agar tidak memodifikasi DB).
2. **Dukungan Penulisan `LIBRARY.OBJECT` dan `LIBRARY/OBJECT` (`normalize_ibmi_sql_naming`):**
   - Konversi otomatis posisi objek tabel/prosedur/indeks tanpa mengubah pembagian (`AMT / 100`), literal string (`'A/B'`), atau komentar SQL.
3. **Login SQL Dipindah Eksklusif ke `4. Assets → Connections` (`studio_ui.py`):**
   - Seluruh tombol `+ Setup Login`, `Test Login`, `Direct Login`, dan input `Host / IP` / `Auth Vault` dihapus dari kartu SQL dan dipindahkan menjadi **`+ Setup SQL Login`** di Tab 4 Assets → Connections.
4. **Named SQL Commit Groups + Indikator Standalone (`studio_ui.py`, `rpa_integrations.py`, `rpa_engine_as400.py`, `rpa_table_core.py`):**
   - Bar ringkasan Group di atas daftar langkah (`GROUP_1 (3 cards) [Play Group]`, `Standalone (Not in Group): N cards`, `+ New Group`), warna & badge posisi per kartu (`GROUP_1 · 1/3` vs `Standalone`), Commit/Rollback atomik per Group saat Play Group maupun Run, serta dukungan penuh Commit/Rollback pada kartu Standalone.

---

## 4. Quality Gates & Verifikasi Terakhir (v22.23 Final)

- **Unit Test Suite (`test_rpa_v22_23_suite.py`):** **172 / 172 PASS** (`OK`, 0 fail, 0 error dalam `24.310s`).
- **UI Static & Syntax Gate (`studio_ui.py`):**
  - Balanced `<div>` (HTML body) = `547 / 547`
  - Unique DOM IDs = `512` (0 duplicate)
  - Node.js `node --check` = `exit 0` (termasuk `_JT400_BRIDGE_NASHORN_JS`)
  - English `<option>` gate (`Test12`) = `PASS`
  - Zero PowerShell / Shell / Binary Blob / `OpenProcess` in `rpa_integrations.py` (`Test62` & `Test63`) = `PASS`
  - Zero Manual Driver Options & Assets-Only SQL Login + Named Groups (`Test64` & `Test65`) = `PASS`
  - Zero `"Transaction"` / `"transaksi"` wording in UI = `PASS`
  - Visible version numbers in UI = `0`
  - Mandatory Copyright (`Copyright (c) Hendrawan CBS 2026. All Rights Reserved.`) = `VERIFIED`
