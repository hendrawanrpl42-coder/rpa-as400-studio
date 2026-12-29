# RPA AS/400 Studio — Release Notes `v1.0`

**RPA AS/400 Studio v1.0** adalah rilis publik perdana aplikasi otomasi desktop & integrasi lokal (100% offline Windows) untuk **IBM AS/400 (IBM i)** — mendukung **IBM Personal Communications (PCOMM / PC5250)** dan **IBM i Access Client Solutions (IBM ACS)** secara otomatis (**Auto-Detect Dual-Backend**).

**Copyright (c) Hendrawan CBS 2026. All Rights Reserved.**

---

## Ringkasan Kapabilitas v1.0

1. **Dual-Backend 5250 Automation:** Rekaman layar otomatis (*Record*), *Smart Fill* berdasar label lengkap (`fill:`, `fill_smart:`, `fill_row:`, `fill_at:`), baca subfile (`read_subfile:`), navigasi F1–F24, tunggu teks/layar, dan *Auto-Mark Screenshot Before/After*.
2. **AS/400 CL Command (`cl_cmd:`):** Eksekusi perintah CL *non-interactive* tanpa membuka layar 5250 memakai profil koneksi DB2 yang sama, penangkapan spool `QPRTJOB` otomatis beserta Job Log, serta translasi otomatis 10 perintah interaktif `WRK*` (`WRKOBJ`, `WRKLIB`, `WRKUSRPRF`, `WRKOBJPDM`, `WRKMBRPDM`, `WRKLIBPDM`, `WRKJOBD`, `WRKMSGQ`, `WRKDTAARA`, `WRKAUTL`) ke perintah *batch*.
3. **SQL DB2 AS/400 Terintegrasi (`sql_exec:`):** Query, Modify, dan Transaction (`COMMIT`/`ROLLBACK`) via `pyodbc` / `odbc32.dll` / `jt400` dengan pengelompokan *Named SQL Groups*.
4. **Shared Temp SQLite In-Memory Store & `Find Data` Zero-Loop (`find_data:`):** Penyimpanan buffer `:memory:` bersama per sesi Run (`CL_1`, `SQL_1`, dst. atau `Temp Name` kustom) dengan pencarian instan `< 5 ms` + *Built-In Extract Data Rules* (`Single Row` & `All Matched Rows`).
5. **100% Verbatim Fixed-Width Spacing & Variabel Data Bersih Setara Excel:**
   - Spasi dan posisi kolom dijaga 100% utuh pada `CL_1`, `SQL_1`, dan `Find Data` (`white-space: pre`) agar pemotongan posisi (`pos:`) dan rumus angka selalu akurat.
   - Tersedia 6 variabel data bersih setara hasil Excel (`[CL_CLEAN_OUT]`, `[CL_CLEAN_JSON]`, `[CL_CLEAN_ROW_COUNT]`, `[SQL_CLEAN_OUT]`, `[SQL_CLEAN_JSON]`, `[SQL_CLEAN_ROW_COUNT]`) dan opsi `Data View: Raw | Clean` di kartu `Find Data`.
   - **Excel-Only AS/400 Page-Break Cleaner:** Menghapus baris pembatas halaman (`Page 2+`, `\f`, `5770SS1`, super-header, metadata titik `...` seperti `DSPFF`) khusus saat ekspor ke `.xlsx`, sementara ekspor `Text (.txt)` menulis tampilan mentah persis layar AS/400 (`dump:`).
6. **Integrasi Pendukung:** `HTTP / REST / SOAP`, `TCP Socket`, `MFT / SFTP` (dengan *anti-partial ready-file guard*), dan `OWA Mail` via Microsoft Edge CDP.
7. **Keamanan & Kenyamanan Operasional:** Enkripsi kredensial **Windows DPAPI**, **Studio Settings per Windows User ID**, **Admin Force-Lock** (`PBKDF2-HMAC-SHA256`), **Production Safety Gate**, **Blocking Live Play Console Overlay**, dan **input angka 100% bebas edit/hapus seperti teks biasa**.

---

## Cara Menjalankan Cepat

```powershell
# Jalankan langsung via Python
python rpa_studio.py

# Jalankan unit test suite (206 pengujian)
python test_rpa_studio_suite.py
```

Lihat panduan lengkap kompilasi `.exe` di `CARA_COMPILE_1EXE.txt` atau unduh hasil build otomatis di GitHub:

- **Repositori GitHub:** https://github.com/hendrawanrpl42-coder/rpa-as400-studio
- **Releases (`.exe` / `.zip`):** https://github.com/hendrawanrpl42-coder/rpa-as400-studio/releases/latest
- **Actions Build Artifacts:** https://github.com/hendrawanrpl42-coder/rpa-as400-studio/actions/workflows/build-windows-exe.yml
