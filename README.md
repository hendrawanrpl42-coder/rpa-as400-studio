# RPA AS/400 Studio (`v22.31 Final`)

Aplikasi otomasi desktop **100% lokal & offline untuk Windows** guna mempercepat pekerjaan operasional dan IT pada **IBM AS/400 (IBM i)** — mendukung **IBM Personal Communications (PCOMM / PC5250)** dan **IBM i Access Client Solutions (IBM ACS)** secara otomatis (**Auto-Detect Dual-Backend**), dilengkapi **SQL DB2**, **AS/400 CL Command**, **Spool Auto-Table**, **Find Data Zero-Loop (Shared Temp SQLite In-Memory)**, **HTTP/TCP/MFT**, **OWA Email**, serta **Auto-Build Windows `.exe` via GitHub Actions**.

- **Versi Aplikasi Utama:** `v22.31 Final` (`public/downloads/v22_31/`)
- **Status Pengujian:** `206 / 206` Unit Test **PASS** (`Test01`–`Test73`, 0 gagal, 0 error)
- **Target Lingkungan:** Windows 10/11 (x64), 100% Offline, **Zero-PowerShell** pada modul integrasi
- **Build Otomatis GitHub:** `.github/workflows/build-windows-exe.yml` (menghasilkan `RPA_AS400_Studio.exe` & `RPA_Studio_App_onedir_win64.zip`)

> **Copyright (c) Hendrawan CBS 2026. All Rights Reserved.**

---

## 1. Keperluan (Mengapa Aplikasi Ini Dibuat)

Pekerjaan harian tim operasional maupun IT perbankan/enterprise di lingkungan AS/400 sering menghadapi masalah berikut:

1. **Input massal berulang di layar hijau (5250)** dari file Excel puluhan hingga ribuan baris yang memakan waktu dan rawan salah ketik.
2. **Eksekusi perintah CL & penarikan spool (`DSPOBJD`, `WRKACTJOB`, `WRKOBJLCK`, `DSPFF`, dll.)** yang sulit diolah karena outputnya berformat laporan teks panjang dengan pembatas halaman (`Page 1`, `Page 2`, `5770SS1`, `\f`).
3. **Keterbatasan pencarian baris tertentu di hasil output panjang** — sebelumnya harus membuat *loop* manual satu per satu hanya untuk menemukan 1 baris lalu memotong posisinya.
4. **Laptop kantor terkunci (EDR/AppLocker)** sehingga sulit menginstal alat tambahan atau menjalankan skrip PowerShell eksternal.
5. **Kebutuhan bukti kerja & audit** berupa tangkapan layar *Before/After* yang rapi, ringkasan eksekusi, dan log terstruktur.

**RPA AS/400 Studio** hadir sebagai satu aplikasi portabel lokal yang menyatukan seluruh kebutuhan tersebut ke dalam **Visual Workflow Designer** yang mudah dipakai tanpa harus menulis kode.

---

## 2. Manfaat Utama

| Aspek | Manfaat Langsung |
| :--- | :--- |
| **Efisiensi Waktu** | Mengubah input manual ratusan baris menjadi eksekusi otomatis terukur dengan **Multi-Job paralel** dan **Scheduler**. |
| **Akurasi Data Tinggi** | Spasi *fixed-width* di `TempDataStore` & `Find Data` dijaga **100% verbatim** agar pemotongan posisi (`pos:`) dan rumus angka tidak pernah bergeser. |
| **Hasil Excel Langsung Bersih** | **Excel-Only AS/400 Page-Break Cleaner** otomatis membuang kop berulang & pembatas halaman (`Page 2+`, `\f`, `5770SS1`, metadata titik `...`) khusus pada ekspor `.xlsx` tanpa merusak data mentah. |
| **Cari Data Tanpa Looping** | Kartu **`Find Data`** mencari ribuan baris dalam hitungan milidetik (`< 5 ms`) lewat SQLite `:memory:` internal sekaligus memotong kolom sesuai aturan *Extract Data*. |
| **Aman untuk Laptop Kantor** | Berjalan **100% lokal (`127.0.0.1`)**, tanpa koneksi cloud, tanpa PowerShell pada integrasi, serta kredensial dienkripsi dengan **Windows DPAPI**. |
| **Siap Pakai Tanpa Setup Rumit** | GitHub Actions otomatis menguji dan mengompilasi kode menjadi file **`RPA_AS400_Studio.exe`** dan bundle folder **`RPA_Studio_App`** siap unduh. |

