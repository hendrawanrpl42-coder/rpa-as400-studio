# Handover & Progres Pengembangan — RPA AS/400 Studio (v22.17 Final)

**Dokumen Ringkasan Proyek untuk Melanjutkan Pengembangan di Chat Baru**  
**Copyright (c) Hendrawan CBS 2026. All Rights Reserved.**

---

## 1. Profil & Aturan Wajib Proyek (WAJIB Dibaca di Awal Chat Baru)

| Aspek | Ketentuan Wajib |
|---|---|
| **Nama Aplikasi** | **RPA AS/400 Studio** |
| **Hak Cipta (WAJIB)** | `Copyright (c) Hendrawan CBS 2026. All Rights Reserved.` — WAJIB tetap ada di seluruh file kode, dokumentasi, dan footer UI. |
| **Versi Terakhir** | **`v22.17 Final`** (Teruji **146/146 Unit Test PASS** / 59 Test Classes). Setiap perubahan/rilis baru wajib naikkan nomor versi pada nama ZIP, `README.md`, `CARA_COMPILE_1EXE.txt`, suite unit test, dan laporan hasil uji. |
| **Aturan Versi di UI** | **DILARANG menampilkan nomor versi (`v22.x` / `v23.x`) di antarmuka aplikasi yang terlihat user** (`studio_ui.py` title, sidebar, header, footer, tooltip). Antarmuka harus bersih bergaya aplikasi *enterprise* perbankan. |
| **Target Lingkungan** | Laptop kantor **Windows 100% offline & terkunci AppLocker**, dijalankan dengan **Python Embedded 3.14.10** atau **PyInstaller 1-EXE (`RPA_AS400_Studio.exe`)**. |
| **Dependensi Runtime** | **HANYA `Pillow` + `openpyxl` + Python Standard Library**. Dilarang menambah dependensi pihak ketiga / npm / CDN eksternal di dalam RPA Studio. |
| **Keamanan AppLocker** | Dilarang membuat file sementara `.ps1` atau `.bat` di disk. PowerShell P/Invoke berjalan *in-memory* (`Reflection.Emit`); SFTP berjalan via `sftp.exe` OpenSSH bawaan Windows dengan `SSH_ASKPASS` *in-process* (plus fallback FTPS TLS Python stdlib). |
| **Dual-Backend 5250** | Auto-Detect otomatis antara **IBM Personal Communications (PCOMM / PC5250 COM)** dan **IBM i Access Client Solutions (IBM ACS / EHLLAPI Bridge)**. |
| **Eksekusi Non-5250** | Workflow yang tidak memakai aksi layar 5250 (hanya `TCP Send`, `HTTP Request`, `MFT / SFTP`, `For Each`, logic/file/email) **TIDAK WAJIB** membuka emulator PCOMM / IBM ACS. |
| **Bahasa Komunikasi** | Bahasa Indonesia, ringkas, praktis gaya operasional perbankan / AS400. |

---

## 2. Arsitektur & Daftar 11 File Rilis (`RPAHEND_v22.17_Final_Complete.zip`)

