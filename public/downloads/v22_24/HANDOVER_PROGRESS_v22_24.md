# Handover & Progres Pengembangan — RPA AS/400 Studio (v22.24 Final)

**Dokumen Ringkasan Proyek untuk Melanjutkan Pengembangan di Chat Baru**  
**Copyright (c) Hendrawan CBS 2026. All Rights Reserved.**

---

## 1. Profil & Aturan Wajib Proyek (WAJIB Dibaca di Awal Chat Baru)

| Aspek | Ketentuan Wajib |
|---|---|
| **Nama Aplikasi** | **RPA AS/400 Studio** |
| **Hak Cipta (WAJIB)** | `Copyright (c) Hendrawan CBS 2026. All Rights Reserved.` — WAJIB tetap ada di seluruh file kode, dokumentasi, dan footer UI. |
| **Versi Terakhir** | **`v22.24 Final`** (Teruji **176/176 Unit Test PASS** / 66 Test Classes). Setiap perubahan/rilis baru wajib naikkan nomor versi pada nama ZIP, `README.md`, `CARA_COMPILE_1EXE.txt`, suite unit test, dan laporan hasil uji. |
| **Aturan Versi di UI** | **DILARANG menampilkan nomor versi (`v22.x` / `v23.x`) di antarmuka aplikasi yang terlihat user** (`studio_ui.py` title, sidebar, header, footer, tooltip). Antarmuka harus bersih bergaya aplikasi *enterprise* perbankan. |
| **Aturan Record AS/400 (v22.24)** | Recorder (`scan_screen_form_fields`, `_extract_subfile_row_anchor`, `resolve_field_record_hint`) WAJIB mempertahankan **seluruh karakter label sebelum field** hingga karakter non-spasi terakhir (termasuk `:`, `.`, `=`, `-`, simbol) + auto `occurrence` untuk label kembar & auto-expand jangkar `fill_row:` subfile. |
| **Aturan Studio Settings & Security (v22.24)** | Pengaturan kustom disimpan di `data\studio_settings.json`. Sandi Admin WAJIB menggunakan **PBKDF2-HMAC-SHA256 + salt acak** (tidak pernah plaintext & tidak pernah dikirim ke client), sesi unlock Admin disimpan di memori server + JS memory (bukan `localStorage`), Export JSON WAJIB menghapus semua field rahasia/password, dan Import Snippet WAJIB menolak *path traversal*. |
| **Aturan Istilah SQL** | **DILARANG menggunakan kata "Transaction" / "transaksi"** di antarmuka kartu SQL, dropdown, simulator, maupun portal. Gunakan istilah 100% general: **`Query (SELECT)`**, **`Execute (INSERT / UPDATE / DELETE)`**, dan **`Group Control (Begin / Commit / Rollback)`**. |
| **Aturan UI SQL (KRITIS)** | **DILARANG menaruh setup login / Direct Login / tombol `+ Setup Login` di dalam kartu SQL** — tombol **`+ Setup SQL Login`** WAJIB hanya berada di **`4. Assets → Connections`**, dan modal profil SQL hanya menampilkan **Host / IP** + **Login (Auth Vault)** tanpa pilihan manual driver. |
| **Aturan Keamanan SQL (KRITIS)** | **DILARANG keras memanggil PowerShell / `cmd.exe` / `wscript` / `SysWOW64` / binary blob Base64 / crawling direktori sistem / `OpenProcess` di modul SQL (`rpa_integrations.py`)**. |
| **Target Lingkungan** | Laptop kantor **Windows 100% offline & terkunci AppLocker/EDR**, dijalankan via **Python Embedded 3.14.10** (`python.exe rpa_studio.py`), **PyInstaller `--onedir`**, atau **1-EXE (`RPA_AS400_Studio.exe`)**. |
| **Dependensi Runtime** | **Wajib HANYA `Pillow` + `openpyxl` + Python Standard Library** (tanpa CDN/npm). `pyodbc` bersifat **100% opsional** (*graceful import*). |
| **Backlog Tersimpan** | Ide **Web Picker (Edge CDP Background)** disimpan untuk rilis mendatang (sengaja belum diimplementasikan di `v22.24`). |

---

## 2. Arsitektur & Daftar 11 File Rilis (`RPAHEND_v22.24_Final_Complete.zip`)