---

## 3. Fitur Utama (`v22.31 Final` — 26 Aksi Inti)

1. **Dual-Backend 5250 Auto-Detect (PCOMM COM + IBM ACS EHLLAPI)**
   - Rekaman layar (*Record*), *Smart Fill* berdasar label lengkap (`fill:`, `fill_smart:`, `fill_row:`, `fill_at:`), baca subfile (`read_subfile:`), navigasi F1–F24, tunggu layar/teks, dan *Auto-Mark Screenshot Before/After*.
2. **AS/400 CL Command (`cl_cmd:`) & Penangkapan Spool `QPRTJOB`**
   - Jalankan perintah CL *non-interactive* tanpa membuka layar 5250 menggunakan profil koneksi DB2 yang sama.
   - Otomatis menangkap spool milik job `QZDASOINIT`/`QPRTJOB` beserta Job Log, otomatis menerjemahkan perintah interaktif populer (`WRKOBJ`, `WRKLIB`, `WRKUSRPRF`, `WRKOBJPDM`, `WRKMBRPDM`, `WRKLIBPDM`, `WRKJOBD`, `WRKMSGQ`, `WRKDTAARA`, `WRKAUTL`) ke mode *batch*.
3. **SQL DB2 AS/400 Zero-PowerShell (`sql_exec:`)**
   - Query, Modify (`INSERT`/`UPDATE`/`DELETE`), dan Transaction (`COMMIT`/`ROLLBACK`) menggunakan `pyodbc` / `odbc32.dll` atau driver `jt400` dengan pengelompokan *Named SQL Groups*.
4. **Shared Temp SQLite In-Memory Store & Kartu `Find Data` (`find_data:`)**
   - Satu penyimpanan sementara `:memory:` bersama per sesi Run (otomatis terurut `CL_1`, `SQL_1`, `HTTP_1`, `TCP_1`, `MFT_1` atau nama kustom `Temp Name`) dengan opsi simpan ke file `.db`.
   - Pencarian cepat (`Contains`, `Exact`, `Starts/Ends With`, `Regex`, `Column Equals/Contains`) tanpa looping + **Built-In Extract Data Rules** untuk *single row* maupun *all matched rows*.
   - **Data View: `Raw (Exact Text)` | `Clean (No Page Breaks)`** dan **6 variabel data bersih setara Excel**: `[CL_CLEAN_OUT]`, `[CL_CLEAN_JSON]`, `[CL_CLEAN_ROW_COUNT]`, `[SQL_CLEAN_OUT]`, `[SQL_CLEAN_JSON]`, `[SQL_CLEAN_ROW_COUNT]`.
5. **Export Presisi & Pembatas Halaman Bersih**
   - **Text (`.txt`) Verbatim Dump:** Menulis isi layar/spool AS/400 persis apa adanya tanpa menyisipkan tanda `|` atau `,`.
   - **Excel (`.xlsx`) Bersih Otomatis:** Menghapus baris ganti halaman/kop berulang (termasuk metadata bertitik tanpa titik dua seperti `DSPFF`) dengan toggle **`Clean AS/400 Page Breaks (Excel only)`**.
   - Mendukung pula **CSV (`.csv`)**, **JSON (`.json`)**, **Vertical Excel Multi-Row Save**, dan **Audit Pack** lengkap.
