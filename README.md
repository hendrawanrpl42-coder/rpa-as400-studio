# RPA AS/400 Studio (`v1.0`)

<p align="center">
  <strong>Aplikasi Desktop Windows untuk Otomasi IBM AS/400 (IBM i)</strong><br />
  Otomatisasi Layar 5250 (PCOMM &amp; IBM ACS) · SQL DB2 · CL Command · Find Data Instan · Ekspor Excel Rapi
</p>

<p align="center">
  <a href="https://github.com/hendrawanrpl42-coder/rpa-as400-studio/releases/latest/download/RPA_AS400_Studio_v1.0.exe">
    <img alt="Download Windows EXE" src="https://img.shields.io/badge/Download-Windows%20.EXE%20(v1.0)-1d4ed8?style=for-the-badge&logo=windows" />
  </a>
  &nbsp;
  <a href="https://github.com/hendrawanrpl42-coder/rpa-as400-studio/releases/latest/download/RPA_Studio_App_v1.0_onedir_win64.zip">
    <img alt="Download Portable ZIP" src="https://img.shields.io/badge/Download-Portable%20ZIP%20(v1.0)-059669?style=for-the-badge" />
  </a>
  &nbsp;
  <a href="https://github.com/hendrawanrpl42-coder/rpa-as400-studio/releases/latest">
    <img alt="Version" src="https://img.shields.io/badge/Release-v1.0-0f172a?style=for-the-badge" />
  </a>
</p>

---

## Unduh Langsung (Windows 10 / 11 — 64-bit)

Pilih paket distribusi yang paling sesuai dengan kebutuhan Anda — **langsung siap pakai tanpa instalasi Python**:

