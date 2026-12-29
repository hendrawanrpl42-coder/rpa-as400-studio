# Handover & Progres Pengembangan — RPA AS/400 Studio (v22.14 Final)

**Dokumen Ringkasan Proyek untuk Melanjutkan Pengembangan di Chat Baru**  
**Copyright (c) Hendrawan CBS 2026. All Rights Reserved.**

---

## 1. Profil & Aturan Wajib Proyek (WAJIB Dibaca di Awal Chat Baru)

| Aspek | Ketentuan Wajib |
|---|---|
| **Nama Aplikasi** | **RPA AS/400 Studio** |
| **Hak Cipta (WAJIB)** | `Copyright (c) Hendrawan CBS 2026. All Rights Reserved.` — WAJIB tetap ada di seluruh file kode, dokumentasi, dan footer UI. |
| **Versi Terakhir** | **`v22.14 Final`** (Teruji **133/133 Unit Test PASS** / 56 Test Classes). Setiap perubahan/rilis baru wajib naikkan nomor versi pada nama ZIP, `README.md`, `CARA_COMPILE_1EXE.txt`, suite unit test, dan laporan hasil uji. |
| **Aturan Versi di UI** | **DILARANG menampilkan nomor versi (`v22.x` / `v23.x`) di antarmuka aplikasi yang terlihat user** (`studio_ui.py` title, sidebar, header, footer, tooltip). Antarmuka harus bersih bergaya aplikasi *enterprise* perbankan. |
| **Target Lingkungan** | Laptop kantor **Windows 100% offline & terkunci AppLocker**, dijalankan dengan **Python Embedded 3.14.10** atau **PyInstaller 1-EXE (`RPA_AS400_Studio.exe`)**. |
| **Dependensi Runtime** | **HANYA `Pillow` + `openpyxl` + Python Standard Library**. Dilarang menambah dependensi pihak ketiga / npm / CDN eksternal di dalam RPA Studio. |
| **Keamanan AppLocker** | Dilarang membuat file sementara `.ps1` atau `.bat` di disk. PowerShell P/Invoke berjalan *in-memory* (`Reflection.Emit`); SFTP berjalan via `sftp.exe` OpenSSH bawaan Windows dengan `SSH_ASKPASS` *in-process* (plus fallback FTPS TLS Python stdlib). |
| **Dual-Backend 5250** | Auto-Detect otomatis antara **IBM Personal Communications (PCOMM / PC5250 COM)** dan **IBM i Access Client Solutions (IBM ACS / EHLLAPI Bridge)**. |
| **Eksekusi Non-5250** | Workflow yang tidak memakai aksi layar 5250 (hanya `TCP Send`, `HTTP Request`, `MFT / SFTP`, `For Each`, logic/file/email) **TIDAK WAJIB** membuka emulator PCOMM / IBM ACS. |
| **Bahasa Komunikasi** | Bahasa Indonesia, ringkas, praktis gaya operasional perbankan / AS400. |

---

## 2. Arsitektur & Daftar 11 File Rilis (`RPAHEND_v22.14_Final_Complete.zip`)