6. **Integrasi Pendukung & Pengalaman Pengguna**
   - **HTTP / REST / SOAP**, **TCP Socket**, **MFT / SFTP** (dengan *anti-partial ready-file guard*), dan **OWA Email** (via Microsoft Edge CDP dengan isolasi profil).
   - **Blocking Live Play Console Overlay** (mencegah klik ganda saat proses berjalan, lengkap dengan timer & tombol Stop/Cancel).
   - **Zero-Spinner Numeric Text Inputs:** Seluruh input angka bebas diedit & dihapus sampai digit pertama layaknya kolom teks biasa, tetap dengan validasi angka otomatis.
   - **Studio Settings per Windows User ID**, **Admin Force-Lock** (PBKDF2-HMAC-SHA256), **Production Safety Gate**, **Pre-Flight Check**, dan **Universal Variable Autocomplete**.

---

## 4. Kebutuhan Sistem (System Requirements)

- **Sistem Operasi:** Windows 10 / Windows 11 (64-bit)
- **Browser Desktop:** Microsoft Edge atau Google Chrome (otomatis dibuka sebagai jendela aplikasi lokal)
- **Untuk Otomasi 5250 *(opsional, sesuai kebutuhan)*:** IBM Personal Communications (PCOMM) atau IBM i Access Client Solutions (IBM ACS)
- **Untuk Koneksi SQL DB2 / CL Command *(opsional, sesuai kebutuhan)*:** Driver ODBC IBM i Access / `pyodbc` atau JAR `jt400`
- **Jika menjalankan langsung dari Source Python:** Python 3.11–3.14 (disarankan Python Embedded `3.14.10` pada laptop kantor terkunci) + paket di `requirements.txt`

---

## 5. Cara Install & Menjalankan (Pilih Salah Satu)

### Opsi A — Unduh `.exe` Otomatis dari GitHub *(Paling Praktis, Tanpa Install Python)*

1. Buka tab **Releases** (untuk versi resmi ber-tag `v*`) atau tab **Actions** → pilih run **Build Windows EXE (RPA AS/400 Studio)** terbaru → bagian **Artifacts** → unduh **`RPA-AS400-Studio-v22.31-Windows-x64`**.
2. Di dalamnya tersedia 2 pilihan eksekusi:
   - **`RPA_Studio_App_onedir_win64.zip`** *(Paling disarankan untuk laptop kantor)*: Ekstrak seluruh isi ZIP ke folder kerja (mis. `D:\Kerjaan\RPA_Studio_App`), lalu jalankan **`RPA_Studio_App.exe`**. Mode `--onedir` tidak mengekstrak file sementara ke `%TEMP%\_MEI*` sehingga jauh lebih jarang terkena *false positive* antivirus/EDR.
   - **`RPA_AS400_Studio.exe`**: File tunggal *standalone* (`--onefile --noconsole`) — langsung klik 2x untuk menjalankan.
3. Cocokkan hash file bila diperlukan dengan **`SHA256SUMS.txt`**.

### Opsi B — Jalankan Langsung via Python *(Paling Aman dari Blokir EDR/AppLocker)*

Jika laptop kantor memblokir file `.exe` buatan PyInstaller:

1. Unduh/clone repositori ini (atau ekstrak `RPAHEND_v22.31_Final_Complete.zip`).
2. Pasang dependency *(opsional, wajib jika memakai fitur Excel/Screenshot/ODBC)*:
   ```powershell
   pip install -r requirements.txt
   ```
3. Klik dua kali **`run_studio.bat`**, atau jalankan lewat terminal PowerShell:
   ```powershell
   python public\downloads\v22_31\rpa_studio.py
   ```
   *(Untuk Python Embedded: `& "C:\path\ke\python.exe" public\downloads\v22_31\rpa_studio.py`.)*

### Opsi C — Compile `.exe` Sendiri di Komputer Windows

1. Pastikan Python 3.11+ sudah terpasang.
2. Klik dua kali **`build_exe.bat`** di root repositori.
3. Hasil kompilasi otomatis tersedia di:
   - `dist\RPA_Studio_App\RPA_Studio_App.exe` (mode folder, anti-EDR)
   - `dist\RPA_AS400_Studio.exe` (mode 1 file EXE)

---

