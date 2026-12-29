# RPA AS/400 Studio (`v1.0`)

<p align="center">
  <strong>Aplikasi Desktop Windows 100% Lokal &amp; Offline untuk Otomasi IBM AS/400 (IBM i)</strong><br />
  Otomatisasi Layar 5250 (PCOMM &amp; IBM ACS) · SQL DB2 · CL Command · Find Data Kilat · Ekspor Excel Bersih
</p>

<p align="center">
  <a href="https://github.com/hendrawanrpl42-coder/rpa-as400-studio/releases/latest/download/RPA_AS400_Studio_v1.0.exe">
    <img alt="Download Windows EXE" src="https://img.shields.io/badge/Download-Windows%20.EXE%20(v1.0)-1d4ed8?style=for-the-badge&logo=windows" />
  </a>
  &nbsp;
  <a href="https://github.com/hendrawanrpl42-coder/rpa-as400-studio/releases/latest/download/RPA_Studio_App_v1.0_onedir_win64.zip">
    <img alt="Download Portable ZIP" src="https://img.shields.io/badge/Download-Portable%20ZIP%20(Anti--EDR)-059669?style=for-the-badge" />
  </a>
  &nbsp;
  <a href="https://github.com/hendrawanrpl42-coder/rpa-as400-studio/releases/latest">
    <img alt="Version" src="https://img.shields.io/badge/Release-v1.0-0f172a?style=for-the-badge" />
  </a>
</p>

---

## Unduh Langsung (Windows 10 / 11 — 64-bit)

Pilih paket sesuai kebutuhan Anda — **tanpa perlu instalasi Python**:

| Pilihan Unduhan | Cocok Untuk | Link Download Langsung |
| :--- | :--- | :--- |
| **Portable Folder *(Paling Disarankan)*** | Laptop kantor dengan antivirus/EDR ketat. Cukup ekstrak ZIP ke folder kerja lalu klik **`RPA_Studio_App.exe`**. | [**Unduh `RPA_Studio_App_v1.0_onedir_win64.zip`**](https://github.com/hendrawanrpl42-coder/rpa-as400-studio/releases/latest/download/RPA_Studio_App_v1.0_onedir_win64.zip) |
| **Standalone 1-File EXE** | Penggunaan praktis satu file tunggal — langsung klik 2x **`RPA_AS400_Studio_v1.0.exe`**. | [**Unduh `RPA_AS400_Studio_v1.0.exe`**](https://github.com/hendrawanrpl42-coder/rpa-as400-studio/releases/latest/download/RPA_AS400_Studio_v1.0.exe) |
| **Alternatif Tanpa `.exe` *(Python)*** | Jika kebijakan kantor memblokir semua file `.exe` eksternal. Ekstrak lalu jalankan `run_studio.bat`. | [**Unduh `RPA_AS400_Studio_v1.0_Complete.zip`**](public/downloads/RPA_AS400_Studio_v1.0_Complete.zip) |

> Semua berkas rilis resmi & `SHA256SUMS.txt` ada di **[GitHub Releases v1.0](https://github.com/hendrawanrpl42-coder/rpa-as400-studio/releases/latest)**. *(Jika rilis sedang dibangun atau belum muncul, unduh sementara dari [Actions Build Artifacts](https://github.com/hendrawanrpl42-coder/rpa-as400-studio/actions/workflows/build-windows-exe.yml). Catatan: ini aplikasi desktop Windows `.exe`/`.zip`, bukan Android `.apk`.)*

## Tampilan Aplikasi

| Visual Workflow Designer | Halaman Run & Live Console |
| :---: | :---: |
| ![Visual Workflow Designer](docs/screenshots/01-designer.jpg) | ![Halaman Run dan Live Console](docs/screenshots/02-run.jpg) |
| *Susun alur 5250, CL Command, SQL DB2, Find Data, dan Export Excel dalam satu kanvas visual.* | *Jalankan Single Run, Multi-Job, atau Scheduler dengan pemantauan Live Console real-time.* |

| Find Data (Verbatim Spacing) | SQL DB2 & CL Command |
| :---: | :---: |
| ![Find Data Verbatim Spacing](docs/screenshots/03-find-data.jpg) | ![SQL DB2 dan CL Command](docs/screenshots/04-sql-cl.jpg) |
| *Cari ribuan baris `< 5 ms` tanpa looping dengan spasi kolom 100% utuh & variabel bersih.* | *Query DB2 & perintah CL (`QPRTJOB`) langsung tanpa membuka layar terminal 5250.* |

---

## Mengapa Menggunakan RPA AS/400 Studio?

Pekerjaan harian pada **IBM AS/400 (IBM i)** sering menyita waktu karena input massal berulang di layar hijau (5250), output laporan/spool yang panjang dan terpotong halaman (`Page 1`, `Page 2`, `5770SS1`), serta kebutuhan bukti kerja *Before/After* untuk audit.

**RPA AS/400 Studio v1.0** dirancang untuk menyelesaikan semua itu dalam **satu aplikasi desktop visual yang ringan, aman, dan 100% offline** — tanpa menulis kode.

### Cocok Untuk
- **Tim Operasional Perbankan & Enterprise** — input data massal dari Excel ke layar 5250 secara cepat dan akurat lengkap dengan bukti *Before/After*.
- **IT Support & Operator AS/400** — jalankan perintah CL *batch*, tarik spool `QPRTJOB`, cek objek/job lock, dan ekspor laporan rapi dalam sekali klik.
- **Tim Rekonsiliasi & Reporting** — tarik data **SQL DB2** maupun spool langsung ke file **Excel (`.xlsx`) bersih**, CSV, JSON, atau teks mentah (`.txt`).
- **QA / SIT / UAT Tester** — uji alur kerja berulang, cek respon HTTP/TCP/MFT, dan kumpulkan paket bukti audit otomatis.

---

## Fitur Unggulan `v1.0`

- **Auto-Detect Dual-Backend 5250 (PCOMM & IBM ACS)**
  Langsung mengenali sesi **IBM Personal Communications (PC5250)** maupun **IBM i Access Client Solutions (EHLLAPI)** tanpa konfigurasi rumit. Dilengkapi fitur **Record** (rekam langkah langsung dari layar), *Smart Fill* berdasarkan label, baca tabel subfile, tombol `F1`–`F24`, dan *Auto-Mark Screenshot Before/After*.
- **AS/400 CL Command & Tangkapan Spool Otomatis**
  Jalankan perintah CL *non-interactive* tanpa membuka layar 5250. Otomatis menangkap spool **`QPRTJOB`** dan Job Log, serta menerjemahkan perintah populer seperti `WRKOBJ`, `WRKLIB`, `WRKUSRPRF`, `WRKOBJPDM`, `WRKMBRPDM`, `WRKLIBPDM`, `WRKJOBD`, `WRKMSGQ`, `WRKDTAARA`, dan `WRKAUTL` ke mode *batch*.
- **SQL DB2 AS/400 Langsung (Zero-PowerShell)**
  Jalankan `SELECT`, `INSERT`/`UPDATE`/`DELETE`, hingga transaksi (`COMMIT`/`ROLLBACK`) langsung dari profil koneksi lokal dengan dukungan pengelompokan **Named SQL Groups**.
- **`Find Data` Kilat (< 5 ms) Tanpa Looping**
  Cari kata kunci, nilai kolom, atau pola *regex* pada ribuan baris hasil CL/SQL/HTTP/TCP/MFT dalam sekejap — langsung dengan aturan potong data (*Extract*) dan **spasi *fixed-width* 100% utuh** agar posisi kolom tidak pernah bergeser.
- **Excel Langsung Bersih & Ekspor Verbatim**
  - **Excel-Only AS/400 Page-Break Cleaner:** otomatis membuang kop berulang & pembatas halaman (`Page 2+`, `\f`, `5770SS1`, metadata titik `DSPFF`) khusus saat ekspor `.xlsx`.
  - **6 Variabel Data Bersih Otomatis:** `[CL_CLEAN_OUT]`, `[CL_CLEAN_JSON]`, `[CL_CLEAN_ROW_COUNT]`, `[SQL_CLEAN_OUT]`, `[SQL_CLEAN_JSON]`, `[SQL_CLEAN_ROW_COUNT]`.
  - **Text (`.txt`) Dump Verbatim:** menyimpan isi layar/spool persis apa adanya tanpa menyisipkan tanda pemisah tambahan.
  - Mendukung juga **CSV (`.csv`)**, **JSON (`.json`)**, dan **Audit Pack**.
- **Integrasi Lengkap dalam Satu Aplikasi**
  Mendukung **HTTP / REST / SOAP**, **TCP Socket**, **MFT / SFTP** (aman dari file belum selesai kirim), dan pengiriman email **OWA** via Microsoft Edge.
- **Aman & Nyaman Dipakai Harian**
  - **100% Lokal (`127.0.0.1`)** — tidak ada data yang dikirim ke internet atau cloud pihak ketiga.
  - **Kredensial Terenkripsi** menggunakan **Windows DPAPI** + fitur **Admin Lock** (`PBKDF2-HMAC-SHA256`) dan **Production Safety Gate**.
  - **Live Play Console Overlay** (mencegah klik ganda saat proses berjalan, lengkap dengan timer & tombol Stop), **Mode Operator Sederhana**, **Pencarian Cepat (`Ctrl+K`)**, **Multi-Job**, dan **Scheduler**.
  - **Input Angka Bebas Edit** — seluruh kolom angka dapat dihapus & diketik ulang layaknya teks biasa.

---

## Kebutuhan Sistem

- **OS:** Windows 10 / Windows 11 (64-bit)
- **Browser Desktop:** Microsoft Edge atau Google Chrome *(otomatis terbuka sebagai jendela aplikasi)*
- **Opsional (sesuai fitur yang dipakai):**
  - IBM PCOMM atau IBM i ACS untuk otomasi layar 5250
  - Driver ODBC IBM i Access atau JAR `jt400` untuk koneksi SQL DB2 / CL Command

---

## Cara Menggunakan (4 Langkah Mudah)

1. **Unduh & Buka Aplikasi**
   - *Portable (Disarankan):* ekstrak `RPA_Studio_App_v1.0_onedir_win64.zip` ke folder kerja, lalu klik 2x **`RPA_Studio_App.exe`**.
   - *Single EXE:* klik 2x **`RPA_AS400_Studio_v1.0.exe`**.
   - Aplikasi akan langsung membuka jendela Studio lokal di komputer Anda.
2. **Atur Koneksi (`Assets → Connections`)**
   Masukkan detail koneksi AS/400 DB2/CL, HTTP, TCP, MFT, atau profil OWA Mail sesuai kebutuhan. Kata sandi disimpan terenkripsi di komputer Anda sendiri.
3. **Buat atau Pilih Workflow (`Designer` / Mode Operator)**
   - Susun langkah otomasi dengan kartu visual (`Fill`, `Wait`, `CL Command`, `SQL DB2`, `Find Data`, `Export`, `Send Mail`), atau gunakan **Record** untuk merekam layar 5250.
   - Tekan tombol **Play** pada kartu satuan untuk mengecek hasil langsung sebelum menjalankan keseluruhan alur.
4. **Jalankan & Ambil Hasil**
   Pilih file input (mis. Excel), tentukan folder tujuan, lalu klik **Run**. Setelah selesai, buka file hasil `.xlsx` bersih, `.txt` dump, `.csv`, `.json`, maupun paket bukti audit *Before/After*.

> **Jika file `.exe` diblokir antivirus kantor:** unduh [`RPA_AS400_Studio_v1.0_Complete.zip`](public/downloads/RPA_AS400_Studio_v1.0_Complete.zip), ekstrak, pasang paket dengan `pip install -r requirements.txt`, lalu klik 2x **`run_studio.bat`**.

---

## Keamanan & Privasi

- Berjalan **100% lokal di komputer pengguna** (`127.0.0.1`) tanpa server eksternal maupun telemetri.
- Tanpa penggunaan PowerShell pada modul integrasi utama sehingga lebih ramah terhadap kebijakan keamanan perusahaan.
- File konfigurasi/log pribadi dan kredensial tidak pernah dibagikan keluar perangkat.

---

## Lisensi

**Copyright (c) Hendrawan CBS 2026. All Rights Reserved.**  
Lihat berkas [`LICENSE`](LICENSE) untuk ketentuan penggunaan.
