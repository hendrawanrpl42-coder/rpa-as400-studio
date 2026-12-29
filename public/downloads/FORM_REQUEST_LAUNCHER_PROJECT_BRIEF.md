# Form Apps & Request Launcher — Master Project Brief (Standalone App)

> **Tujuan Dokumen:** Dokumen ini adalah *master context / handoff brief* untuk membangun proyek **aplikasi mandiri (terpisah sepenuhnya dari RPA AS/400 Studio)** agar kedua aplikasi tetap ringan, rapi, dan fokus pada fungsinya masing-masing. File ini siap ditempel (*copy-paste*) langsung ke proyek baru di **Google AI Studio** maupun **Antigravity**.

---

## 1. Visi & Tujuan Proyek

Membangun aplikasi web lokal ringan (**Form Apps & Request Launcher**) khusus untuk menunjang pekerjaan harian operasional/IT dalam menembak layanan **TCP Socket** maupun **HTTP/REST/SOAP** tanpa harus mengedit teks *fixed-width*, JSON, atau XML mentah secara manual:

1. **Menu Form Buatan Sendiri (Custom Form Catalog):**
   * User bisa membuat, mengelompokkan, dan menyimpan daftar menu form sendiri (misalnya: *Inquiry Saldo TCP Fixed-Width*, *Inquiry Tagihan VA TCP XML*, *Cek Mutasi TCP JSON*, *Inquiry Mutasi HTTP JSON*, *Biller SOAP HTTP XML*).
   * Setiap menu memiliki 2 mode yang jelas:
     * **Pakai Form (Run):** Tampilan bersih & cepat untuk kerja harian — isi input, intip *live preview* body jika perlu, klik **Hit Request**, dan langsung baca hasil pada kartu ringkasan & tabel output.
     * **Desain Form & Output:** Tampilan khusus untuk mengatur koneksi, mendesain field form input, dan menyusun pola tabel output.
2. **Pemisahan Penuh Transport × Format Request × Format Respon (WAJIB):**
   * **Transport Pengiriman:** `TCP Socket (Host/IP + Port + Framing/Terminator)` atau `HTTP / REST / SOAP (Method + URL + Headers + Auth)`.
   * **Format Body Request:** `Fixed-Width Text` (padding otomatis spasi kanan / nol kiri / spasi kiri + pemotongan batas panjang), `JSON` (nested dot-path), atau `XML` (nested tag + root tag + escaping).
   * **Format Ekstrak Respon:** `Fixed-Width Slice` (`start:length` 1-based + blok berulang `blockStart:rowLen`), `JSON Path` (termasuk array untuk baris tabel), atau `XML Tag Path` (termasuk elemen berulang untuk baris tabel).
   * Kombinasi bebas berlaku penuh: **TCP bisa kirim/ekstrak XML, JSON, maupun Fixed-Width**; **HTTP bisa kirim/ekstrak JSON, XML/SOAP, maupun Fixed-Width/Raw Text**.
3. **Output Terstruktur Siap Kerja:**
   * User mendesain sendiri **Kartu Ringkasan Atas** (mis. Response Code warna hijau/merah, Nomor Referensi, Nama Nasabah, Total/Saldo) dan **Kolom Tabel Output** (judul kolom, sumber data, format angka/Rupiah/tanggal/status RC, rata kiri/kanan).
   * Dilengkapi toggle **Lihat Raw Response**, **Riwayat Hit Terakhir**, **Copy**, dan **Export CSV / Excel (`.xlsx`)**.
4. **Satu Form untuk Single Hit & Bulk Excel:**
   * Kerja satuan: isi form lalu klik **Hit Request**.
   * Kerja massal: unggah file Excel (`.xlsx`/`.csv`) pada menu form yang sama, kolom Excel dipetakan ke field form, dan hasil seluruh baris terkumpul di satu tabel output siap ekspor.

---

## 2. Batasan Lingkungan Kantor (CRITICAL)

Seluruh pengembangan **WAJIB** mematuhi batasan laptop kantor yang terkunci ketat:

1. **100% Offline & Terkunci:**
   * Tanpa ketergantungan internet / CDN / font eksternal saat dijalankan di laptop kantor.
   * **Zero PowerShell** (tidak boleh mengeksekusi `.ps1` atau memanggil `powershell.exe` / `cmd.exe` agar 100% aman dari AppLocker/EDR).
2. **Runtime Python Embedded + Build 1-EXE / `--onedir`:**
   * Target runtime: **Python Embedded `3.14.10`** (`C:\Users\IT210301\Documents\PYTHON\python-3.14.10-embed-amd64`).
   * Bisa dijalankan langsung via `python.exe app_launcher.py` (paling aman dari EDR) atau dibuild menggunakan PyInstaller (`--onedir` maupun `--onefile --noconsole`).
3. **Minim Dependency Eksternal:**
   * Gunakan *standard library* Python sebanyak mungkin (`http.server`, `socket`, `ssl`, `urllib.request`, `xml.etree.ElementTree`, `json`, `sqlite3`, `csv`, `ctypes` DPAPI untuk enkripsi kredensial lokal, `concurrent.futures`).
   * Dependency pihak ketiga opsional hanya `openpyxl` (untuk baca/ekspor `.xlsx`, dengan fallback CSV bawaan jika tidak terpasang).

