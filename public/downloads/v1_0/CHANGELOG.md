# Changelog — RPA AS/400 Studio

## v1.0.0 — Initial Public Release

Rilis publik perdana **RPA AS/400 Studio** untuk otomatisasi desktop dan integrasi lokal **IBM AS/400 (IBM i)** pada Windows 10/11 (x64).

### Fitur Utama
- **Dual-Backend 5250 Auto-Detect** untuk IBM PCOMM (PC5250) dan IBM i ACS (EHLLAPI).
- **Visual Workflow Designer** dengan 26 aksi inti terpadu, Smart Recorder, Auto-Mark Before/After, dan Universal Variable Autocomplete.
- **AS/400 CL Command (`cl_cmd:`)** dengan penangkapan spool `QPRTJOB` otomatis, parser tabel otomatis, Job Log, dan translasi 10 perintah interaktif `WRK*` ke *batch*.
- **SQL DB2 AS/400 Terintegrasi (`sql_exec:`)** dengan dukungan Query, Modify, Transaction, dan Named SQL Groups.
- **Shared Temp SQLite In-Memory Store & Kartu `Find Data`** untuk pencarian ribuan baris `< 5 ms` tanpa looping + aturan *Extract Data* bawaan.
- **100% Verbatim Fixed-Width Spacing** di `TempDataStore`, `Find Data`, dan tabel UI agar pemotongan posisi (`pos:`) dan rumus angka selalu akurat.
- **Excel-Only AS/400 Page-Break Cleaner** + 6 variabel data bersih setara Excel (`[CL_CLEAN_OUT]`, `[CL_CLEAN_JSON]`, `[CL_CLEAN_ROW_COUNT]`, `[SQL_CLEAN_OUT]`, `[SQL_CLEAN_JSON]`, `[SQL_CLEAN_ROW_COUNT]`) + ekspor `Text (.txt)` dump verbatim.
- **Integrasi Pendukung:** HTTP/REST/SOAP, TCP Socket, MFT/SFTP (*ready-file guard*), dan OWA Mail via Microsoft Edge CDP.
- **Keamanan & Kenyamanan:** DPAPI lokal, Studio Settings per Windows User ID, Admin Force-Lock (`PBKDF2-HMAC-SHA256`), Production Safety Gate, Blocking Play Console Overlay, dan input angka bebas edit seperti teks biasa.
- **GitHub Actions CI/CD:** Pengujian otomatis (206 unit test) dan kompilasi otomatis `RPA_AS400_Studio_v1.0.exe` (`--onefile`) serta `RPA_Studio_App_v1.0_onedir_win64.zip` (`--onedir`) di https://github.com/hendrawanrpl42-coder/rpa-as400-studio.