| # | Nama File | Peran & Tanggung Jawab |
|---|---|---|
| 1 | `rpa_studio.py` | Web server lokal (`StudioHandler`), manajemen config `configs\`, Live Test API (`/api/integration/test_step`), Connection Profiles API, Screen Picker & Control Terminal worker 5250, Preflight Validator, Template Excel Generator, Designer Play output preservation + UTF-8 subprocess, launcher dual-mode (`--engine` untuk 1-EXE). |
| 2 | `rpa_engine_as400.py` | Engine eksekusi utama RPA (`[SETUP]`, `[LOOP]`, `[END]`, `[ON_ERROR]`, `[SUB]`), Dual-Backend PCOMM + IBM ACS, Excel Vertical Save + Auto-Shift `Insert Row`, `_exec_for_each` (Text Lines & Nested JSON), pencatatan kedua file unduhan MFT (`MFT_READY_PATH` + `MFT_OUT_FILE`) ke `artifacts`, Subfile Auto-Scroll 2-arah + `After Scroll [SUB]`, Debug Multi-Breakpoint, Audit Pack `.zip`, dan mode mandiri non-5250. |
| 3 | `rpa_table_core.py` | Parser & serializer DSL `.txt` (termasuk `mft_sftp:` dengan `ready_pattern`, `ready_cleanup` default `same`, `stable_sec`, `allow_empty`, `for_each:`, vertical `save:`/`save_img:`/`snap:`/`snap_err:`, `tcp_send:`, `http_req:`, `fill_row:`, `if`/`while`/`do_while`), kondisi multi-baris, AST variable extractor lengkap (`MFT_READY_FILE`, `MFT_READY_PATH`, `extract`, `for_each`, `lookup`, `raw`, `[END]`), Lookup Table CSV/Excel, dan Excel COM fallback. |
| 4 | `rpa_integrations.py` | Engine integrasi penuh: **TCP Send**, **HTTP Request**, **MFT / SFTP IFS** (`OpenSshSftpTransport` dengan **Anchor-First Dual Download**: unduh anchor `xyzO*` 1st → unduh output `xyz*` 2nd + `[MFT_READY_FILE]`/`[MFT_READY_PATH]`, **IFS Cleanup `same`/`keep`/`delete`/`move`**, **Strict Anti-Partial Stability Wait**, **0-Byte & Temp-File Guard**, **`wait_timeout=0`**, resilient `ls -la` + `ls -1` fallback + real-time trace logs, plus `FtpsTransport`), **Connection Profiles**, dan **Extract Engine**. |
| 5 | `studio_ui.py` | Seluruh HTML/CSS/JS SPA offline (Dark & Light Mode) untuk Tab 1 Run, Tab 2 Visual Designer (23 Aksi Inti dalam 5 Kelompok, kartu MFT dengan toggle dinamis **`Use Anchor / Ready File (Optional)`** khusus mode download & tersembunyi by default agar tidak sesak, **Universal Auto-Detect Variable Autocomplete `[` / `Ctrl+Space`**, inline `Auto-Vars` live chips, nested JSON key discovery, `For Each` loop, Excel Vertical Save, Multi-Row `If / Else`, Screen Picker, Record Mode, Debug Workbench, **2D Drag Fixed-Width Text Ruler**, dan **Nested JSON Visual Picker**), Tab 3 Monitor, dan Tab 4 Assets. |
| 6 | `rpa_mail_owa.py` | Pengirim email otomatis melalui Outlook Web (OWA) berbasis Microsoft Edge session tersimpan (tanpa SMTP password). |
| 7 | `test_rpa_v22_17_suite.py` | Comprehensive Unit Test Suite (**59 Test Classes, 146 unit test** mencakup Python engine, integrasi, MFT anchor-first dual download & IFS cleanup matrix, dynamic download-only card toggle, anti-partial guard, parser, vertical Excel auto-shift, nested JSON, `for_each`, universal auto-variable autocomplete, dan runtime JS via Node.js). |
| 8 | `HASIL_UNIT_TEST_v22_17.txt` | Laporan hasil eksekusi verbatim seluruh **146/146 PASS**. |
| 9 | `README.md` | Dokumentasi lengkap fitur & riwayat pembaruan hingga **v22.17 Final**. |
| 10 | `CARA_COMPILE_1EXE.txt` | Panduan langkah demi langkah verifikasi unit test dan build PyInstaller 1-EXE (`RPA_AS400_Studio.exe`) di laptop offline kantor. |
| 11 | `HANDOVER_PROGRESS_v22_17.md` | Dokumen handover & progres ini (siap disalin ke chat baru). |

---

## 3. Ringkasan Pembaruan Terkini (v22.17 Final)

1. **MFT Anchor-First Dual Download (Unduh Anchor Duluan, Lalu File Aslinya):**
   - Ketika file anchor (misal `xyzO*`) muncul di folder IFS, engine kini **mengunduh file anchor terlebih dahulu** ke `Local Output Folder` (mengisi `[MFT_READY_FILE]` dan `[MFT_READY_PATH]`), lalu **mengunduh file output aslinya** (`xyz*` → `[MFT_OUT_NAME]`, `[MFT_OUT_FILE]`, `[MFT_CONTENT]`).
   - Kedua file terunduh utuh ke lokal dan tercatat di `artifacts` (Audit Pack / `@ARTIFACTS`), sementara pola anchor tetap otomatis dikecualikan dari `wait_pattern` bila berada di folder yang sama agar tidak pernah tertukar.
2. **Kartu `MFT / SFTP` Dinamis & Tidak Penuh Sesak (Khusus Mode Download):**
   - Kotak pengaturan anchor kini **tersembunyi secara default** di balik 1 baris centang ringkas **`Use Anchor / Ready File (Optional)`**, dan **hanya muncul di mode download** (`Send & Wait` dan `Wait & Download`, tidak pernah muncul di `Upload Only`).
   - Kolom `Stable Size Wait (s)` dipindahkan ke `Advanced Options` sehingga tampilan kartu default tetap sangat bersih dan lega.
3. **Kontrol Hapus / Simpan / Pindah di IFS (`After Download` + `Anchor Action on IFS`):**
   - Default `Anchor Action on IFS` kini **`Same as Output (Keep / Delete / Move)`** sehingga jika `After Download (IFS)` dipilih `Delete from IFS` (atau `Keep on IFS` / `Move to Archive Dir`), kedua file (anchor & output) otomatis mengikuti aturan yang sama — namun tetap bisa diatur terpisah (`Keep` / `Delete` / `Move`) per file bila diperlukan.

---

## 4. Quality Gates & Verifikasi Terakhir (v22.17 Final)

- **Unit Test Suite (`test_rpa_v22_17_suite.py`):** **146 / 146 PASS** (`Ran 146 tests in 23.428s`, `OK`, 0 fail, 0 error).
- **UI Static & Syntax Gate (`studio_ui.py`):**
  - Balanced `<div>` = `520 / 520`
  - Unique DOM IDs = `491` (0 duplicate)
  - Node.js `node --check` = `exit 0`
  - English `<option>` gate (`Test12`) = `PASS`
  - Visible version numbers in UI = `0`
  - Mandatory Copyright (`Copyright (c) Hendrawan CBS 2026. All Rights Reserved.`) = `VERIFIED`