---

## 3. Arsitektur Modular Ringan yang Disarankan (4 File Inti)

Agar proyek tetap super ringan dan mudah dirawat (jauh lebih ramping daripada RPA Studio):

| File | Tanggung Jawab Utama |
| :--- | :--- |
| **`app_server.py`** | Local web server (`http.server` multi-thread, auto-buka browser), REST API internal (`/api/forms`, `/api/hit`, `/api/bulk`, `/api/history`, `/api/import-sample`, `/api/export`), penyimpanan definisi form & riwayat ke **SQLite lokal** (`form_apps.db`), serta penyimpanan kredensial/API key terenkripsi **Windows DPAPI**. |
| **`payload_engine.py`** | Engine murni (tanpa UI) untuk validasi input, perakitan body (`Fixed-Width` dengan aturan padding/ruler, `JSON` dot-path, `XML` nested + root tag), ekstraksi respon (`Fixed-Width` slice & repeating block, `JSON` path, `XML` tag path), serta **Auto-Importer** field dari contoh **JSON**, **XML**, maupun output **AS/400 `DSPFF`**. |
| **`transport_client.py`** | Klien jaringan murni Python (Zero-PowerShell): **TCP Socket** (mendukung raw, length-prefix 2/4 byte ASCII/binary, delimiter `\r\n`/`\n`/ETX, TLS opsional, timeout) dan **HTTP/HTTPS** (`urllib`/`http.client`, method `GET/POST/PUT/DELETE/PATCH`, custom headers, Basic/Bearer Auth, skip-SSL opsional untuk UAT internal). |
| **`app_ui.py`** | Antarmuka SPA web lokal offline (HTML/CSS/JS embedded, tema terang kalem kantor, 0 `<input type="number">` — seluruh input angka memakai `type="text" inputMode="decimal"` agar bebas hapus hingga digit pertama dengan validasi angka bersih). |
| **`test_form_apps_suite.py`** | Suite pengujian otomatis penuh (`unittest`) mencakup seluruh kombinasi Transport × Format Request × Format Respon, padding fixed-width, parsing XML/JSON, auto-import JSON/XML/DSPFF, bulk Excel, dan *UI quality gate* (validasi sintaks JS `node --check`, tag HTML seimbang, 0 `<input type="number">`). |

---

## 4. Rincian Desain Layar & UX

### A. Layout Utama 2 Kolom
* **Sidebar Kiri — Katalog Menu Form (`260px`):**
  * Pencarian cepat (cari nama menu, kategori, `TCP`, `HTTP`, `XML`, `JSON`).
  * Daftar menu terkelompok per kategori (mis. *TCP Socket*, *HTTP / REST & SOAP*, *Core Banking*, *Middleware*).
  * Tombol **`+ Baru`** untuk membuat menu form baru.
  * Bagian bawah: **Riwayat Hit Terakhir** (klik untuk membuka kembali hasil hit sebelumnya).
* **Kanvas Utama Kanan:**
  * Header ringkas: Info Transport & Format (`TCP · XML`, `TCP · Fixed`, `HTTP POST · JSON`), target (`Host:Port` atau `URL`), switcher Environment (`DEV` / `SIT` / `UAT` / `PROD` dengan konfirmasi keamanan khusus `PROD`), dan toggle mode **`Pakai Form (Run)` | `Desain Form & Output`**.

### B. Mode 1: `Pakai Form (Run)`
* **Form Input Dinamis 2 Kolom:**
  * Mendukung tipe input: `Text`, `Number` (bebas edit/hapus seperti string + validasi angka), `Dropdown/Select` (kode|label), `Date` (`YYYYMMDD` / `YYYY-MM-DD`), `Flag (Y/N)`, dan `Hidden / Constant` (nilai statis seperti MTI/Channel yang tidak perlu diketik ulang).
  * Khusus `Fixed-Width`: tampilkan petunjuk posisi & batas karakter (`pos 9 · 8/10 char · pad 0 kiri`) di tiap field.
  * Tombol aksi: **`Reset`**, **`Bulk Excel`**, dan tombol utama **`Hit Request`**.
* **Pratinjau Body Otomatis (Bisa Buka-Tutup):**
  * Untuk `Fixed-Width`: tampilkan mistar karakter + teks mentah `white-space: pre` + blok rincian posisi tiap field.
  * Untuk `JSON` / `XML`: tampilkan hasil rakitan berformat rapi (*pretty-printed*) yang berubah *real-time* saat mengetik + tombol **Salin Body**.
* **Panel Output Hasil:**
  * **Strip Ringkasan Atas:** 3–5 metrik utama (mis. `Response Code: 00 · APPROVED`, `Nomor Referensi`, `Nama Nasabah`, `Saldo / Total`).
  * **Tabel Output Terstruktur:** Kolom sesuai desain user, angka memakai `tabular-nums` rata kanan, status warna + ikon (bukan warna saja).
  * Tombol **`Lihat Raw Response`**, **`Salin Tabel`**, dan **`Export CSV / Excel`**.

