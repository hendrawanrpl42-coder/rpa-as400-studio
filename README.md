# RPA AS/400 Studio (`v1.0`)

<p align="center">
  <strong>Aplikasi Otomasi Desktop 100% Lokal &amp; Offline untuk Windows (IBM AS/400 · IBM i)</strong><br />
  Dual-Backend 5250 (PCOMM COM + IBM ACS EHLLAPI) · SQL DB2 · CL Command · Find Data Zero-Loop · Excel-Only Page-Break Cleaner · Auto-Build Windows <code>.exe</code> via GitHub Actions
</p>

<p align="center">
  <img alt="Version" src="https://img.shields.io/badge/version-v1.0-1d4ed8?style=flat-square" />
  <img alt="Platform" src="https://img.shields.io/badge/platform-Windows%2010%2F11%20(x64)-0f172a?style=flat-square" />
  <img alt="Python" src="https://img.shields.io/badge/python-3.11%20--%203.14-3776ab?style=flat-square" />
  <img alt="Offline" src="https://img.shields.io/badge/mode-100%25%20Offline-059669?style=flat-square" />
  <img alt="Tests" src="https://img.shields.io/badge/unit%20tests-206%20scenarios-16a34a?style=flat-square" />
  <img alt="Build" src="https://img.shields.io/badge/auto%20build-GitHub%20Actions%20EXE-2563eb?style=flat-square" />
</p>

![Tampilan Visual Workflow Designer RPA AS/400 Studio v1.0](docs/images/01-workflow-designer.jpg)

---

## Unduh Aplikasi Hasil Build (`v1.0` — Windows x64)

> **Catatan:** *RPA AS/400 Studio* adalah **aplikasi desktop Windows** (format **`.exe`** / **`.zip`**), bukan aplikasi Android (`.apk`).