| # | Nama File | Peran & Tanggung Jawab |
|---|---|---|
| 1 | `rpa_studio.py` | Web server lokal (`StudioHandler`), manajemen config `configs\`, Live Test API (`/api/integration/test_step`), Connection Profiles API, Screen Picker & Control Terminal worker 5250, Preflight Validator, Template Excel Generator, Designer Play output preservation + UTF-8 subprocess, launcher dual-mode (`--engine` untuk 1-EXE). |
| 2 | `rpa_engine_as400.py` | Engine eksekusi utama RPA (`[SETUP]`, `[LOOP]`, `[END]`, `[ON_ERROR]`, `[SUB]`), Dual-Backend PCOMM + IBM ACS, Excel Vertical Save + Auto-Shift `Insert Row` (termasuk pergeseran anchor gambar `openpyxl`), `_exec_for_each` (Text Lines & Nested JSON), Subfile Auto-Scroll 2-arah + `After Scroll [SUB]`, Debug Multi-Breakpoint, Audit Pack `.zip`, dan mode mandiri non-5250. |
| 3 | `rpa_table_core.py` | Parser & serializer DSL `.txt` (termasuk `for_each:`, vertical `save:`/`save_img:`/`snap:`/`snap_err:`, `tcp_send:`, `http_req:`, `mft_sftp:`, `fill_row:`, `if`/`while`/`do_while`), fungsi kondisi multi-baris (`any_line_eq`, `all_lines_eq`, `any_line_contains`, `line_count`), AST variable extractor, Lookup Table CSV/Excel, dan Excel COM fallback. |
| 4 | `rpa_integrations.py` | Engine integrasi penuh: **TCP Send**, **HTTP Request**, **MFT / SFTP IFS** (`OpenSshSftpTransport` dengan resilient `ls -la` + `ls -1` fallback + real-time trace logs, plus `FtpsTransport`), **Connection Profiles**, dan **Extract Engine** (`pos:` single & multi-row ranges `1-*`/`2-5`, `json:` nested `[*]` + `#lines`, `json_find:` single & `|all`, `xml:` + `#lines`, serta auto-var `[VAR_COUNT]` & `[VAR_1..N]`). |
| 5 | `studio_ui.py` | Seluruh HTML/CSS/JS SPA offline (Dark & Light Mode) untuk Tab 1 Run, Tab 2 Visual Designer (23 Aksi Inti dalam 5 Kelompok, `For Each` loop, Excel Vertical Save options, Multi-Row `If / Else` operators, Screen Picker, Record Mode, Debug Workbench, Visual Extract Builder, **2D Drag Fixed-Width Text Ruler**, dan **Nested JSON Visual Picker**), Tab 3 Monitor, dan Tab 4 Assets. |
| 6 | `rpa_mail_owa.py` | Pengirim email otomatis melalui Outlook Web (OWA) berbasis Microsoft Edge session tersimpan (tanpa SMTP password). |
| 7 | `test_rpa_v22_14_suite.py` | Comprehensive Unit Test Suite (**56 Test Classes, 133 unit test** mencakup Python engine, integrasi, parser, vertical Excel auto-shift, nested JSON, `for_each`, dan runtime JS via Node.js). |
| 8 | `HASIL_UNIT_TEST_v22_14.txt` | Laporan hasil eksekusi verbatim seluruh **133/133 PASS**. |
| 9 | `README.md` | Dokumentasi lengkap fitur & riwayat pembaruan hingga **v22.14 Final**. |
| 10 | `CARA_COMPILE_1EXE.txt` | Panduan langkah demi langkah verifikasi unit test dan build PyInstaller 1-EXE (`RPA_AS400_Studio.exe`) di laptop offline kantor. |
| 11 | `HANDOVER_PROGRESS_v22_14.md` | Dokumen handover & progres ini (siap disalin ke chat baru). |

---

## 3. Ringkasan Pembaruan Terkini (v22.14 Final)

1. **Fix Designer Play (`[SETUP]` / `Save Data`) & UTF-8 Logs:**
   - `build_debug_runner_config` mempertahankan `output_path` & `output_sheet` walau `source_path` terisi; `_init_output_only_workbook()` membuka file `.xlsx` eksisting tanpa menghapus data lama; subprocess menjalankan `PYTHONUTF8=1` & `reconfigure(encoding="utf-8")`.
2. **Excel Vertical Save & Auto-Shift `Insert Row` Anti-Timpa:**
   - `save:`, `save_img:`, `snap:`, `snap_err:` mendukung `vertical=yes`, `split_lines=yes`, `sheet=` (statis atau dinamis `[ACCOUNT]`), `caption_col=`, dan `caption=`.
   - Saat Excel `[LOOP]` menulis multi-row vertical di sheet sumber yang sama, engine menyisipkan baris + menggeser anchor gambar `openpyxl`, tinggi baris, dan referensi baris akun berikutnya secara otomatis.
3. **Multi-Row Fixed-Width Extract & Nested JSON Arrays:**
   - `pos:1-*,5,2`, `pos:2-5,5,2`, `pos:2-*,5,2` (user bebas menentukan baris awal/akhir tanpa kunci header/footer).
   - `json:customers[*].accounts[*].status#lines`, `json_find:customers[*].accounts[*]|status|eq|GG|no|all`, dan `xml:Tag#lines`.
   - Operator `If / Else`: `any_line_eq`, `all_lines_eq`, `any_line_contains`, dan `line_count`.
4. **`For Each` Loop (`for_each:`) + 2D Ruler & Nested JSON Picker:**
   - Loop teks multi-baris (`start`/`end`/`skip_empty`/`split=fixed|delim`) maupun JSON array bersarang (`prefix=CUST` → `prefix=ACC`).
   - Fixed-Width Text Ruler mendukung **2D mouse drag** lintas baris & kolom + centang `To Last Line (*)`; Visual JSON Picker mendukung array bersarang (`[*]`) dengan `+ All Lines` & `All Matches (Vertical)`.

---

## 4. Quality Gates & Verifikasi Terakhir (v22.14 Final)

- **Unit Test Suite (`test_rpa_v22_14_suite.py`):** **133 / 133 PASS** (`Ran 133 tests`, `OK`, 0 fail, 0 error).
- **UI Static & Syntax Gate (`studio_ui.py`):**
  - Balanced `<div>` = `1020 / 1020`
  - Unique DOM IDs = `524` (0 duplicate)
  - Node.js `node --check` = `exit 0`
  - English `<option>` gate (`Test12`) = `PASS`
  - Visible version numbers in UI = `0`
  - Mandatory Copyright (`Copyright (c) Hendrawan CBS 2026. All Rights Reserved.`) = `VERIFIED`