### C. Mode 2: `Desain Form & Output` (3 Sub-Tab)
1. **Tab 1 — Transport & Format:**
   * Nama menu, kategori, deskripsi, Environment.
   * Pilih **Transport** (`TCP Socket` / `HTTP`), **Format Body Request** (`Fixed-Width` / `JSON` / `XML` + `XML Root Tag`), dan **Format Ekstrak Respon** (`Fixed-Width` / `JSON` / `XML`).
   * Parameter koneksi (`Host`, `Port`, `Framing TCP`, `Timeout` atau `HTTP Method`, `URL`, `Headers`, `Auth`).
2. **Tab 2 — Field Form Input:**
   * Tabel editor field: ubah urutan (`↑`/`↓`), `Label Form`, `Kode Field / JSON Path / XML Tag Path`, `Tipe Input`, `Panjang & Padding` (muncul saat `Fixed-Width`), `Opsi Dropdown`, `Default`, `Wajib?`, `Sembunyikan?`.
   * Tombol **`Impor JSON / XML / DSPFF`**: tempel contoh JSON, XML, atau output `DSPFF` AS/400 → otomatis menghasilkan seluruh daftar field form dalam 1 klik.
3. **Tab 3 — Pola Tabel Output:**
   * Pilih tata letak (`Kartu Ringkasan + Tabel Baris`, `Tabel Saja`, `Kartu Ringkasan Saja`).
   * Atur sumber array/baris berulang (`JSON Path` / `XML Tag Path` / `Fixed-Width start:rowLen`).
   * Editor **Field Ringkasan Atas** dan **Kolom Tabel Output** (`Judul`, `Path/Slice`, `Format: Teks / Rupiah / Tanggal / Status RC`, `Rata Kiri/Kanan`).
   * *(Disarankan ditambah)* tombol **Auto-Deteksi dari Contoh Respon** (tempel contoh respon JSON/XML → langsung usulkan daftar field ringkasan & kolom tabel).

---

## 5. Roadmap & Backlog Fitur Lanjutan (Disimpan untuk Tahap Berikutnya)

Fitur-fitur non-AS/400 yang sebelumnya didiskusikan dan sangat cocok ditempatkan di aplikasi mandiri ini pada fase selanjutnya:

1. **Fase 2 — Mini-JMeter / Load & Concurrency Runner (TCP & HTTP):**
   * Menembak menu form yang sama secara paralel (*Virtual Users* 1–200 thread, *Ramp-Up*, *Loop/Duration*, *Target TPS*).
   * Data-driven dari Excel/CSV + generator nilai dinamis (`[UUID]`, `[SEQ_NUM]`, `[RAND_NUM]`, `[EPOCH_MS]`).
   * Ringkasan performa: **TPS aktual, Success/Error Rate, Min / Avg / P50 / P90 / P95 / P99 Latency**, breakdown Response Code, dan ekspor laporan ke Excel/HTML.
2. **Fase 3 — Request Chaining & Environment Variables:**
   * Simpan variabel global per Environment (`BASE_URL`, `HOST_TCP`, `AUTH_TOKEN`) dan fitur *Pre-Request* (misal otomatis panggil form Login untuk mengambil Bearer Token sebelum menembak form utama).
3. **Fase 4 — Export / Import Koleksi Form (`.json`):**
   * Ekspor 1 menu atau seluruh katalog form ke file `.json` (tanpa kredensial) untuk backup atau dibagikan ke rekan tim.
4. **Fase 5 — Heavy Data Compare / Diff & Multi-DB Hub (Opsional):**
   * Bandingkan 2 hasil batch / Excel / DB secara cepat lewat SQLite lokal bila nanti dibutuhkan dalam workbench yang sama.

---

## 6. Aturan Kualitas Wajib (Quality Gates)

Setiap implementasi wajib memenuhi aturan berikut sebelum dinyatakan selesai:
* **0 `<input type="number">`** di seluruh UI — semua input angka memakai `type="text" inputMode="decimal"` agar digit pertama selalu bisa dihapus habis saat mengetik.
* **Spasi Verbatim (`white-space: pre`)** wajib dipertahankan pada seluruh tampilan *Fixed-Width* (preview payload, raw response, dan tabel teks mentah).
* **Proteksi Environment `PROD`:** Wajib muncul dialog konfirmasi eksplisit sebelum mengeksekusi hit ke environment bertanda `PROD`.
* **100% Unit Test PASS + Validasi JS (`node --check`)** pada setiap rilis versi.

---

## 7. Cara Memulai di Proyek Baru

Tempel isi file ini ke proyek baru Anda dengan instruksi pembuka:
> *"Bangun aplikasi standalone **Form Apps & Request Launcher v1.0** berdasarkan Master Project Brief di atas (Fase 1 lengkap: 4 file Python modular + unit test suite + panduan compile 1-EXE untuk Python Embedded 3.14 offline). Pastikan Transport TCP/HTTP terpisah dari format Fixed-Width/JSON/XML untuk request maupun respon."*