| Paket Build | Format | Kegunaan | Tautan Unduhan |
| :--- | :--- | :--- | :--- |
| **Portable Folder *(Paling Disarankan)*** | `RPA_Studio_App_v1.0_onedir_win64.zip` | Ekstrak lalu jalankan `RPA_Studio_App.exe`. Mode `--onedir` tidak membongkar temp `_MEI*` sehingga paling ramah EDR/Antivirus laptop kantor. | [Releases Terbaru](https://github.com/hendrawanrpl42-coder/rpa-as400-studio/releases/latest) · [Actions Artifacts](https://github.com/hendrawanrpl42-coder/rpa-as400-studio/actions/workflows/build-windows-exe.yml) |
| **Standalone 1-EXE** | `RPA_AS400_Studio_v1.0.exe` | Satu file tunggal (`--onefile --noconsole`), tinggal klik 2x tanpa instalasi Python. | [Releases Terbaru](https://github.com/hendrawanrpl42-coder/rpa-as400-studio/releases/latest) · [Actions Artifacts](https://github.com/hendrawanrpl42-coder/rpa-as400-studio/actions/workflows/build-windows-exe.yml) |
| **Source Python Lengkap** | `RPA_AS400_Studio_v1.0_Complete.zip` | Seluruh source Python bersih (10 berkas, `675.5 KB`) untuk dijalankan langsung via Python / Python Embedded. | [Unduh dari Repo](public/downloads/RPA_AS400_Studio_v1.0_Complete.zip) · [Releases Terbaru](https://github.com/hendrawanrpl42-coder/rpa-as400-studio/releases/latest) |
| **Laporan Unit Test CI** | `HASIL_UNIT_TEST_v1_0.txt` | Keluaran otomatis pengujian 206 skenario di GitHub Actions. | [Actions Artifacts](https://github.com/hendrawanrpl42-coder/rpa-as400-studio/actions/workflows/build-windows-exe.yml) |
| **Checksum Keutuhan** | `SHA256SUMS.txt` | Daftar hash SHA-256 seluruh berkas rilis untuk verifikasi unduhan. | [Releases Terbaru](https://github.com/hendrawanrpl42-coder/rpa-as400-studio/releases/latest) |

**SHA-256 Paket Source (`public/downloads/RPA_AS400_Studio_v1.0_Complete.zip`):**
```text
3405146cd2b4c836851998998b03baec9cfe04084a582dad24b3acd8b54b52c6
```

---

## Galeri Antarmuka & Hasil Penggunaan

| 1. Visual Workflow Designer | 2. Find Data & Pembersih Excel |
| :---: | :---: |
| ![Visual Workflow Designer](docs/images/01-workflow-designer.jpg) | ![Find Data dan Excel-Only Page-Break Cleaner](docs/images/02-find-data-excel.jpg) |
| *Rancang alur otomasi 5250, SQL DB2, CL Command, HTTP/TCP, MFT, dan Email dalam satu kanvas visual.* | *Cari data tanpa looping lewat SQLite `:memory:` & bersihkan pembatas halaman AS/400 otomatis khusus file Excel.* |

| 3. Konsol SQL DB2 AS/400 | 4. Live Run Console & Bukti Audit |
| :---: | :---: |
| ![Konsol SQL DB2 AS/400](docs/images/03-sql-db2-console.jpg) | ![Live Run Console dan Audit Pack](docs/images/04-run-console-audit.jpg) |
| *Jalankan query, transaksi, dan pengelompokan Named SQL Groups langsung dari profil koneksi lokal.* | *Pantau progres, timer, log real-time, serta overlay pengunci saat proses berjalan agar bebas klik ganda.* |

| 5. Mode Operator Sederhana | 6. Pencarian Cepat Universal (`Ctrl+K`) |
| :---: | :---: |
| ![Mode Operator Sederhana](docs/images/05-operator-mode.jpg) | ![Pencarian Cepat Universal Ctrl+K](docs/images/06-universal-search.jpg) |
| *Tampilan ringkas bagi pengguna operasional harian: cukup pilih workflow, muat data, lalu tekan Jalankan.* | *Temukan konfigurasi, kartu aksi, variabel, dan pengaturan dalam hitungan detik dari keyboard.* |

---

## 1. Keperluan (Mengapa Aplikasi Ini Dibuat)

Aktivitas harian tim operasional dan IT di lingkungan **IBM AS/400 (IBM i)** sering terkendala oleh proses manual yang lambat dan rawan salah:

1. **Input massal berulang di layar hijau (5250)** dari puluhan hingga ribuan baris Excel.
2. **Eksekusi perintah CL & penarikan spool (`DSPOBJD`, `WRKACTJOB`, `WRKOBJLCK`, `DSPFF`, dll.)** yang sulit diolah karena dipenuhi pembatas halaman (`Page 1`, `Page 2`, `5770SS1`, `\f`).
3. **Kesulitan mencari & memotong teks tertentu** pada hasil output panjang — cara lama memaksa pembuatan *loop* manual satu per satu.
4. **Kebijakan keamanan laptop kantor (EDR / AppLocker)** yang membatasi instalasi aplikasi eksternal maupun eksekusi skrip PowerShell.
5. **Kebutuhan bukti kerja & audit** berupa tangkapan layar *Before/After*, file hasil bersih, dan log terstruktur.

**RPA AS/400 Studio v1.0** menyatukan seluruh alur kerja tersebut ke dalam satu aplikasi desktop **100% lokal (`127.0.0.1`)** yang dapat dijalankan tanpa koneksi internet maupun hak administrator.

---

## 2. Sasaran Penggunaan

Aplikasi ini dirancang khusus untuk:

- **Tim Operasional Perbankan & Enterprise** — mempercepat input transaksi/perubahan parameter massal dari Excel ke layar 5250 dengan bukti *Before/After* otomatis.
- **IT Support & Operator AS/400** — menjalankan perintah CL *batch*, menangkap spool `QPRTJOB`, memeriksa objek/job lock, serta mengekspor laporan bersih tanpa membuka banyak sesi terminal.
- **Tim Rekonsiliasi & Reporting** — menarik data **SQL DB2** maupun hasil spool langsung ke **Excel (`.xlsx`) bersih**, CSV, JSON, atau dump teks *verbatim* (`.txt`).
- **QA / SIT / UAT Tester** — menguji ulang alur kerja AS/400, memvalidasi respon **HTTP/REST/SOAP** maupun **TCP Socket**, dan mengumpulkan paket audit otomatis.

---

## 3. Manfaat Utama

| Aspek | Manfaat Nyata |
| :--- | :--- |
| **Hemat Waktu** | Mengubah pekerjaan manual berjam-jam menjadi alur otomatis dengan **Multi-Job paralel** dan **Scheduler**. |
| **Akurasi Spasi & Angka** | Spasi *fixed-width* di `TempDataStore` dan `Find Data` dijaga **100% verbatim** agar pemotongan posisi (`pos:`) tidak pernah bergeser. |
| **Excel Langsung Rapi** | **Excel-Only AS/400 Page-Break Cleaner** membuang kop berulang & pemisah halaman khusus ekspor `.xlsx` tanpa merusak teks asli. |
| **Cari Data Kilat (< 5 ms)** | Kartu **`Find Data`** menyaring ribuan baris melalui SQLite `:memory:` internal tanpa *looping* dan langsung mengekstrak kolom. |
| **Aman untuk Laptop Kantor** | **100% lokal & offline**, **Zero-PowerShell** pada modul integrasi, kredensial terenkripsi **Windows DPAPI**, dan sandi admin ber-hash **PBKDF2-HMAC-SHA256**. |
| **Compile Otomatis di Cloud** | Setiap perubahan di GitHub otomatis diuji dan dikompilasi menjadi **`.exe` Windows** siap unduh melalui **GitHub Actions**. |

---

## 4. Fitur Utama (`v1.0` — 26 Aksi Inti)

1. **Dual-Backend 5250 Auto-Detect (PCOMM COM + IBM i ACS EHLLAPI)**
   - Rekaman layar (*Record*), *Smart Fill* berbasis label (`fill:`, `fill_smart:`, `fill_row:`, `fill_at:`), baca subfile (`read_subfile:`), navigasi `F1`–`F24`, tunggu teks/layar, dan *Auto-Mark Screenshot Before/After*.
2. **AS/400 CL Command (`cl_cmd:`) & Tangkapan Spool `QPRTJOB`**
   - Eksekusi perintah CL *non-interactive* memakai profil koneksi DB2 yang sama.
   - Otomatis menangkap spool & Job Log serta menerjemahkan perintah interaktif (`WRKOBJ`, `WRKLIB`, `WRKUSRPRF`, `WRKOBJPDM`, `WRKMBRPDM`, `WRKLIBPDM`, `WRKJOBD`, `WRKMSGQ`, `WRKDTAARA`, `WRKAUTL`) ke mode *batch*.
3. **SQL DB2 AS/400 Zero-PowerShell (`sql_exec:`)**
   - Query, Modify (`INSERT`/`UPDATE`/`DELETE`), dan Transaction (`COMMIT`/`ROLLBACK`) via `pyodbc` / `odbc32.dll` atau driver `jt400` dengan **Named SQL Groups**.
4. **Shared Temp SQLite In-Memory & Kartu `Find Data` (`find_data:`)**
   - Satu store `:memory:` bersama per sesi Run (`CL_1`, `SQL_1`, `HTTP_1`, `TCP_1`, `MFT_1`, atau `Temp Name` kustom) dengan opsi backup ke `.db`.
   - Mode pencarian `Contains`, `Exact`, `Starts/Ends With`, `Regex`, `Column Equals/Contains` + **Extract Data Rules** (*single row* / *all matched rows*).
   - Pilihan **`Data View`: `Raw (Exact Text)` | `Clean (No Page Breaks)`** dan **6 variabel bersih setara Excel**: `[CL_CLEAN_OUT]`, `[CL_CLEAN_JSON]`, `[CL_CLEAN_ROW_COUNT]`, `[SQL_CLEAN_OUT]`, `[SQL_CLEAN_JSON]`, `[SQL_CLEAN_ROW_COUNT]`.
5. **Ekspor Fleksibel & Akurat**
   - **Text (`.txt`) Verbatim Dump** tanpa menyisipkan delimiter tambahan.
   - **Excel (`.xlsx`) Bersih Otomatis** dengan toggle **`Clean AS/400 Page Breaks (Excel only)`**.
   - **CSV (`.csv`)**, **JSON (`.json`)**, **Vertical Excel Multi-Row Save**, dan **Audit Pack**.
6. **Integrasi Pendukung & Keamanan Operasional**
   - **HTTP / REST / SOAP**, **TCP Socket**, **MFT / SFTP** (*anti-partial ready-file guard*), dan **OWA Email** (Microsoft Edge CDP dengan isolasi profil).
   - **Blocking Live Play Console Overlay**, **Zero-Spinner Numeric Inputs** (semua kolom angka bebas hapus/edit layaknya teks biasa), **Universal Search (`Ctrl+K`)**, **Studio Settings per Windows User ID**, **Admin Force-Lock**, **Production Safety Gate**, dan **Pre-Flight Check**.

---

## 5. Kebutuhan Sistem

- **Sistem Operasi:** Windows 10 / Windows 11 (64-bit)
- **Browser Desktop:** Microsoft Edge atau Google Chrome *(dibuka otomatis sebagai jendela desktop lokal)*
- **Opsional — Otomasi 5250:** IBM Personal Communications (PCOMM) atau IBM i Access Client Solutions (IBM ACS)
- **Opsional — SQL DB2 / CL Command:** Driver ODBC IBM i Access (`pyodbc`) atau JAR `jt400`
- **Jika menjalankan dari Source Python:** Python `3.11`–`3.14` *(Python Embedded disarankan untuk laptop terkunci)* + paket pada `requirements.txt`

---

## 6. Cara Install & Menjalankan

### Opsi A — Unduh Hasil Build `.exe` dari GitHub *(Tanpa Install Python)*

1. Buka halaman **[Releases](https://github.com/hendrawanrpl42-coder/rpa-as400-studio/releases/latest)** (untuk rilis resmi bertanda tag `v*`), atau tab **[Actions](https://github.com/hendrawanrpl42-coder/rpa-as400-studio/actions/workflows/build-windows-exe.yml)** → pilih run hijau terbaru → bagian **Artifacts** → unduh **`RPA-AS400-Studio-v1.0-Windows-x64`**.
2. Pilih salah satu paket:
   - **`RPA_Studio_App_v1.0_onedir_win64.zip` *(Disarankan)***: Ekstrak seluruh isi ZIP ke folder kerja (mis. `D:\Apps\RPA_Studio_App`), lalu jalankan **`RPA_Studio_App.exe`**.
   - **`RPA_AS400_Studio_v1.0.exe`**: File tunggal *standalone*, klik 2x untuk langsung membuka Studio.
3. *(Opsional)* Verifikasi keutuhan berkas di PowerShell:
   ```powershell
   Get-FileHash .\RPA_AS400_Studio_v1.0.exe -Algorithm SHA256
   ```
   Cocokkan dengan isi **`SHA256SUMS.txt`**.

### Opsi B — Jalankan Langsung dari Source Python *(Paling Aman dari Blokir EDR)*

1. Clone repositori ini atau ekstrak **`public/downloads/RPA_AS400_Studio_v1.0_Complete.zip`**.
2. Pasang dependency:
   ```powershell
   pip install -r requirements.txt
   ```
3. Klik dua kali **`run_studio.bat`**, atau jalankan lewat PowerShell:
   ```powershell
   python public\downloads\v1_0\rpa_studio.py
   ```
   *(Untuk Python Embedded: `& "C:\path\ke\python.exe" public\downloads\v1_0\rpa_studio.py`.)*

### Opsi C — Compile `.exe` Sendiri di Komputer Windows

1. Pastikan Python `3.11+` sudah terpasang.
2. Klik dua kali **`build_exe.bat`** di folder utama repositori.
3. Hasil kompilasi tersimpan otomatis di:
   - `dist\RPA_Studio_App\RPA_Studio_App.exe` *(mode folder `--onedir`)*
   - `dist\RPA_AS400_Studio_v1.0.exe` *(mode tunggal `--onefile`)*

---

## 7. Panduan Lengkap Cara Pakai

### Langkah 1 — Jalankan Aplikasi
Buka `RPA_Studio_App.exe`, `RPA_AS400_Studio_v1.0.exe`, atau `run_studio.bat`. Server lokal akan aktif di `http://127.0.0.1:8765` (atau port kosong berikutnya) dan membuka antarmuka desktop Studio secara otomatis.

### Langkah 2 — Atur Profil Koneksi (`Assets → Connections`)
Tambahkan profil koneksi sesuai kebutuhan pekerjaan Anda:
- **SQL DB2 / CL Command:** host AS/400, user, password *(dienkripsi DPAPI)*, library default, dan driver (`pyodbc`/ODBC/jt400).
- **HTTP / REST / SOAP**, **TCP Socket**, atau **MFT / SFTP:** endpoint, header, timeout, atau kredensial direktori.
- **OWA Email:** profil Microsoft Edge terisolasi untuk pengiriman email laporan otomatis.

### Langkah 3 — Susun Workflow (`Designer`)
1. Buat konfigurasi baru atau buka file `.cfg`.
2. Tambahkan kartu langkah sesuai kebutuhan (`Fill`, `Wait`, `AS/400 CL Command`, `SQL (DB2)`, `Find Data`, `IF / ELSE`, `Export`, `Send Mail`).
3. Untuk otomatisasi layar 5250, tekan **Record** untuk merekam navigasi/input langsung dari emulator PCOMM atau IBM ACS.
4. Gunakan **Visual Pick & Extract** untuk menandai posisi teks/kolom yang ingin disimpan ke variabel tanpa menulis regex rumit.

### Langkah 4 — Uji Satuan & Olah Data (`Live Test` + `Find Data`)
1. Tekan tombol **Play** pada kartu tertentu (`CL Command`, `SQL`, `HTTP`, `TCP`, atau `MFT`) untuk melihat hasil langsung tanpa menjalankan seluruh alur.
2. Tambahkan kartu **`Find Data`**, pilih **`Data Source`** dari dropdown otomatis (`CL_1`, `SQL_1`, atau `Temp Name` kustom), pilih **`Data View`** (`Raw` atau `Clean`), tentukan kata kunci/kolom, lalu atur aturan *Extract*.
3. Manfaatkan **6 variabel bersih** (`[CL_CLEAN_OUT]`, `[CL_CLEAN_JSON]`, `[CL_CLEAN_ROW_COUNT]`, `[SQL_CLEAN_OUT]`, `[SQL_CLEAN_JSON]`, `[SQL_CLEAN_ROW_COUNT]`) saat membutuhkan data rapi setara Excel di langkah berikutnya.

### Langkah 5 — Jalankan Penuh & Ambil Hasil (`Run` / `Multi-Job` / `Scheduler`)
1. Pilih sumber data input (mis. file `.xlsx`) dan tentukan folder output.
2. Klik **Run** (atau jadwalkan di **Scheduler** / jalankan paralel di **Multi-Job**).
3. Bila koneksi mengarah ke environment bertanda **Production**, dialog **Production Safety Gate** akan meminta konfirmasi sebelum eksekusi dimulai.
4. Selama proses berjalan, **Live Play Console Overlay** menampilkan progres, timer, log, dan tombol **Stop/Cancel**.
5. Setelah selesai, buka hasil `.xlsx` bersih, `.txt` dump verbatim, `.csv`, `.json`, ringkasan, maupun **Audit Pack** beserta tangkapan layar *Before/After*.

### Langkah 6 — Pengaturan Admin & Keamanan (`Studio Settings`)
- Atur default konfigurasi per **Windows User ID** dan daftar **Admin Users**.
- Aktifkan sandi admin (hash **PBKDF2-HMAC-SHA256**) dan tekan **Lock Session Now** untuk mengunci perubahan konfigurasi *(tekan `Ctrl+Shift+A` untuk membuka kembali)*.

> **Mode CLI / Headless (Opsional):** `RPA_AS400_Studio_v1.0.exe --engine path\ke\config.cfg`

---

## 8. Auto-Build Windows `.exe` di GitHub Actions (dan Perbaikan CI)

Repositori ini menggunakan workflow **[`.github/workflows/build-windows-exe.yml`](.github/workflows/build-windows-exe.yml)** yang berjalan otomatis:

1. **Job 1 — `unit-tests` (`ubuntu-latest`):** Menyiapkan Python `3.12` + Node.js `22`, menginstal `requirements.txt`, menjalankan **`test_rpa_studio_suite.py`** (206 skenario uji + *JS syntax gate*), dan mengunggah laporan **`HASIL_UNIT_TEST_v1_0.txt`**.
2. **Job 2 — `build-windows-exe` (`windows-latest`, setelah Job 1 lulus):** Mengompilasi dua paket Windows x64 secara terpisah menggunakan path absolut:
   - `RPA_AS400_Studio_v1.0.exe` (`--onefile --noconsole`)
   - `RPA_Studio_App_v1.0_onedir_win64.zip` (`--onedir --noconsole`)
   - `RPA_AS400_Studio_v1.0_Complete.zip` (dipaket ulang langsung dari `public/downloads/v1_0/`)
   - `SHA256SUMS.txt` (hash seluruh berkas rilis)
3. **Publikasi GitHub Release Otomatis:**
   ```bash
   git tag v1.0.0
   git push origin v1.0.0
   ```
   atau lewat tab **Actions → Run workflow → centang `Publish GitHub Release for this build?`**.

### Ringkasan Perbaikan Gagal Compile GitHub Actions

Workflow sebelumnya rentan gagal saat dikompilasi di GitHub Actions karena tiga hal yang kini telah diperbaiki:
1. **Path & Workspace PyInstaller:** Menggunakan *path* absolut Windows (`Resolve-Path` / `Join-Path`) serta memisahkan direktori `--distpath`, `--workpath`, dan `--specpath` untuk build `--onefile` dan `--onedir` agar tidak saling menimpa.
2. **Daftar `--hidden-import` Eksplisit & Ringkas:** Mengganti `--collect-submodules` berlebihan dengan daftar impor aktual hasil audit AST (`studio_ui`, `rpa_table_core`, `rpa_integrations`, `rpa_engine_as400`, `rpa_mail_owa`, `pyodbc`, `openpyxl.*`, `PIL.*`) agar build lebih stabil dan cepat.
3. **Pemisahan Job Test & Build + Packaging Dinamis:** Pengujian 206 unit test dipisahkan ke `ubuntu-latest` (menggunakan `sys_platform == "win32"` untuk `pyodbc` di `requirements.txt` agar tidak gagal instalasi di Linux), lalu `RPA_AS400_Studio_v1.0_Complete.zip` dibuat ulang dinamis dari `public/downloads/v1_0/` tanpa bergantung pada nama ZIP versi lama.

---

## 9. Struktur Repositori

```text
.
├── .github/workflows/
│   └── build-windows-exe.yml                 # Auto-test (Linux) + auto-compile .exe (Windows) & Release
├── docs/images/                              # Gambar dokumentasi README (01–06)
├── public/downloads/
│   ├── v1_0/                                 # Source bersih RPA AS/400 Studio v1.0 (10 berkas)
│   │   ├── rpa_studio.py                     # Server lokal, Designer API, Pre-Flight, Settings
│   │   ├── rpa_engine_as400.py               # Dual-Backend 5250 Engine & TempDataStore
│   │   ├── rpa_table_core.py                 # DSL parser/serializer, Excel COM & AST extractor
│   │   ├── rpa_integrations.py               # CL Cmd, SQL DB2, Find Data, Page-Break Cleaner, HTTP/TCP/MFT
│   │   ├── studio_ui.py                      # Offline SPA UI (26 aksi inti, zero <input type="number">)
│   │   ├── rpa_mail_owa.py                   # OWA Web Mail automation via Edge CDP
│   │   ├── test_rpa_studio_suite.py          # 206 automated unit tests (Test01–Test73)
│   │   ├── README.md                         # Dokumentasi ringkas paket v1.0
│   │   ├── CARA_COMPILE_1EXE.txt             # Panduan run & compile Python Embedded
│   │   └── CHANGELOG.md                      # Catatan rilis v1.0
│   ├── RPA_AS400_Studio_v1.0_Complete.zip    # Arsip source v1.0 siap unduh
│   └── FORM_REQUEST_LAUNCHER_PROJECT_BRIEF.md # Brief terpisah untuk proyek Form Apps mandiri
├── src/                                      # Portal web pendamping (React/Vite)
├── build_exe.bat                             # Script compile .exe lokal 1-klik (Windows)
├── run_studio.bat                            # Script jalankan Studio via Python 1-klik (Windows)
├── requirements.txt                          # Dependency Python (pyodbc khusus Windows)
├── LICENSE                                   # Lisensi / Copyright Hendrawan CBS 2026
└── README.md                                 # Dokumentasi utama repositori ini
```

### Portal Web Pendamping (`src/`)

Selain aplikasi desktop Windows di `public/downloads/v1_0/`, repositori ini menyertakan portal web React/Vite untuk melihat rincian fitur, mengunduh arsip terverifikasi SHA-256, serta mencoba pratinjau **Simulasi Live SQL** dan desain **Form Apps**:

```bash
npm install
npm run dev      # Menjalankan portal web di http://localhost:3000
npm run build    # Build produksi portal web
```

---

## 10. Keamanan & Privasi

- **100% Lokal:** Seluruh eksekusi, log, dan SQLite sementara berjalan di komputer pengguna (`127.0.0.1`), tanpa mengirim data ke server eksternal.
- **Proteksi Kredensial:** Kredensial koneksi dienkripsi menggunakan **Windows DPAPI** dan sandi Admin di-hash dengan **PBKDF2-HMAC-SHA256**.
- **Anti-Injection:** Seluruh query SQLite internal pada `TempDataStore` dan `Find Data` memakai *parameterized queries* (`?`).
- **Repository Bersih:** Seluruh file pribadi/legacy, database lokal (`*.db`), `logs/`, `data/`, `.env`, dan folder build sementara otomatis disaring oleh `.gitignore`.

---

## 11. Lisensi

**Copyright (c) Hendrawan CBS 2026. All Rights Reserved.**  
Lihat berkas [`LICENSE`](LICENSE) untuk ketentuan penggunaan selengkapnya.
