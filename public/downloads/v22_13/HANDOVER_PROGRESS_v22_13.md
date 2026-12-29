# Handover & Progres Pengembangan — RPA AS/400 Studio (v22.13 Final)

**Dokumen Ringkasan Proyek untuk Melanjutkan Pengembangan di Chat Baru**  
**Copyright (c) Hendrawan CBS 2026. All Rights Reserved.**

---

## 1. Profil & Aturan Wajib Proyek

| Aspek | Ketentuan Wajib |
|---|---|
| **Nama Aplikasi** | **RPA AS/400 Studio** |
| **Hak Cipta (WAJIB)** | `Copyright (c) Hendrawan CBS 2026. All Rights Reserved.` — WAJIB tetap ada di seluruh file kode, dokumentasi, dan footer UI. |
| **Versi Terakhir** | **`v22.13 Final`** (Teruji **127/127 Unit Test PASS**, 55 Test Classes: `Test01`–`Test55`). |
| **Aturan Versi di UI** | **DILARANG menampilkan nomor versi (`v22.x` / `v23.x`) di antarmuka aplikasi yang terlihat user** (title, sidebar, header, footer, tooltip). |
| **Target Lingkungan** | Laptop kantor **Windows 100% offline & terkunci AppLocker**, dijalankan dengan **Python Embedded 3.14.10** atau **PyInstaller 1-EXE (`RPA_AS400_Studio.exe`)**. |
| **Dependensi Runtime** | **HANYA `Pillow` + `openpyxl` + Python Standard Library**. |
| **Keamanan AppLocker** | Dilarang membuat file sementara `.ps1` atau `.bat` di disk. PowerShell P/Invoke berjalan *in-memory* (`Reflection.Emit`); SFTP berjalan via `sftp.exe` OpenSSH bawaan Windows dengan `SSH_ASKPASS` *in-process* (plus fallback FTPS TLS Python stdlib). |
| **Dual-Backend 5250** | Auto-Detect otomatis antara **IBM Personal Communications (PCOMM / PC5250 COM)** dan **IBM i Access Client Solutions (IBM ACS / EHLLAPI Bridge)**. |
| **Eksekusi Non-5250** | Workflow tanpa aksi layar 5250 (`workflow_requires_5250`) berjalan mandiri tanpa membuka emulator PCOMM / IBM ACS. |

---

## 2. Daftar 11 File Rilis (`RPAHEND_v22.13_Final_Complete.zip`)

1. `rpa_studio.py` — Local HTTP server (`StudioHandler`), manajemen `configs\`, `/api/integration/test_step` (dengan `logs`), Connection Profiles API, Screen Picker & Control Terminal, Preflight Validator, Template Excel Generator, dual-mode launcher `--engine`.
2. `rpa_engine_as400.py` — Engine eksekusi utama RPA, Dual-Backend PCOMM + IBM ACS, Subfile Auto-Scroll 2-arah + `After Scroll [SUB]`, Auto-Mark `Before & After`, Debug Multi-Breakpoint & Watch Vars, Audit Pack `.zip`, dan eksekusi mandiri non-5250.
3. `rpa_table_core.py` — Parser & serializer DSL `.txt`, AST variable extractor, Lookup Table CSV/Excel, Excel COM fallback, dan deteksi gambar tertanam.
4. `rpa_integrations.py` — TCP Send, HTTP Request, MFT/SFTP IFS (`OpenSshSftpTransport` dengan resilient `_parse_ls_la_entries` + fallback `_parse_ls_1_entries` + `last_raw_ls_sample` + real-time step logs, plus `FtpsTransport` + `NLST` fallback), Connection Profiles, dan Extract Engine.
5. `studio_ui.py` — SPA offline (Light & Dark Mode) dengan 23 Aksi Inti dalam 5 Kelompok, Visual Extract Builder anti-hilang/anti-clipping, Text Ruler 10.000+ karakter, panel `Execution Trace / Activity Log`, Debug Variable Inspector dengan live filter & click-to-copy, serta perbaikan kontras Light Mode menyeluruh.
6. `rpa_mail_owa.py` — Pengirim email otomatis via Outlook Web (OWA) berbasis Microsoft Edge CDP (tanpa library eksternal).
7. `test_rpa_v22_13_suite.py` — Suite pengujian otomatis penuh (**55 Test Classes, 127 unit test** Python + Node.js).
8. `HASIL_UNIT_TEST_v22_13.txt` — Laporan hasil eksekusi verbatim **127/127 PASS**.
9. `README.md` — Dokumentasi lengkap fitur & riwayat rilis hingga `v22.13 Final`.
10. `CARA_COMPILE_1EXE.txt` — Panduan verifikasi unit test & build PyInstaller 1-EXE (`RPA_AS400_Studio.exe`).
11. `HANDOVER_PROGRESS_v22_13.md` — Dokumen handover ini.

---

## 3. Ringkasan 5 Perbaikan Inti v22.13 Final

1. **Resilient SFTP/FTPS Directory Listing (`_parse_ls_la_entries` + `_parse_ls_1_entries`):** mendukung ACL 10/11-karakter, nama grup berspasi, tanggal ISO & day-first, DOS FTP LIST, symlink, pembersihan ANSI, fallback otomatis `ls -1` / `NLST`, dan penyimpanan `last_raw_ls_sample`.
2. **Real-Time MFT Progress Trace & Live Test Panel:** `execute_mft_sftp` menghasilkan `logs` langkah-demi-langkah, diteruskan oleh `/api/integration/test_step`, dan ditampilkan di panel `Execution Trace / Activity Log` pada `#integ-test-modal`.
3. **Light Mode Visibility Fix & Debug Variable Inspector:** penggantian warna hardcoded dark-only dengan CSS theme tokens di Debug Variable Inspector dan 6+ panel lainnya, plus fitur filter live, klik-untuk-salin `[VAR]`, dan label `(kosong)`.
4. **Extract Data Rules Fix:** `serializeExtractRulesList` menjaga baris kosong saat ganti mode, auto-isi contoh default saat ganti dropdown, serta CSS grid `.ex-rule-params` anti-clipping (2 baris `repeat(3, minmax(0, 1fr))` untuk `JSON Array Find Where`).
5. **MFT Card Conditional Extract Panel:** `Extract Data Rules` otomatis disembunyikan saat `Transfer Mode = Upload Only` atau `Read Output As = Download File Only`.