## 6. Cara Pakai (Panduan Cepat)

1. **Buka Aplikasi:** Jalankan `RPA_AS400_Studio.exe` (atau `run_studio.bat`). Aplikasi akan menjalankan server lokal di `http://127.0.0.1:8765` (atau port kosong berikutnya) dan otomatis membuka jendela desktop Studio.
2. **Atur Koneksi (`Assets → Connections`):**
   - Daftarkan koneksi **SQL DB2 / CL Command**, **HTTP / TCP**, **MFT / SFTP**, atau profil **OWA Mail** sesuai kebutuhan (password disimpan terenkripsi dengan DPAPI lokal Windows).
3. **Buat / Pilih Workflow (`Designer`):**
   - Buat konfigurasi baru atau buka file `.cfg`.
   - Tambahkan kartu langkah (mis. `Fill`, `Wait`, `AS/400 CL Command`, `SQL (DB2)`, `Find Data`, `IF / ELSE`, `Export`, `Send Mail`).
   - Klik tombol **Record** untuk merekam input layar 5250 secara otomatis, atau gunakan **Visual Pick & Extract** untuk memilih bagian teks/sel yang ingin disimpan ke variabel.
4. **Uji Langkah Satuan (`Play / Test & Pick`):**
   - Gunakan tombol **Play** pada tiap kartu untuk memeriksa respons langsung tanpa menjalankan seluruh alur.
   - Pada kartu `Find Data`, pilih **`Data Source`** dari dropdown otomatis (`CL_1`, `SQL_1`, atau `Temp Name` kustom), pilih **`Data View`** (`Raw` atau `Clean`), lalu uji aturan potong datanya.
5. **Jalankan Workflow (`Run` / `Multi-Job` / `Scheduler`):**
   - Pilih sumber data (mis. file Excel), tentukan folder output/bukti, lalu klik **Run**.
   - Bila koneksi mengarah ke environment bertanda **Production**, dialog konfirmasi keamanan (**Production Safety Gate**) akan muncul terlebih dahulu.
   - Setelah selesai, unduh/buka hasil `.xlsx`, `.txt` dump verbatim, `.csv`, `.json`, ringkasan, maupun **Audit Pack**.
6. **Kunci Pengaturan (`Studio Settings`):**
   - Atur default konfigurasi baru & daftar **Admin Users** per Windows User ID. Bila ingin mengunci menu admin segera, buat sandi admin lalu klik **Lock Session Now** (atau tekan `Ctrl+Shift+A` untuk membuka kembali).

> **Tip Mode CLI / Headless:** Aplikasi juga mendukung eksekusi mesin langsung melalui `RPA_AS400_Studio.exe --engine path\ke\config.cfg`.

---

## 7. Compile Otomatis `.exe` di GitHub Actions

Repositori ini sudah dilengkapi workflow **`.github/workflows/build-windows-exe.yml`** yang berjalan di runner **`windows-latest`**:

- **Otomatis setiap `git push` ke `main`/`master`:** Menjalankan seluruh **206 unit test** (Python 3.12 + Node.js 22 untuk `node --check`), mengompilasi **`RPA_AS400_Studio.exe`** (`--onefile`) dan **`RPA_Studio_App_onedir_win64.zip`** (`--onedir`), membuat **`SHA256SUMS.txt`**, lalu mengunggah semua berkas ke **Actions → Artifacts**.
- **Jalankan Manual Kapan Saja:** Buka tab **Actions** → pilih **`Build Windows EXE (RPA AS/400 Studio)`** → klik **`Run workflow`**.
- **Buat GitHub Release Otomatis:** Dorong *tag* versi baru dari terminal:
  ```bash
  git tag v22.31.0
  git push origin v22.31.0
  ```
  GitHub Actions otomatis membuat halaman **Releases** baru lengkap dengan lampiran `RPA_AS400_Studio.exe`, `RPA_Studio_App_onedir_win64.zip`, `RPAHEND_v22.31_Final_Complete.zip`, `HASIL_UNIT_TEST_v22_31.txt`, `CARA_COMPILE_1EXE.txt`, dan `SHA256SUMS.txt`.