| # | Nama File | Peran & Tanggung Jawab |
|---|---|---|
| 1 | `rpa_studio.py` | Web server lokal (`StudioHandler`), **Full-Label Record Disambiguator** (`_extract_subfile_row_anchor`, `resolve_field_record_hint`), **Studio Settings + Per-User-ID Profile Resolver + PBKDF2-HMAC-SHA256 Admin Lock + Portable JSON Export/Import** (`/api/studio_settings*`), manajemen config `configs\`, Live Test API, Connection Profiles API, Screen Picker & Control Terminal worker 5250, Preflight Validator, dan launcher dual-mode (`--engine`). |
| 2 | `rpa_engine_as400.py` | Engine eksekusi utama RPA (`[SETUP]`, `[LOOP]`, `[END]`, `[ON_ERROR]`, `[SUB]`), Dual-Backend PCOMM + IBM ACS, Named SQL Groups + Anti-Lock Auto-Rollback, Excel Vertical Save, `_exec_for_each`, Debug Multi-Breakpoint, Audit Pack `.zip`. *(100% identik SHA-256 dengan v22.23)* |
| 3 | `rpa_table_core.py` | Parser & serializer DSL `.txt`, **`scan_screen_form_fields()` full-label preservation** (menyimpan `label` utuh + `short_label` opsional), `find_flex_matches_in_line()`, AST variable extractor, Lookup Table CSV/Excel, dan Excel COM fallback. |
| 4 | `rpa_integrations.py` | Engine integrasi penuh: SQL DB2 Zero-PowerShell (`pyodbc` / Native `odbc32.dll` / JT400 Java 8–25), `SQL7008` / `WITH NC`, `LIB.OBJ` ↔ `LIB/OBJ`, Named Commit Groups, TCP Send, HTTP Request, MFT / SFTP IFS, Connection Profiles, dan Extract Engine. *(100% identik SHA-256 dengan v22.23)* |
| 5 | `studio_ui.py` | Seluruh HTML/CSS/JS SPA offline (Dark & Light Mode) untuk Tab 1 Run, Tab 2 Visual Designer (termasuk auto-`occurrence` saat Record + tombol `★` simpan `[SUB]` ke Studio Defaults), Tab 3 Monitor, Tab 4 Assets, dan **Tab 5 Studio Settings** (5 sub-tab: `Profiles & Menus`, `Appearance`, `New Config & Subs`, `Snippets & JSON`, `Admin Lock`) + modal **Admin Unlock (`Ctrl+Shift+A`)** + **Preview UI Banner**. |
| 6 | `rpa_mail_owa.py` | Pengirim email otomatis melalui Outlook Web (OWA) berbasis Microsoft Edge session tersimpan. *(100% identik SHA-256 dengan v22.19–v22.23)* |
| 7 | `test_rpa_v22_24_suite.py` | Comprehensive Unit Test Suite (**66 Test Classes, 176 unit test** mencakup seluruh regresi v18–v22.23 + **`Test66`** untuk Full-Label AS/400 Record, `studio_settings.json` Per-User-ID + PBKDF2 Admin Lock, Portable JSON Export/Import Merge/Replace + Path Traversal & Secret-Strip Guards, serta UI Static Gate). |
| 8 | `HASIL_UNIT_TEST_v22_24.txt` | Laporan hasil eksekusi verbatim seluruh **176/176 PASS**. |
| 9 | `README.md` | Dokumentasi lengkap fitur & riwayat pembaruan hingga **v22.24 Final**. |
| 10 | `CARA_COMPILE_1EXE.txt` | Panduan verifikasi unit test, cara jalankan aman via Python Embedded, build `--onedir`, maupun 1-EXE di laptop offline kantor. |
| 11 | `HANDOVER_PROGRESS_v22_24.md` | Dokumen handover & progres ini (siap disalin ke chat baru). |

---

## 3. Quality Gates & Verifikasi Terakhir (v22.24 Final)

- **Unit Test Suite (`test_rpa_v22_24_suite.py`):** **176 / 176 PASS** (`OK`, 0 fail, 0 error dalam `24.532s`).
- **Zero Impact pada Modul Stabil (SHA-256 Verified):** `rpa_engine_as400.py`, `rpa_integrations.py`, dan `rpa_mail_owa.py` **100% identik** dengan `v22.23`.
- **UI Static & Syntax Gate (`studio_ui.py`):**
  - Balanced `<div>` (HTML body) = `691 / 691`
  - Duplicate static DOM IDs = `0`
  - Node.js `node --check` = `exit 0`
  - English `<option>` gate (`Test12`) = `PASS`
  - Mandatory Copyright (`Copyright (c) Hendrawan CBS 2026. All Rights Reserved.`) = `VERIFIED`