| Pilihan Paket | Keterangan | Link Download Langsung |
| :--- | :--- | :--- |
| **Portable Folder *(Direkomendasikan)*** | Versi folder siap ekstrak dengan waktu buka lebih cepat. Cukup ekstrak lalu jalankan **`RPA_Studio_App.exe`**. | [**Unduh `RPA_Studio_App_v1.0_onedir_win64.zip`**](https://github.com/hendrawanrpl42-coder/rpa-as400-studio/releases/latest/download/RPA_Studio_App_v1.0_onedir_win64.zip) |
| **Standalone 1-File EXE** | Praktis dalam satu berkas tunggal — cukup klik 2x **`RPA_AS400_Studio_v1.0.exe`**. | [**Unduh `RPA_AS400_Studio_v1.0.exe`**](https://github.com/hendrawanrpl42-coder/rpa-as400-studio/releases/latest/download/RPA_AS400_Studio_v1.0.exe) |
| **Paket Source Python** | Opsi menjalankan langsung melalui Python (`run_studio.bat`). | [**Unduh `RPA_AS400_Studio_v1.0_Complete.zip`**](public/downloads/RPA_AS400_Studio_v1.0_Complete.zip) |

> Semua berkas rilis resmi & checksum `SHA256SUMS.txt` tersedia di **[GitHub Releases v1.0](https://github.com/hendrawanrpl42-coder/rpa-as400-studio/releases/latest)**. *(Jika rilis sedang dibangun atau belum tampil, berkas build terbaru juga tersedia di [GitHub Actions](https://github.com/hendrawanrpl42-coder/rpa-as400-studio/actions/workflows/build-windows-exe.yml).)*

---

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

## Tentang RPA AS/400 Studio

**RPA AS/400 Studio v1.0** adalah aplikasi otomasi desktop visual untuk menyederhanakan dan mempercepat operasional harian pada **IBM AS/400 (IBM i)**. Semua proses — mulai dari input massal di layar 5250, eksekusi perintah CL & penangkapan spool, query **SQL DB2**, pencarian data cepat, hingga pembuatan laporan Excel yang rapi — disatukan dalam satu antarmuka modern yang mudah digunakan tanpa harus menulis kode.

### Manfaat Utama
- **Mempercepat Pekerjaan Berulang** — mengubah input manual ratusan hingga ribuan baris menjadi eksekusi otomatis yang konsisten melalui **Multi-Job** dan **Scheduler**.
- **Akurasi Data Tinggi** — menjaga spasi kolom *fixed-width* 100% utuh sehingga pemotongan posisi karakter dan pembacaan angka selalu tepat.
- **Laporan Langsung Siap Pakai** — membersihkan kop berulang serta pembatas halaman spool AS/400 otomatis pada ekspor Excel (`.xlsx`), sekaligus menyediakan tangkapan layar *Before/After* yang rapi.
- **Mudah Dipelajari & Dipakai Harian** — dirancang dengan antarmuka kartu visual, mode rekaman layar (**Record**), pencarian cepat (**`Ctrl+K`**), serta **Mode Operator** yang ringkas.
- **Ringan & Mandiri** — bekerja secara lokal (`127.0.0.1`) dan *offline* tanpa memerlukan layanan cloud eksternal.

### Sasaran Pengguna
- **Tim Operasional Perbankan & Enterprise** — mempercepat input transaksi dan pembaruan parameter massal dari Excel ke layar 5250 dengan dokumentasi *Before/After* otomatis.
- **IT Support & Operator AS/400** — menjalankan perintah CL *batch*, memantau objek/job lock, menangkap spool `QPRTJOB`, dan mengekspor laporan terstruktur dalam hitungan detik.
- **Tim Rekonsiliasi & Reporting** — menarik data **SQL DB2** dan hasil spool langsung ke **Excel (`.xlsx`)**, CSV, JSON, maupun teks mentah (`.txt`).
- **QA / SIT / UAT Tester** — mengotomatiskan pengujian skenario berulang, memvalidasi integrasi HTTP/TCP/MFT, dan menghasilkan paket dokumentasi audit otomatis.

---

## Fitur Unggulan `v1.0`

- **Auto-Detect Dual-Backend 5250 (PCOMM & IBM ACS)**
  Secara otomatis mengenali sesi **IBM Personal Communications (PC5250)** maupun **IBM i Access Client Solutions (EHLLAPI)**. Dilengkapi fitur **Record**, *Smart Fill* berbasis label, pembacaan tabel subfile, tombol `F1`–`F24`, serta *Auto-Mark Screenshot Before/After*.
- **AS/400 CL Command & Tangkapan Spool Otomatis**
  Menjalankan perintah CL *non-interactive* tanpa membuka sesi layar 5250. Secara otomatis menangkap spool **`QPRTJOB`** dan Job Log, serta menerjemahkan perintah populer seperti `WRKOBJ`, `WRKLIB`, `WRKUSRPRF`, `WRKOBJPDM`, `WRKMBRPDM`, `WRKLIBPDM`, `WRKJOBD`, `WRKMSGQ`, `WRKDTAARA`, dan `WRKAUTL` ke mode *batch*.
- **SQL DB2 AS/400 Terintegrasi**
  Mendukung operasi `SELECT`, `INSERT`/`UPDATE`/`DELETE`, hingga transaksi (`COMMIT`/`ROLLBACK`) langsung dari profil koneksi yang tersimpan dengan fitur pengelompokan **Named SQL Groups**.
- **`Find Data` Instan (< 5 ms) Tanpa Looping**
  Menyaring ribuan baris hasil CL/SQL/HTTP/TCP/MFT menggunakan pencarian teks, pencocokan kolom, atau *regex* lengkap dengan aturan ekstrak data (*Extract*) dan **spasi *fixed-width* 100% utuh**.
- **Ekspor Excel Bersih & Verbatim Text Dump**
  - **AS/400 Page-Break Cleaner (Khusus Excel):** otomatis menghapus kop berulang dan pemisah halaman (`Page 2+`, `\f`, `5770SS1`, metadata `DSPFF`) saat mengekspor ke `.xlsx`.
  - **6 Variabel Data Bersih Otomatis:** `[CL_CLEAN_OUT]`, `[CL_CLEAN_JSON]`, `[CL_CLEAN_ROW_COUNT]`, `[SQL_CLEAN_OUT]`, `[SQL_CLEAN_JSON]`, `[SQL_CLEAN_ROW_COUNT]`.
  - **Text (`.txt`) Dump Verbatim:** menyimpan isi layar/spool apa adanya sesuai format asli AS/400.
  - Mendukung pula **CSV (`.csv`)**, **JSON (`.json`)**, dan **Audit Pack**.
- **Ekosistem Integrasi Lengkap**
  Mendukung **HTTP / REST / SOAP**, **TCP Socket**, **MFT / SFTP** (dengan verifikasi kelengkapan berkas), serta pengiriman email **OWA** melalui Microsoft Edge.
- **Pengalaman Pengguna Modern**
  - **Live Play Console Overlay** dengan timer, progres langkah, dan tombol *Stop* untuk pemantauan yang nyaman.
  - **Mode Operator Sederhana** bagi pengguna harian yang hanya perlu memilih workflow dan menjalankan proses.
  - **Pencarian Cepat Universal (`Ctrl+K`)**, **Multi-Job**, **Scheduler**, **Production Safety Gate**, serta **Admin Lock**.
  - **Input Angka Fleksibel** yang mudah diedit dan dihapus seperti kolom teks biasa.

---

## Kebutuhan Sistem

- **Sistem Operasi:** Windows 10 / Windows 11 (64-bit)
- **Browser Desktop:** Microsoft Edge atau Google Chrome *(otomatis dibuka sebagai jendela aplikasi)*
- **Opsional (sesuai kebutuhan fitur):**
  - IBM PCOMM atau IBM i ACS untuk otomasi layar 5250
  - Driver ODBC IBM i Access atau JAR `jt400` untuk koneksi SQL DB2 / CL Command

---

## Cara Menggunakan (4 Langkah Mudah)

1. **Unduh & Jalankan Aplikasi**
   - *Portable Folder:* ekstrak `RPA_Studio_App_v1.0_onedir_win64.zip`, lalu klik 2x **`RPA_Studio_App.exe`**.
   - *Standalone 1-File:* klik 2x **`RPA_AS400_Studio_v1.0.exe`**.
   - Jendela aplikasi Studio akan terbuka secara otomatis.
2. **Atur Koneksi (`Assets → Connections`)**
   Tambahkan profil koneksi AS/400 DB2/CL, HTTP, TCP, MFT, atau OWA Mail sesuai kebutuhan. Kredensial tersimpan terenkripsi secara lokal menggunakan Windows DPAPI.
3. **Susun atau Pilih Workflow (`Designer` / Mode Operator)**
   - Gunakan kartu langkah visual (`Fill`, `Wait`, `CL Command`, `SQL DB2`, `Find Data`, `Export`, `Send Mail`) atau tekan **Record** untuk merekam langkah dari layar 5250.
   - Tekan tombol **Play** pada kartu satuan untuk meninjau hasil langsung sebelum menjalankan seluruh alur.
4. **Jalankan & Dapatkan Hasil**
   Pilih file input (mis. Excel), tentukan folder tujuan, lalu klik **Run**. Hasil langsung tersedia dalam format `.xlsx` rapi, `.txt` verbatim, `.csv`, `.json`, serta paket dokumentasi *Before/After*.

---

## Privasi & Pengelolaan Data

- Seluruh pemrosesan workflow, penyimpanan sementara, dan pencatatan log berlangsung **100% lokal di komputer pengguna** (`127.0.0.1`).
- Aplikasi tidak mengirimkan data transaksi atau kredensial ke server pihak ketiga.
- Penyimpanan kata sandi koneksi memanfaatkan enkripsi **Windows DPAPI** serta kontrol akses **Admin Lock** berbasis `PBKDF2-HMAC-SHA256`.

---

## Lisensi

**Copyright (c) Hendrawan CBS 2026. All Rights Reserved.**  
Lihat berkas [`LICENSE`](LICENSE) untuk ketentuan penggunaan.