---

## 8. Struktur Repositori

```text
.
├── .github/workflows/
│   └── build-windows-exe.yml      # Auto-test + auto-compile .exe & GitHub Release
├── public/downloads/
│   ├── v22_31/                    # Source resmi RPA AS/400 Studio v22.31 Final (11 file)
│   │   ├── rpa_studio.py          # Local web server, Designer API, Pre-Flight, Settings
│   │   ├── rpa_engine_as400.py    # Dual-Backend 5250 Engine & TempDataStore lifecycle
│   │   ├── rpa_table_core.py      # DSL parser/serializer, Excel COM & AST extractor
│   │   ├── rpa_integrations.py    # CL Cmd, SQL DB2, Find Data, Page-Break Cleaner, HTTP/TCP/MFT
│   │   ├── studio_ui.py           # Offline SPA UI (26 aksi inti, zero <input type="number">)
│   │   ├── rpa_mail_owa.py        # OWA Web Mail automation via Edge CDP
│   │   ├── test_rpa_v22_31_suite.py # 206 automated unit tests (Test01–Test73)
│   │   ├── HASIL_UNIT_TEST_v22_31.txt
│   │   ├── README.md              # Catatan rilis lengkap v22.31
│   │   ├── CARA_COMPILE_1EXE.txt  # Panduan run & compile Python Embedded
│   │   └── HANDOVER_PROGRESS_v22_31.md
│   ├── RPAHEND_v22.31_Final_Complete.zip
│   └── FORM_REQUEST_LAUNCHER_PROJECT_BRIEF.md  # Brief terpisah untuk proyek Form Apps mandiri
├── src/                           # Web Release & Audit Portal + Simulator SQL & Form Apps
├── build_exe.bat                  # Script compile .exe lokal 1-klik (Windows)
├── run_studio.bat                 # Script jalankan Studio via Python 1-klik (Windows)
├── requirements.txt               # Daftar dependency Python
├── LICENSE                        # Lisensi / Copyright Hendrawan CBS 2026
└── README.md                      # Dokumentasi utama repositori ini
```

### Portal Web Pendamping (`src/`)

Selain aplikasi desktop Windows di `public/downloads/v22_31/`, repositori ini juga memuat portal web React/Vite (**Release & Audit Portal**) untuk melihat daftar perubahan, bukti unit test, mengunduh arsip terverifikasi SHA-256, serta mencoba pratinjau **Simulasi Live SQL** dan desain **Form Apps**.

```bash
npm install
npm run dev      # Menjalankan portal web di http://localhost:3000
npm run build    # Build produksi portal web
```

---

## 9. Verifikasi & Pengujian

Untuk menjalankan seluruh **206 unit test** secara lokal:

```powershell
cd public\downloads\v22_31
python test_rpa_v22_31_suite.py
```

Pastikan keluaran akhir menampilkan:
```text
Ran 206 tests in ...s
OK
```

---

## 10. Keamanan & Privasi

- **100% Lokal:** Seluruh eksekusi, log, dan SQLite sementara berjalan di komputer pengguna (`127.0.0.1`), tidak mengirim data ke server pihak ketiga.
- **Proteksi Kredensial:** Penyimpanan kredensial lokal menggunakan enkripsi **Windows DPAPI** dan sandi Admin memakai hash **PBKDF2-HMAC-SHA256**.
- **Anti-Injection:** Seluruh kueri SQLite internal pada `TempDataStore` & `Find Data` memakai *parameterized queries* (`?`), dan pemrosesan nama spool AS/400 melewati validasi ketat.
- **Data Rahasia Tidak Masuk Git:** File `*.db`, `logs/`, `data/`, `.env`, dan folder build lokal otomatis diabaikan oleh `.gitignore`.

---

## 11. Lisensi

**Copyright (c) Hendrawan CBS 2026. All Rights Reserved.**  
Lihat berkas [`LICENSE`](LICENSE) untuk ketentuan penggunaan.
