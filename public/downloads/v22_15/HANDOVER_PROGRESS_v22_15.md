# Handover & Progres Pengembangan — RPA AS/400 Studio (v22.15 Final)

**Dokumen Ringkasan Proyek untuk Melanjutkan Pengembangan di Chat Baru**  
**Copyright (c) Hendrawan CBS 2026. All Rights Reserved.**

---

## 1. Profil & Aturan Wajib Proyek (WAJIB Dibaca di Awal Chat Baru)

| Aspek | Ketentuan Wajib |
|---|---|
| **Nama Aplikasi** | **RPA AS/400 Studio** |
| **Hak Cipta (WAJIB)** | `Copyright (c) Hendrawan CBS 2026. All Rights Reserved.` — WAJIB tetap ada di seluruh file kode, dokumentasi, dan footer UI. |
| **Versi Terakhir** | **`v22.15 Final`** (Teruji **137/137 Unit Test PASS** / 57 Test Classes). Setiap perubahan/rilis baru wajib naikkan nomor versi pada nama ZIP, `README.md`, `CARA_COMPILE_1EXE.txt`, suite unit test, dan laporan hasil uji. |
| **Aturan Versi di UI** | **DILARANG menampilkan nomor versi (`v22.x` / `v23.x`) di antarmuka aplikasi yang terlihat user** (`studio_ui.py` title, sidebar, header, footer, tooltip). Antarmuka harus bersih bergaya aplikasi *enterprise* perbankan. |
| **Target Lingkungan** | Laptop kantor **Windows 100% offline & terkunci AppLocker**, dijalankan dengan **Python Embedded 3.14.10** atau **PyInstaller 1-EXE (`RPA_AS400_Studio.exe`)**. |
| **Dependensi Runtime** | **HANYA `Pillow` + `openpyxl` + Python Standard Library**. Dilarang menambah dependensi pihak ketiga / npm / CDN eksternal di dalam RPA Studio. |
| **Keamanan AppLocker** | Dilarang membuat file sementara `.ps1` atau `.bat` di disk. PowerShell P/Invoke berjalan *in-memory* (`Reflection.Emit`); SFTP berjalan via `sftp.exe` OpenSSH bawaan Windows dengan `SSH_ASKPASS` *in-process* (plus fallback FTPS TLS Python stdlib). |
| **Dual-Backend 5250** | Auto-Detect otomatis antara **IBM Personal Communications (PCOMM / PC5250 COM)** dan **IBM i Access Client Solutions (IBM ACS / EHLLAPI Bridge)**. |
| **Eksekusi Non-5250** | Workflow yang tidak memakai aksi layar 5250 (hanya `TCP Send`, `HTTP Request`, `MFT / SFTP`, `For Each`, logic/file/email) **TIDAK WAJIB** membuka emulator PCOMM / IBM ACS. |
| **Bahasa Komunikasi** | Bahasa Indonesia, ringkas, praktis gaya operasional perbankan / AS400. |

---

## 2. Arsitektur & Daftar 11 File Rilis (`RPAHEND_v22.15_Final_Complete.zip`)

| # | Nama File | Peran & Tanggung Jawab |
|---|---|---|
| 1 | `rpa_studio.py` | Web server lokal (`StudioHandler`), manajemen config `configs\`, Live Test API (`/api/integration/test_step`), Connection Profiles API, Screen Picker & Control Terminal worker 5250, Preflight Validator (termasuk dynamic `for_each` prefix & extract `_N`), Template Excel Generator, Designer Play output preservation + UTF-8 subprocess, launcher dual-mode (`--engine` untuk 1-EXE). |
| 2 | `rpa_engine_as400.py` | Engine eksekusi utama RPA (`[SETUP]`, `[LOOP]`, `[END]`, `[ON_ERROR]`, `[SUB]`), Dual-Backend PCOMM + IBM ACS, Excel Vertical Save + Auto-Shift `Insert Row` (termasuk pergeseran anchor gambar `openpyxl`), `_exec_for_each` (Text Lines & Nested JSON), Subfile Auto-Scroll 2-arah + `After Scroll [SUB]`, Debug Multi-Breakpoint, Audit Pack `.zip`, dan mode mandiri non-5250. |
| 3 | `rpa_table_core.py` | Parser & serializer DSL `.txt` (termasuk `for_each:`, vertical `save:`/`save_img:`/`snap:`/`snap_err:`, `tcp_send:`, `http_req:`, `mft_sftp:`, `fill_row:`, `if`/`while`/`do_while`), fungsi kondisi multi-baris (`any_line_eq`, `all_lines_eq`, `any_line_contains`, `line_count`), AST variable extractor lengkap (`extract`, `for_each`, `lookup`, `raw`, `[END]`), Lookup Table CSV/Excel, dan Excel COM fallback. |
| 4 | `rpa_integrations.py` | Engine integrasi penuh: **TCP Send**, **HTTP Request**, **MFT / SFTP IFS** (`OpenSshSftpTransport` dengan resilient `ls -la` + `ls -1` fallback + real-time trace logs, plus `FtpsTransport`), **Connection Profiles**, dan **Extract Engine** (`pos:` single & multi-row ranges `1-*`/`2-5`, `json:` nested `[*]` + `#lines`, `json_find:` single & `|all`, `xml:` + `#lines`, serta auto-var `[VAR_COUNT]` & `[VAR_1..N]`). |
| 5 | `studio_ui.py` | Seluruh HTML/CSS/JS SPA offline (Dark & Light Mode) untuk Tab 1 Run, Tab 2 Visual Designer (23 Aksi Inti dalam 5 Kelompok, **Universal Auto-Detect Variable Autocomplete `[` / `Ctrl+Space`**, inline `Auto-Vars` live chips di kartu Extract & `For Each`, nested JSON key discovery dari Live Test, `For Each` loop, Excel Vertical Save, Multi-Row `If / Else`, Screen Picker, Record Mode, Debug Workbench, **2D Drag Fixed-Width Text Ruler**, dan **Nested JSON Visual Picker**), Tab 3 Monitor, dan Tab 4 Assets. |
| 6 | `rpa_mail_owa.py` | Pengirim email otomatis melalui Outlook Web (OWA) berbasis Microsoft Edge session tersimpan (tanpa SMTP password). |
| 7 | `test_rpa_v22_15_suite.py` | Comprehensive Unit Test Suite (**57 Test Classes, 137 unit test** mencakup Python engine, integrasi, parser, vertical Excel auto-shift, nested JSON, `for_each`, universal auto-variable autocomplete, dan runtime JS via Node.js). |
| 8 | `HASIL_UNIT_TEST_v22_15.txt` | Laporan hasil eksekusi verbatim seluruh **137/137 PASS**. |
| 9 | `README.md` | Dokumentasi lengkap fitur & riwayat pembaruan hingga **v22.15 Final**. |
| 10 | `CARA_COMPILE_1EXE.txt` | Panduan langkah demi langkah verifikasi unit test dan build PyInstaller 1-EXE (`RPA_AS400_Studio.exe`) di laptop offline kantor. |
| 11 | `HANDOVER_PROGRESS_v22_15.md` | Dokumen handover & progres ini (siap disalin ke chat baru). |

---

## 3. Ringkasan Pembaruan Terkini (v22.15 Final)

1. **Universal Auto-Detect Variable Autocomplete (`studio_ui.py`):**
   - `collectStepProducedVars()` + `getCategorizedVarSuggestions()` + `getVarChoicesForSelect()` disatukan sehingga **semua aksi penghasil variabel** (`Extract Data Rules` single & multi-row `_COUNT`/`_1`, `For Each` fixed/delim/nested JSON keys, `Read Screen`, `Variable`, `Ask`, `Lookup` `gets` + `target`, `Raw`, dan variabel hasil Live Test) otomatis muncul di autocomplete `[` / `Ctrl+Space`, Variable Chips bar, dan Condition Builder (`If / Else` & `While`).
2. **Inline Live `Auto-Vars` Bar di Kartu Extract & `For Each`:**
   - Setiap kartu Extract Data Rules (`tcp_send`/`http_req`/`mft_sftp`) dan `For Each` menampilkan deretan chip `[VAR]` secara real-time saat mengetik (klik untuk langsung sisip/salin) termasuk deteksi key JSON bersarang (`_findJsonScopeForStepJS`).
3. **Smart Ranking, Document-Wide Trigger & Dark/Light Mode Contrast:**
   - Variabel buatan user (`EXTRACT`, `LOOP`, `VAR`, `LIVE`, `EXCEL`) tampil di urutan teratas sebelum variabel sistem (`SYS`), mendukung prefix-match, scroll 30 item, pencegahan kurung ganda `]]`, serta bekerja di Editor maupun Modal.
4. **Python AST & Pre-Flight Sync (`rpa_table_core.py` & `rpa_studio.py`):**
   - `extract_ast_variables()` dan Pre-Flight Mode NONE mengenali penuh seluruh variabel Extract (`_COUNT`/`_N`), `For Each` (fixed `|`, delim, dan dynamic JSON prefix), `lookup.target`, `raw`, dan blok `[END]`.

---

## 4. Quality Gates & Verifikasi Terakhir (v22.15 Final)

- **Unit Test Suite (`test_rpa_v22_15_suite.py`):** **137 / 137 PASS** (`Ran 137 tests in 18.107s`, `OK`, 0 fail, 0 error).
- **UI Static & Syntax Gate (`studio_ui.py`):**
  - Balanced `<div>` = `520 / 520`
  - Unique DOM IDs = `491` (0 duplicate)
  - Node.js `node --check` = `exit 0`
  - English `<option>` gate (`Test12`) = `PASS`
  - Visible version numbers in UI = `0`
  - Mandatory Copyright (`Copyright (c) Hendrawan CBS 2026. All Rights Reserved.`) = `VERIFIED`
