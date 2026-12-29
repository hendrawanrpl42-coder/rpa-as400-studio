# RPA AS/400 Studio (v22.31 Final · Find Data Verbatim Fixed-Width Spacing + Variabel Data Bersih Setara Excel `[CL_CLEAN_*]` / `[SQL_CLEAN_*]` + String-Like Numeric Inputs)

Aplikasi otomasi desktop 100% lokal (**1-EXE Standalone / Direct Python Ready**) untuk **IBM Personal Communications (PCOMM / PC5250)** dan **IBM i Access Client Solutions (IBM ACS)** secara otomatis (**Auto-Detect Dual-Backend**), dilengkapi **100% Verbatim Fixed-Width Spacing pada `TempDataStore` & `Find Data`** (spasi & posisi kolom tetap utuh persis teks asli pada semua mode pencarian & tabel preview sehingga pemotongan `pos:` dan perhitungan rumus tidak pernah bergeser), **Variabel Penampung Data Bersih Setara Excel (`[CL_CLEAN_OUT]`, `[CL_CLEAN_JSON]`, `[CL_CLEAN_ROW_COUNT]`, `[SQL_CLEAN_OUT]`, `[SQL_CLEAN_JSON]`, `[SQL_CLEAN_ROW_COUNT]`)** + opsi `Data View: Raw / Clean` pada `Find Data` (sambil menjaga `[CL_OUT]` dan `CL_1` 100% mentah utuh apa adanya), **Excel-Only AS/400 Page-Break Cleaner (`Clean AS/400 Page Breaks`)** termasuk metadata bertitik tanpa titik dua (seperti `DSPFF`), **1 Shared Temporary SQLite In-Memory Output Store per Run**, **Blocking Live Play Console Overlay**, serta **seluruh input angka 100% fleksibel seperti field string saat mengetik/menghapus** (bebas hapus semua digit termasuk angka awal) — antarmuka *enterprise* bersih tanpa nomor versi di UI — teruji **206/206 Unit Test PASS**.

**Copyright (c) Hendrawan CBS 2026. All Rights Reserved.**

---

## Pembaruan Utama v22.31 Final (Find Data Verbatim Fixed-Width Spacing + Variabel Data Bersih Setara Excel + Input Angka 100% Fleksibel Seperti String)

1. **100% Verbatim Fixed-Width Spacing pada `TempDataStore`, `Find Data`, & Tabel Preview UI (`rpa_integrations.py`, `studio_ui.py`):**
   - **Perbaikan Akar Masalah Spasi Merapat di `Find Data`:** Sebelumnya, tampilan `Matched Rows` (`Find Data`) merapatkan banyak spasi menjadi 1 spasi (`SCAB 4 1 Account branch`) karena `.sql-grid-table tbody td` memakai `white-space: nowrap; max-width: 260px;` (ditambah kolom value pada tabel Auto-Populated Variables & Debug Vars belum memakai `white-space: pre-wrap`), serta di backend `TempDataStore.put_dataset()` membangun `_rows.raw_line` memakai `"  ".join(...)` yang menggeser posisi kolom saat pencarian `Column Equals` / `Column Contains`.
   - **Solusi Menyeluruh (Backend + Frontend):**
     - `parse_ibmi_cl_output_table()` kini merekam `row_raw_lines` (baris mentah 100% verbatim dari spool) dan `row_line_nos` (nomor baris 1-based).
     - `TempDataStore.put_dataset()` menyimpan baris **100% verbatim fixed-width** pada `_lines.raw_text` maupun `_rows.raw_line` (untuk `cl_cmd` langsung dari baris spool asli; untuk `sql_exec` dari `_format_fixed_width_text_dump` berkolom sejajar seragam — tidak pernah lagi memakai `"  ".join(...)`) serta menyimpan `source_line_no` agar pencarian teks mentah pada `cl_cmd` & `sql_exec` sekaligus memperkaya variabel kolom terstruktur (`[FIND_COL_*]`, `[FIND_R1_*]`).
     - CSS `.sql-grid-table tbody td` diubah ke `white-space: pre;` dengan kelas khusus `.sql-verbatim-td` (`white-space: pre; max-width: none;`) untuk kolom `LINE`/`TEXT`, serta tabel **Auto-Populated Variables** & **Debug Vars** memakai `white-space: pre-wrap;` sehingga spasi dan posisi kolom terlihat & terpotong 100% identik dengan teks asli AS/400 (pemotongan `pos:` dan penjumlahan rumus selalu akurat).
2. **Variabel Penampung Data Bersih Setara Excel dengan Struktur Tetap Utuh (`[CL_CLEAN_*]` & `[SQL_CLEAN_*]` + `Find Data` `Data View`):**
   - **`[CL_OUT]` dan dataset mentah `CL_1` tetap 100% utuh apa adanya** (tidak diubah sedikit pun).
   - Sebagai pendamping siap olah setara hasil Excel bersih, kartu **`AS/400 CL Command`** kini otomatis menghasilkan:
     - **`[CL_CLEAN_OUT]`**: teks fixed-width bersih (kop Halaman 1 seperti `Date printed...`, `File . . . . . SCPF`, dan blok ganti halaman `Page 2+` dibuang, **namun setiap baris header & data mempertahankan 100% posisi karakter/spasi asli tanpa bergeser sedikit pun**).
     - **`[CL_CLEAN_JSON]`** & **`[CL_CLEAN_ROW_COUNT]`**: array JSON dan jumlah baris bersih 1:1 identik dengan hasil ekspor Excel `.xlsx`.
   - Kartu **`SQL (DB2)`** juga otomatis menghasilkan **`[SQL_CLEAN_OUT]`** (teks fixed-width seragam), **`[SQL_CLEAN_JSON]`**, dan **`[SQL_CLEAN_ROW_COUNT]`**.
   - Pola `_CL_KV_META_RE` diperluas mendukung metadata dot-leader IBM i **tanpa titik dua (`:`)** seperti laporan `DSPFF` (`File . . . . .   SCPF`, `Library  . .   KFILDM3`, `Number of fields . .   246`).
   - Kartu **`Find Data`** mendapat opsi opsional **`Data View`** (`Raw (Exact Text)` default | `Clean (No Page Breaks)` → DSL `data_view=clean`) di drawer *Filter Range & Case Options* agar pencarian bisa langsung melewati kop/pembatas halaman sambil tetap mengembalikan baris fixed-width 100% verbatim!
3. **Perbaikan Total Input Numerik agar 100% Seperti Input String Saat Diedit (`studio_ui.py`):**
   - Menghapus paksaan `numEl.value = "1"` di tengah `input` pada `wireDurationPickers()` serta memperbaiki `syncPosUI()` / `vp-pos-line`, `vp-pos-endline`, `vp-pos-start`, `vp-pos-len` pada **Visual Pick & Extract** agar tidak menimpa input yang sedang diketik/dihapus (`skipInputEl`).
   - Kini user dapat bebas menghapus seluruh karakter termasuk digit pertama, mengosongkan kotak, lalu mengetik angka baru 100% semulus kotak teks string biasa; validasi angka tetap berjalan otomatis dengan sorotan merah jika invalid dan normalisasi lembut hanya saat `blur`.
4. **Verifikasi Penuh:** Teruji **206/206 Unit Test PASS** (`Test01`–`Test73`, 0 gagal, 0 error). Modul `rpa_studio.py`, `rpa_engine_as400.py`, dan `rpa_mail_owa.py` tetap **100% identik SHA-256** dengan `v22.29`–`v22.30` (zero regression).

---

## Pembaruan Utama v22.30 Final (Excel-Only AS/400 Page-Break Cleaner dengan Adaptive Page-1 Kop Learning & Toggle Opt-Out)

1. **Pembersihan Pembatas Halaman AS/400 Khusus Ekspor Excel (`.xlsx`) (`rpa_integrations.py`):**
   - **Solusi Kasus Baris Judul `Page 2` Bocor ke Excel (mis. `Display Object Description - Basic   Page   2` pada `DSPOBJD`):** Sebelumnya, baris judul ganti halaman yang memiliki `Page <angka>` di ujung kanan sempat ikut terpotong masuk sebagai baris tabel di Excel. Kini `parse_ibmi_cl_output_table(..., clean_page_breaks=True)` dan `clean_as400_excel_rows()` menggabungkan **3 lapis deteksi aman** khusus saat ekspor ke `.xlsx`:
     1. **Adaptive Page-1 Kop Learning (`_normalize_as400_header_sig`):** Mempelajari pola seluruh baris kop/header di atas tabel Halaman 1 (mengabaikan nomor halaman, tanggal, jam, angka) sehingga berlaku otomatis untuk **semua** laporan AS/400—termasuk laporan RPG/COBOL internal berkop kustom maupun bahasa Indonesia (`HALAMAN : 2`, `AKHIR LAPORAN`).
     2. **Pola Struktural Resmi Blok Ganti Halaman IBM i:** Mendeteksi formfeed `\f` menuju pengulangan header, judul berakhiran `Page N` / `Hal N` di ujung kanan (dengan *safety guard* ketat agar baris data biasa yang teksnya memuat kata `"Web Page 2"` **tidak pernah terhapus**), kode produk OS (`5770SS1 V7R5M0...`), super-header (`------CPU------`), garis `----`/`====`, metadata bertitik `... :`, pengulangan header kolom, dan footer `* * * END OF LISTING * * *`.
     3. **Berlaku di `AS/400 CL Command` maupun `SQL (DB2)` (termasuk `SYSTOOLS.SPOOLED_FILE_DATA`):** Tabel SQL normal tanpa penanda spool AS/400 melewati filter dengan **0 false positive**.
   - **100% Khusus Excel Saja — Data Lain Tetap Utuh:** `[CL_OUT]`, ekspor `Text (.txt)` verbatim `dump:`, `CSV (.csv)`, `JSON (.json)`, `[CL_JSON]`, dan penyimpanan `Find Data` (`TempDataStore`) tetap **100% utuh apa adanya**.
2. **Opsi Centang `Clean AS/400 Page Breaks (Excel only)` & DSL `export_clean_pages` (`rpa_table_core.py`, `studio_ui.py`):**
   - Tersedia checkbox **`Clean AS/400 Page Breaks (Excel only)`** pada panel Export Excel di kartu `AS/400 CL Command` dan `SQL (DB2)` (default aktif untuk `.xlsx`; jika dimatikan, menyimpan `export_clean_pages=no` di DSL agar Excel mengekspor baris mentah apa adanya).
   - Trace log dan badge **`Excel Cleaned (-N page breaks)`** di modal Test Response melaporkan jumlah baris pembatas halaman yang dibersihkan khusus pada file `.xlsx`.
3. **Verifikasi Penuh:** Teruji **201/201 Unit Test PASS** (`Test01`–`Test72`, 0 gagal, 0 error). Modul `rpa_studio.py`, `rpa_engine_as400.py`, dan `rpa_mail_owa.py` tetap **100% identik SHA-256** dengan `v22.29` (zero regression).

---

## Pembaruan Utama v22.29 Final (Shared In-Memory Temp SQLite Store + Kartu `Find Data` Zero-Loop & Built-In Extract + Blocking Play Console Overlay + Zero-Spinner Validated Numeric Inputs)

1. **1 Shared Temporary SQLite In-Memory Output Store per Run (`TempDataStore` di `rpa_integrations.py`, `rpa_engine_as400.py`, `rpa_studio.py`):**
   - **Bukan 1 DB per Kartu — Cukup 1 DB `:memory:` Bersama per Run:** Seluruh hasil kartu integrasi (`AS/400 CL Command`, `SQL (DB2)`, `MFT / SFTP`, `HTTP Request`, `TCP Socket`) otomatis tersimpan terindeks ke 1 SQLite `:memory:` per sesi Run (dan *cache* LRU berbatas 20 dataset pada Designer Live Test).
   - **100% Bebas Kebocoran RAM di dalam `[LOOP]`:** Setiap pengulangan loop menimpa dataset bernama sama secara *replace-in-place* (`DELETE` + `executemany` dalam 1 transaksi atomik) sehingga memori konstan O(1), dan koneksi selalu ditutup di blok `finally:` akhir Run.
   - **Auto-Sequenced ID Deterministik + Custom `Temp Name` Live Sync:** Setiap kartu integrasi otomatis diberi nama berurutan (`CL_1`, `CL_2`, `SQL_1`, `MFT_1`, `HTTP_1`, `TCP_1` — kartu yang di-disable tetap menjaga urutan agar tidak menggeser nomor kartu lain; `sql_exec` mode kontrol grup dilewati). User juga dapat mengisi **`Temp Name (Optional)`** (mis. `DATA_LOCK`) yang seketika memperbarui badge `Temp: DATA_LOCK` dan seluruh dropdown kartu `Find Data` (termasuk auto-migrasi referensi saat diganti nama).
   - **Opsional Simpan ke File `.db` (`save_temp_db: yes`):** Default 100% di RAM (`:memory:`, nol file sampah). Bila user mencentang **`Save Temp Data Store (.db)`** di Tab Run / Config Settings, engine melakukan *atomic SQLite backup* ke `logs\temp_db\*.db`, mengisi `[TEMP_DB_FILE]`, dan menyertakannya ke Audit Pack.
   - **Nol Antarmuka Query SQLite:** SQLite murni berperan sebagai penampung/buffer output cepat di belakang layar — user tetap 100% berurusan dengan DB2 & AS/400 saja.
2. **Aksi Inti ke-26 — Kartu `Find Data` (`find_data:`) Zero-Loop + Extract Data Rules Bawaan:**
   - **Dropdown Sumber Ketat Anti-Typo:** Dropdown **`Data Source`** hanya menampilkan daftar sumber nyata yang ada di config (otomatis `CL_1`, `SQL_1`, dst. maupun custom `Temp Name`) — tidak bisa mengetik sembarang nama dan langsung divalidasi di **Pre-Flight Gate**.
   - **Pencarian Instan `< 5 ms` pada Ribuan Baris:** Mendukung mode `Contains`, `Exact Line`, `Starts With`, `Ends With`, `Regex`, `Column Equals`, dan `Column Contains`, dilengkapi `Occurrence` (`First`, `Last`, `Custom #`, `All Matches`), `Row Range`, dan `Case Sensitive` — 100% parameterized query SQLite (`?`).
   - **Akses Multi-Baris Instan Tanpa Looping:** Mengeluarkan `[FIND_OK]`, `[FIND_COUNT]`, `[FIND_ROW_NUM]`, `[FIND_LINE]`, `[FIND_PREV_LINE]`, `[FIND_NEXT_LINE]`, `[FIND_ALL_LINES]`, `[FIND_JSON]`, `[FIND_ROW_1..20]`, `[FIND_LINE_1..20]`, `[FIND_COL_*]`, dan `[FIND_R1..20_*]`.
   - **Built-In `Extract Data Rules` (`Single Row` & `All Matched Rows`) + `▶ Test & Pick`:** Potong langsung baris yang ketemu memakai aturan `pos:`, `regex:`, `between:`, `delim:`, `kv:`, `json:` — dalam mode `All Matched Rows`, setiap variabel otomatis menghasilkan `[VAR_1..N]` dan `[VAR_COUNT]` untuk seluruh baris yang cocok!
3. **Blocking Live Play Console Overlay (`#play-busy-overlay` di `studio_ui.py`):**
   - Saat menekan **Play** pada kartu integrasi, grup SQL, atau eksekusi langkah satuan di Designer, layar langsung terkunci oleh **overlay konsol eksekusi bergaya Debug** (non-dismissible, tidak bisa klik elemen lain atau tekan `Esc`, mencegah klik ganda berulang), lengkap dengan *spinner*, timer durasi real-time (`0.0s`), log proses langsung, serta tombol **`■ Stop / Cancel`** (`AbortController` / `stopRunner`).
4. **Seluruh Input Angka Bebas Panah (*Zero-Spinner Validated Text Inputs*):**
   - Seluruh **29 input `<input type="number">` / `inp.type = "number"`** di `studio_ui.py` telah dikonversi menjadi kotak teks normal (`type="text" inputmode="numeric|decimal"`) tanpa tombol panah naik-turun, dilengkapi validator delegasi global (`initNumericTextValidation()`) yang langsung memfilter huruf/karakter ilegal, memvalidasi rentang `min`/`max`, dan memberi tanda merah jika nilai di luar batas.
5. **Verifikasi Penuh:** Teruji **196/196 Unit Test PASS** (`Test01`–`Test71`, 0 gagal, 0 error). Modul `rpa_mail_owa.py` tetap **100% identik SHA-256** dengan `v22.19`–`v22.28` (zero regression).

---

## Pembaruan Utama v22.28 Final (Exact AS/400 Screen Dump untuk Export `Text (.txt)` pada Semua Kartu Integrasi + Sembunyikan Delimiter di TXT/JSON)

1. **Export `Text (.txt)` Persis Sama Seperti Layar AS/400 / `dump:` pada `AS/400 CL Command` (`rpa_integrations.py`):**
   - **Perbaikan Akar Masalah Output `.txt` Kacau & Bertanda `|`:** Sebelumnya, saat memilih format `Text (.txt)` dan mengosongkan `Delimiter`, engine memaksa `delim = "|"` / `","` dan memecah output layar AS/400 melalui parser tabel (`JOB|USER|NUMBER|...`, `|||Member|Locks||`).
   - **Solusi Verbatim `dump:`:** Saat format export adalah **`Text (.txt)`**, `execute_cl_cmd_step()` kini **selalu menulis isi layar/spool AS/400 persis apa adanya (`primary_out`)** — menjaga spasi indentasi awal baris ke-1 (`strip("\r\n")`, bukan `strip()`), banner `5770SS1`, header `Object . . . . :`, posisi kolom, dan footer `* * * * * E N D O F L I S T I N G * * * * *` **100% identik dengan tampilan `Response Body / Output Content` / `dump:`** tanpa pernah menyisipkan tanda `|` atau `,` (bahkan jika config lama masih menyimpan `export_delim="|"`).
   - Format **`Excel (.xlsx)`**, **`CSV (.csv)`**, dan **`JSON (.json)`** tetap memanfaatkan hasil deteksi tabel otomatis (`Auto-Table Grid`) sebagaimana mestinya.
2. **Berlaku Konsisten untuk Semua Data Export Integrasi (`SQL (DB2)` & `AS/400 CL Command`):**
   - **`SQL (DB2)` → `Text (.txt)`:** Ketika `Delimiter` kosong (kini default), `export_sql_result()` otomatis memakai **`_format_fixed_width_text_dump()`** untuk menghasilkan dump teks polos berkolom sejajar spasi bergaya AS/400 (**tanpa tanda `|` maupun `,`**). Tetap *backward-compatible* apabila script DSL lama secara eksplisit menentukan `export_delim=|`.
   - **`MFT / SFTP`:** Sudah mengunduh file mentah 100% apa adanya tanpa mengubah isi/format.
3. **Antarmuka Export Lebih Bersih & Bebas Salah Pilih Delimiter (`studio_ui.py`):**
   - Pada **seluruh kartu integrasi yang memiliki Export (`AS/400 CL Command` dan `SQL (DB2)`)**, kotak input **`Delimiter`** kini **otomatis disembunyikan saat memilih `Text (.txt)` atau `JSON (.json)`** — hanya tampil saat memilih **`CSV (.csv)`** (sementara `Sheet Name` hanya tampil saat memilih **`Excel (.xlsx)`**).
   - Default `export_delim` diubah menjadi `""`, otomatis dibersihkan saat beralih ke `txt`/`json`, *placeholder* ekstensi path file menyesuaikan format aktif (`.txt`, `.xlsx`, `.csv`, `.json`), dilengkapi keterangan singkat bahwa `Text (.txt)` mengekspor tampilan teks polos seperti `dump:`.
4. **Verifikasi Penuh:** Teruji **191/191 Unit Test PASS** (`Test01`–`Test70`, 0 gagal, 0 error). Seluruh 4 modul inti lain (`rpa_studio.py`, `rpa_engine_as400.py`, `rpa_table_core.py`, `rpa_mail_owa.py`) tetap **100% identik SHA-256** dengan `v22.25`–`v22.27` (zero regression).

---

## Pembaruan Utama v22.27 Final (Fix Spool Kosong `QZDASOINIT` → `QPRTJOB` + Perluasan 10 Perintah Interaktif `WRK*` ke Batch)

1. **Perbaikan Akar Masalah Output Kosong (`CL_SPOOL_COUNT = 0`) pada Sesi ODBC/JDBC `QZDASOINIT` (`rpa_integrations.py`):**
   - **Mengapa sebelumnya `DSPOBJD` sukses (`CL_OK = true`) tetapi `CL_SPOOL_COUNT = 0`?** Pada IBM i, sesi SQL/ODBC (`QZDASOINIT`) berjalan di bawah job `QUSER/QZDASOINIT` yang di-*swap* ke profil user (mis. `HEND`). Setiap kali perintah `OUTPUT(*PRINT)` (`DSPOBJD`, `WRKACTJOB`, `WRKSBSJOB`, `DSPLIB`, `DSPFD`, dll.) menghasilkan spool file, IBM i otomatis mengalihkan kepemilikan spool ke **`<jobnbr>/HEND/QPRTJOB`**, bukan ke `QUSER/QZDASOINIT` (`JOB_NAME => '*'`).
   - **Solusi Instan `< 20 ms` Tanpa Full-System Scan (`_list_current_job_spools`):**
     - Mengubah kueri utama `QSYS2.SPOOLED_FILE_INFO` menjadi **`USER_NAME => '*CURRENT', STARTING_TIMESTAMP => CURRENT_TIMESTAMP - 10 MINUTES`** (dengan *fallback* `USER_NAME => '*CURRENT' FETCH FIRST 200 ROWS ONLY` → `JOB_NAME => '*'` → `DSPJOB JOB(*) OPTION(*SPLF)` untuk IBM i 7.3-), sehingga spool di **`HEND/QPRTJOB`** maupun job aktif langsung tertangkap dalam hitungan milidetik tanpa pernah memindai seluruh AS/400.
     - **Diff 3-Tuple `(name, num, qualified_job)`:** Membedakan spool baru meski memiliki nama & nomor sama (`QPRTOBJD #1`) di job `QPRTJOB` yang berbeda, lalu meneruskan `QUALIFIED_JOB_NAME` (mis. `222222/HEND/QPRTJOB`) yang tervalidasi ketat regex ke `SYSTOOLS.SPOOLED_FILE_DATA` dan fallback `CPYSPLF`.
     - **Diagnostik Transparan (Tidak Pernah Diam):** Trace log kini menampilkan `job=<QUALIFIED_JOB_NAME>` untuk setiap spool tertangkap, serta menulis pesan `[WARN]` detail apabila spool terdeteksi namun gagal dibaca.
2. **Perluasan Kamus Offline Pengalihan Perintah Interaktif `*INTERACT` → Batch (`translate_interactive_cl_to_batch`):**
   - Sekitar ~95% perintah CL IBM i (`WRKACTJOB`, `WRKSBSJOB`, `WRKUSRJOB`, `WRKSPLF`, `WRKOUTQ`, `WRKJOBQ`, `WRKJOB`, `WRKOBJLCK`, `WRKSYSSTS`, `DSPLIB`, `DSPFD`, `DSPFFD`, `DSPOBJD`, `DSPLIBL`, `CPYF`, `CLRPFM`, `SBMJOB`, `CALL`, dll.) berjalan **100% langsung di mode batch tanpa kamus**.
   - Untuk perintah `WRK*` yang memang dikunci IBM i khusus layar interaktif 5250 (`CPD0031`), kamus offline diperluas mencakup **10 perintah paling umum**: `WRKOBJ`, `WRKLIB`, `WRKUSRPRF`, `WRKOBJPDM`, `WRKMBRPDM`, ditambah **`WRKLIBPDM`**, **`WRKJOBD`**, **`WRKMSGQ`**, **`WRKDTAARA`**, dan **`WRKAUTL`** (otomatis membedakan wildcard `*` → `DSPOBJD` vs objek tunggal → `DSPJOBD`/`DSPDTAARA`/`DSPAUTL`).
3. **Verifikasi Penuh:** Teruji **188/188 Unit Test PASS** (`Test01`–`Test69`, 0 gagal, 0 error). Seluruh 5 modul lain (`rpa_studio.py`, `rpa_engine_as400.py`, `rpa_table_core.py`, `studio_ui.py`, `rpa_mail_owa.py`) tetap **100% identik SHA-256** dengan `v22.25`–`v22.26` (zero regression).

---

## Pembaruan Utama v22.26 Final (Fix Hang AS/400 CL Command + Zero Full-System Spool Scan + Auto-Translate `WRKOBJ`→`DSPOBJD` & Interactive `WRK*`)

1. **Perbaikan Total Penyebab Hang & `[SQL0206]` pada Kartu `AS/400 CL Command` (`rpa_integrations.py`):**
   - **Perbaikan Nama Kolom Resmi `QSYS2.SPOOLED_FILE_INFO`:** Mengganti `FILE_NUMBER` / `JOB_NAME` menjadi **`SPOOLED_FILE_NUMBER`** dan **`QUALIFIED_JOB_NAME`** pada `TABLE(QSYS2.SPOOLED_FILE_INFO(JOB_NAME => '*'))`, sehingga menghilangkan error `[SQL0206] Column or global variable FILE_NUMBER not found` pada IBM i 7.4 TR6 / 7.5.
   - **Penghapusan Total Full-System Spool Scan (`QSYS2.OUTPUT_QUEUE_ENTRIES_BASIC`):** Menghapus seluruh kueri ke `QSYS2.OUTPUT_QUEUE_ENTRIES_BASIC` yang sebelumnya memindai ratusan ribu spool file di seluruh AS/400 selama bermenit-menit.
   - **Fallback Universal Instan `< 50 ms` Khusus `JOB(*)` (`_list_current_job_spools_via_dspjob`):** Untuk IBM i 7.3 dan lebih lama yang belum memiliki `QSYS2.SPOOLED_FILE_INFO`, engine otomatis menjalankan `DSPJOB JOB(*) OPTION(*SPLF) OUTPUT(*PRINT)` → `CPYSPLF FILE(QPDSPJOB) TOFILE(QTEMP/RPASPLLS) JOB(*) SPLNBR(*LAST) MBROPT(*REPLACE)` → parsing daftar spool milik job sendiri saja → otomatis menghapus `QPDSPJOB` sementara (`DLTSPLF`) dan membersihkan `QTEMP/RPASPLLS`.
2. **Perbaikan Error `[CPD0031]` & `Keyword OUTPUT not valid` pada `WRKOBJ` dan Perintah Interaktif `WRK*` Lainnya (`translate_interactive_cl_to_batch`):**
   - Di IBM i, perintah `WRKOBJ` bersifat *interactive-only* (`*INTERACT`, khusus layar 5250) dan tidak memiliki parameter `OUTPUT(*PRINT)`, sehingga selalu ditolak dengan `CPD0043` / `CPD0031 Command WRKOBJ not allowed in this setting` pada sesi SQL/ODBC (`QZDASOINIT`).
   - Engine kini **otomatis menerjemahkan** perintah interaktif populer ke padanan resmi mode *batch* IBM i (tetap menampilkan log transparan):
     - `WRKOBJ USRLIBSM6/YIDS01PF` / `WRKOBJ OBJECT*` → **`DSPOBJD OBJ(...) OBJTYPE(*ALL) DETAIL(*BASIC) OUTPUT(*PRINT)`** (hasil `QPRTOBJD` otomatis terdeteksi sebagai tabel!)
     - `WRKLIB USRLIB*` → **`DSPOBJD OBJ(QSYS/USRLIB*) OBJTYPE(*LIB) DETAIL(*BASIC) OUTPUT(*PRINT)`** (`WRKLIB *LIBL` → **`DSPLIBL OUTPUT(*PRINT)`**)
     - `WRKUSRPRF HEND*` → **`DSPOBJD OBJ(QSYS/HEND*) OBJTYPE(*USRPRF) DETAIL(*BASIC) OUTPUT(*PRINT)`** (`WRKUSRPRF HEND` → **`DSPUSRPRF USRPRF(HEND) TYPE(*BASIC) OUTPUT(*PRINT)`**)
     - `WRKOBJPDM` → **`DSPOBJD ... OUTPUT(*PRINT)`**, `WRKMBRPDM` → **`DSPFD ... TYPE(*MBRLIST) OUTPUT(*PRINT)`**
   - Untuk perintah interaktif lain yang tetap mengembalikan `CPD0031`, pesan error kini menyertakan panduan jelas bahasa Indonesia.
3. **Hardening Kompatibilitas Driver ODBC Lama (`iSeries Access ODBC Driver`) & Job Log 100% Bersih:**
   - Fallback `QSYS.QCMDEXC` kini memakai `CALL QSYS.QCMDEXC(?, 00000000XX.00000)` dengan parameter perintah tetap `?` (tanpa ekspresi `CAST(? AS DECIMAL)` di dalam `CALL` yang rawan `SQL0104`/`SQL0440` di driver ODBC lama).
   - `SYSTOOLS.SPOOLED_FILE_DATA` kini memakai `CAST(? AS VARCHAR(28))`, `CAST(? AS VARCHAR(10))`, dan integer tervalidasi untuk `SPOOLED_FILE_NUMBER` (mencegah `SQL0418`), dengan validasi ketat `QUALIFIED_JOB_NAME` sebelum `CPYSPLF`.
   - **Urutan Eksekusi Bebas Kebocoran Job Log:** Baseline spool dijalankan *sebelum* baseline ordinal Job Log, dan pembacaan Job Log dijalankan *segera setelah* perintah user selesai (sebelum query baca spool), sehingga pesan SQL internal tidak pernah bocor ke `[CL_JOBLOG]`.
   - Propagasi `timeout` kartu `cl_cmd` langsung ke koneksi ODBC/JDBC (`5–600` detik).
4. **Verifikasi Penuh:** Teruji **185/185 Unit Test PASS** (`Test01`–`Test68`, 0 gagal, 0 error). Seluruh 5 modul lain (`rpa_studio.py`, `rpa_engine_as400.py`, `rpa_table_core.py`, `studio_ui.py`, `rpa_mail_owa.py`) tetap **100% identik SHA-256** dengan `v22.25` (zero regression).

---

## Pembaruan Utama v22.25 Final (AS/400 CL Command Card `cl_cmd:` + Auto-Table Spool & Job Log + Direct Admin Force-Lock)

1. **Aksi Baru ke-25 — Kartu `AS/400 CL Command` (`cl_cmd:`) di Visual Designer (Memakai Profil Koneksi SQL/DB2 yang Sama):**
   - **Jalan Langsung Tanpa Layar 5250:** Eksekusi perintah IBM i CL apa pun yang bersifat *non-interactive* (`WRKOBJ`, `WRKSBSJOB`, `WRKACTJOB`, `DSPLIB`, `DSPFD`, `CPYF`, `CLRPFM`, `SBMJOB`, `CALL`, dll.) menggunakan **profil koneksi SQL/DB2 yang sama** dari **`4. Assets → Connections`** (via `CALL QSYS2.QCMDEXC(?)` berparameter dengan *fallback* otomatis ke `QSYS.QCMDEXC`). Workflow khusus `cl_cmd:` otomatis berjalan tanpa membuka PC5250/ACS.
   - **Kotak Perintah Polos Tanpa Preset + Konfirmasi Wajib Saat Play (0 Peringatan Saat Run):**
     - Kotak input perintah dibiarkan **polos tanpa tombol cepat/preset** agar bersih dan fleksibel untuk perintah apa saja (mendukung variabel runtime `[VAR]`).
     - **Saat Play / `Test & Pick`:** **WAJIB** muncul dialog konfirmasi (`#cl-cmd-confirm-modal`) menampilkan profil target dan teks perintah lengkap untuk seluruh jenis perintah sebelum dieksekusi.
     - **Saat Run (Workflow / Multi-Job / Scheduler):** Berjalan langsung di *background* **tanpa peringatan atau pop-up konfirmasi** (`Pre-Flight` tidak memberi *warning* pada perintah CL apa pun).
   - **Penangkapan Otomatis Spool Output + Job Log + Auto-Retry `CPD0043`:**
     - Otomatis menambahkan `OUTPUT(*PRINT)` untuk perintah `WRK*`/`DSP*`/`PRT*` bila user belum menulis `OUTPUT(...)`, dan otomatis mengulang tanpa `OUTPUT(*PRINT)` apabila IBM i mengembalikan `CPD0043`/`CPD0044`.
     - Membaca **Spool File baru milik job tersebut** melalui `SYSTOOLS.SPOOLED_FILE_DATA` dengan *fallback* universal **`CPYSPLF` ke `QTEMP/RPACMDTMP`** (dilindungi validasi ketat nama spool anti-injeksi) untuk IBM i versi lama, sekaligus mengambil seluruh baris **Job Log** (`QSYS2.JOBLOG_INFO('*')` + parser `DSPJOBLOG`).
   - **Deteksi Tabel Otomatis (Spool Output & Job Log) + Visual Extract + Export File:**
     - `parse_ibmi_cl_output_table()` otomatis membersihkan *banner* halaman IBM i (`5770SS1`), footer (`* * * * * E N D O F L I S T I N G * * * * *`), header berulang antar halaman, dan baris metadata `. . . :`, lalu memetakan kolom *fixed-width* maupun bergaris pemisah menjadi tabel terstruktur; bila tidak ada spool namun Job Log terisi, `parse_ibmi_joblog_table()` otomatis menyajikannya sebagai tabel terstruktur (`[CL_TABLE_SOURCE] = "spool"` atau `"joblog"`).
     - Mengekspos variabel lengkap: `[CL_OK]`, `[CL_CMD]`, `[CL_OUT]`, `[CL_IS_TABLE]`, `[CL_TABLE_SOURCE]`, `[CL_ROW_COUNT]`, `[CL_COLS]`, `[CL_JSON]`, `[CL_COL_*]`, `[CL_R1_*..CL_R20_*]`, `[CL_JOBLOG]`, `[CL_JOBLOG_JSON]`, `[CL_MSG_ID]`, `[CL_MSG]`, `[CL_ERR]`, `[CL_EXPORT_FILE]`.
     - Modal Live Test menampilkan tab **Auto Table Grid**, tab **Job Log (Tabel + Teks)**, tab **Response & Auto Vars**, serta **Visual Pick & Extract** (`sql_cell:`, `json:`, `regex:`, dll.) dan opsi **Export Excel (`.xlsx`) / CSV / TXT / JSON**.
2. **Peningkatan Keamanan — Kunci Langsung Sesi Admin (*Direct Admin Force-Lock*):**
   - Klik tombol **`Lock Session Now`** di `Studio Settings → Admin Lock` atau klik **ikon gembok di pojok kiri bawah** kini **mengunci sesi Admin seketika** (`force_lock_admin_session()` + `_ADMIN_FORCE_LOCKED_USERS`) **meskipun Windows User ID saat ini terdaftar di daftar `admin_users`**.
   - **Proteksi Anti-Terkunci Permanen:** Sistem menolak mengunci langsung bila **Sandi Admin (`PBKDF2-HMAC-SHA256`)** belum dibuat, otomatis mengaktifkan `lock_enabled = True` jika sandi sudah ada, dan langsung menutup tab `Studio Settings` kembali ke tab `Run`. Untuk masuk kembali, cukup tekan **`Ctrl+Shift+A`** atau klik ikon gembok lalu masukkan Sandi Admin.
3. **Verifikasi Penuh:** Teruji **180/180 Unit Test PASS** (`Test01`–`Test67`, 0 gagal, 0 error). Modul `rpa_mail_owa.py` tetap **100% identik SHA-256** dengan `v22.19`–`v22.24`.

---

## Pembaruan Utama v22.24 Final (Fix Full Label Record AS/400 + Custom Studio Settings, Tampilan & Menu per Windows User ID, Admin Lock & Transfer JSON)

1. **Perbaikan Total Bug Record AS/400 (`fill:` / `fill_smart:` / `fill_row:` — Tangkap Seluruh Karakter Label Sebelum Field):**
   - **Tanpa Pemotongan Karakter Akhir (`rpa_table_core.py` & `rpa_studio.py`):** `scan_screen_form_fields()`, `_extract_subfile_row_anchor()`, dan `resolve_field_record_hint()` kini mempertahankan **seluruh karakter apa pun** hingga karakter non-spasi terakhir sebelum kotak input (termasuk `:`, `.`, `=`, `-`, angka, simbol) — sehingga label seperti `"Kode         :"` tidak lagi terpotong menjadi `"Kode"` yang bentrok dengan `"Kode Cabang  :"` pada layar yang sama.
   - **Disambiguasi Otomatis Label Kembar & Subfile:** Jika 2 field pada layar benar-benar memiliki teks label identik, recorder otomatis menghitung dan menyimpan `occurrence` (berbasis-1) ke langkah `fill:`. Pada mode `fill_row:` subfile arah `left`, jangkar teks sebelah kanan otomatis diperluas ke segmen berikutnya bila token pertama berulang di beberapa baris.
2. **Menu Baru `Studio Settings` — Kustomisasi Data Default & Pengaturan Lengkap (`data\studio_settings.json`):**
   - **New Config Defaults:** Ubah seluruh header bawaan (`mode`, `emulator`, `session`, `source_path`, `output_path`, `auth_path`, `ws_profile`, `capture_mode`, `mail_profile`, timeout/settle, skip done, backup/audit/trace) dan starter DSL `[SETUP]`/`[LOOP]`/`[END]`/`[ON_ERROR]`, dilengkapi tombol 1-klik **`Load from Current Designer Config`**.
   - **Default Subroutines (`[SUB]`):** Tambah, edit, hapus, dan aktif/nonaktifkan blok `[SUB]` bawaan yang otomatis ikut dibuat pada setiap config baru (plus tombol bintang **`★`** di daftar Subflows Designer untuk menyimpan `[SUB]` langsung ke Studio Defaults).
   - **Snippets Policy:** Kontrol apakah snippet bawaan pabrik ditampilkan di Designer atau hanya snippet buatan sendiri.
3. **Tampilan & Pilihan Menu Kustom per Windows User ID:**
   - **Deteksi Otomatis Windows User ID** (`USERNAME` / `getpass.getuser()`) ditampilkan di footer sidebar & Studio Settings, dilengkapi 1-klik **`+ Add My Windows User ID`**, pembuatan profil untuk User ID lain (mis. `OPR01`, `SPV01`, `DEFAULT`), role preset (`Developer`, `Operator Run-Only`, `Supervisor Run + Monitor`), filter **`Allowed Configs`**, dan mode **`Preview UI`** dengan banner keluar 1-klik.
   - **Pilih Menu & Tools yang Muncul per User ID:** Centang granular untuk Tab Utama (`Run`, `Designer`, `Monitor`, `Assets`, `Studio Settings`), Sub-Tab `Run` (`Single Run`, `Multi-Job`, `Scheduler`), Tools Designer (`+ Add Step`, `+ Snippet`, `Data Preview`, `Debug`, `Picker`, `Record`, `Script`, `Config Settings`, `Subflows`, `Tables`), 5 Kelompok Aksi `+ Add Step`, Sub-Tab `Assets`, serta tombol Topbar (`Ctrl+K`, Theme).
   - **Kustomisasi Visual Penuh Live per User ID:** Tema `Light`/`Dark`, palet warna cepat & color picker (Accent, Hover, Background, Surface, Panel, Text), judul & subjudul aplikasi kustom (footer Copyright tetap terjaga), UI Density (`Compact`/`Normal`/`Comfortable`), Corner Radius (`Sharp`/`Normal`/`Rounded`), ukuran font UI & Code/SQL, default landing tab, default card state, dan default toggle Screen Picker 5250.
4. **Admin Lock Opsional (`PBKDF2-HMAC-SHA256`) & Transfer Pengaturan 1 File `.json`:**
   - **Admin Lock:** Tambahkan daftar `Admin Windows User ID` (auto-unlocked) dan/atau buat **Sandi Admin** (disimpan aman dengan `PBKDF2-HMAC-SHA256` 120.000 iterasi + salt acak; tidak pernah plaintext dan tidak pernah dikirim ke browser). Buka sesi Admin sementara kapan saja via ikon kunci di kiri bawah atau shortcut **`Ctrl+Shift+A`**.
   - **Export / Import JSON Portabel:** Ekspor/impor profil user, default config, default `[SUB]`, snippet, serta (opsional) profil Connections/Email dalam 1 file `.json` (**Mode Merge / Replace All**). Seluruh password/secret otomatis dibersihkan saat ekspor, dan impor snippet dilindungi validasi anti-*path traversal*.
   - **Zero Regression pada Fitur Stabil:** `rpa_engine_as400.py`, `rpa_integrations.py`, dan `rpa_mail_owa.py` terverifikasi **100% SHA-256 identik** dengan `v22.23`.

---

## Pembaruan Utama v22.23 Final (Fix `SQL7008` Tanpa Journal di Play & Run + `LIBRARY.OBJECT` / `LIBRARY/OBJECT` + Login SQL Khusus di Assets + Named SQL Commit Groups)

1. **Perbaikan Total Error `[SQL7008]` (`SQLSTATE 55019`, reason code 3: *not journaled*) di Play maupun Run:**
   - **Mode `No Journal (WITH NC)` (`tx_mode=no_journal` / `none`):** Memperbaiki bug di v22.22 di mana `tx_mode="none"` masih berjalan dengan `use_tx=True`. Kini mode `No Journal (WITH NC)` otomatis menyetel `commit_mode="none"`, `use_tx=False`, dan menyisipkan **`WITH NC`** pada perintah `INSERT`/`UPDATE`/`DELETE`/`MERGE` (`append_ibmi_with_nc()`) baik saat **Play** (Live Test) maupun **Run** (eksekusi penuh).
   - **Auto-Fallback `SQL7008` pada Mode Normal (`Commit / Rollback (Auto)`):** Ketika menjalankan DML pada tabel AS/400 yang belum di-journal tanpa mengubah mode manual, engine otomatis mendeteksi `SQL7008` reason code 3 (`_is_db2_not_journaled_error()`) dan mengulang dengan **`WITH NC`** secara aman (termasuk di dalam multi-statement Group yang hanya mengulang mulai statement yang gagal agar tidak pernah eksekusi ganda; `Dry-Run` tetap aman tidak pernah memodifikasi DB).
2. **Dukungan Bebas Penulisan `LIBRARY.OBJECT` maupun `LIBRARY/OBJECT` (`normalize_ibmi_sql_naming()`):**
   - User dapat bebas menulis **`HENDRAONE1.CEKPF`** maupun **`HENDRAONE1/CEKPF`** di Query (`SELECT`) maupun Execute (`INSERT`, `UPDATE`, `DELETE`, `MERGE`, `CALL`, `JOIN`, sub-query, CTE).
   - Tokenizer & state-machine SQL hanya menormalisasi pemisah pada posisi nama tabel/objek sehingga operasi pembagian aritmetika (`AMT / 100`), literal string (`'A/B'`), dan komentar SQL (`-- LIB/OBJ`) **100% aman tidak pernah berubah**.
3. **Pemindahan Total Setup Login SQL ke `4. Assets → Connections` (Kartu SQL 100% Bersih):**
   - Menghapus total tombol `+ Setup Login`, `Test Login`, opsi `Direct Login`, dan input `Host / IP` / `Auth Vault` dari dalam kartu langkah `SQL (DB2)`.
   - Tombol **`+ Setup SQL Login`** kini berada secara eksklusif di tab **`4. Assets → Connections`**, sementara kartu SQL cukup memilih profil koneksi dari Assets.
4. **Manajemen `SQL Commit Group` Transparan + Indikator `Standalone` (Tetap Mendukung Commit/Rollback):**
   - **SQL Groups Overview Bar** otomatis tampil di atas daftar langkah untuk menampilkan seluruh Group beserta jumlah kartunya (mis. **`GROUP_1 (3 cards)`** + tombol **`Play Group`** sekali klik), jumlah kartu **`Standalone (Not in Group)`**, dan tombol **`+ New Group`** (modal bersih tanpa `window.prompt`).
   - Setiap kartu SQL memiliki pita warna + badge posisi (**`GROUP_1 · 1/3`**, **`2/3`**, **`3/3`** atau **`Standalone`**) serta penjelasan peran kontekstual (*Auto-Begin*, *Staged*, *Auto-Commit / Rollback semua kartu*).
   - Saat **Run** maupun **Play Group**, seluruh kartu dengan `sql_group` yang sama berbagi 1 sesi atomik (gagal 1 kartu → **Auto-Rollback seluruh kartu di Group tersebut** & lewati sisa kartu di Group tersebut), sementara kartu **`Standalone`** (bukan bagian dari Group) **tetap mendukung penuh Commit/Rollback per kartu** maupun `No Journal (WITH NC)`.

---

## Pembaruan Utama v22.22 Final (Fix `java.lang.ClassNotFoundException: com.ibm.as400.access.AS400JDBCDriver` di Java 8 + IBM ACS `acsbundle.jar` & Buang Total Pilihan Driver di UI)

1. **Perbaikan Total `ClassNotFoundException: com.ibm.as400.access.AS400JDBCDriver` pada Java 8 + `acsbundle.jar`:**
   - **Akar Masalah 1 (Java 8 Nashorn `ExtClassLoader` & `DriverManager`):** Pada Java 8, `jdk.nashorn.tools.Shell` berjalan di bawah `ExtClassLoader` sehingga `Class.forName("com.ibm.as400.access.AS400JDBCDriver")` tidak dapat melihat JAR pada `-cp`, dan `DriverManager.getConnection()` menolak driver yang dimuat `URLClassLoader`.
   - **Solusi (`_JT400_BRIDGE_NASHORN_JS` & `_JT400_BRIDGE_JAVA_SRC`):** Keduanya kini memuat JAR secara eksplisit lewat **`URLClassLoader`** (`_RPA_SQL_JAR` & `req.JAR`), menyetel `Thread.currentThread().setContextClassLoader(cl)`, lalu memanggil **`driverObj.connect(url, props)`** secara langsung (100% melewati batasan `ExtClassLoader` & `DriverManager` di Java 8 hingga Java 25).
   - **Akar Masalah 2 (Nested JAR di dalam `acsbundle.jar`):** Menambahkan **`_resolve_jdbc_driver_jars()`** berbasis `zipfile` Python murni yang otomatis memeriksa apakah `com/ibm/as400/access/AS400JDBCDriver.class` ada langsung di dalam `acsbundle.jar` / `jt400.jar`, atau terbungkus sebagai nested `.jar` di dalam `acsbundle.jar` (otomatis diekstrak sekali ke `data/jdbc/acs_jt400_driver.jar` dengan cache stamp), atau berada pada file `jt400*.jar` di folder yang sama.
2. **Antarmuka SQL 100% Zero-Choice (Cukup Input IP & Login Auth Vault):**
   - **Membuang seluruh opsi pilihan teknis** (`Driver Mode`, `ODBC DSN`, `Naming`, `JT400 / IBM ACS JAR Path`, `Java Path`, `Commitment Control`, `ODBC Driver Name`, `SQLite DB Path`, `Custom Connection String`, `Library`, `Username Override`, `Timeout`, serta `<details>` dan banner deteksi) dari modal Connection Profile SQL (`#cp-fields-sql`).
   - Pada **Modal Connection Profile SQL** maupun **Kartu `SQL (DB2)` Direct Login**, user kini hanya melihat **Host / IP (AS400 / DB2)** dan **Login (Auth Vault — User & Pass)** — seluruh pemilihan mesin koneksi berjalan 100% otomatis di background (`driver="auto"`).
   - Seluruh modul stabil sebelumnya (`rpa_studio.py`, `rpa_engine_as400.py`, `rpa_table_core.py`, `rpa_mail_owa.py`) terverifikasi SHA-256 **100% identik tidak diubah**.

---

## Pembaruan Utama v22.21 Final (Fix `[IM002/0]` Total + Zero-Config Auto-Detect Driver dari PCOMM / IBM ACS / `pyodbc` + Modal SQL Super Ringkas)

1. **Perbaikan Akar Masalah `[IM002/0] Data source name not found and no default driver specified`:**
   - Memperbaiki bug di `normalize_connection_profile()` yang sebelumnya mengisi `odbc_driver` kosong dengan teks statis `"IBM i Access ODBC Driver"` sehingga mode *Auto-Detect* terlewati (*bypass*) setiap kali klik **Test Connection** atau **Save Profile**. Kini default `odbc_driver` tetap kosong (`""`) agar deteksi otomatis selalu berjalan.
   - Memperbaiki pemindaian driver ODBC agar **ketat sesuai arsitektur Python (64-bit vs 32-bit)** menggunakan **`pyodbc.drivers()`** (bila `pyodbc` terpasang), Windows **`odbc32.dll SQLDriversW`** (`_enum_odbc_drivers_via_dll()`), dan `winreg` ber-flag `KEY_WOW64_64KEY` / `KEY_WOW64_32KEY` (tidak lagi mencampur driver 32-bit `WOW6432Node` ke proses 64-bit, dan memprioritaskan **`IBM i Access ODBC Driver 64-bit`** terlebih dahulu di Python 64-bit).
2. **Dukungan Otomatis `pyodbc` (100% Opsional) + Multi-Driver & Multi-Engine Auto-Fallback (`AutoFallbackSqlSession`):**
   - Bila **`pyodbc`** terpasang di Python Embedded (seperti proyek Anda sebelumnya), RPA otomatis memakai **`PyodbcSqlSession`** secara langsung; bila tidak terpasang, otomatis jatuh ke **`NativeOdbcSqlSession`** (`ctypes odbc32.dll`, 0 child process) dan/atau **`Jt400JdbcSqlSession`** (`acsbundle.jar` / `jt400.jar`) secara berurutan.
   - Baik `PyodbcSqlSession` maupun `NativeOdbcSqlSession` kini melakukan *multi-driver retry* otomatis pada error `IM002`/`IM003`/`IM014` (termasuk profil lama yang sempat tersimpan dengan nama driver *hardcoded*) serta mengamankan password berkarakter khusus (`;`, `{`, `}`, spasi) dengan `_odbc_quote_pwd()`.
   - `AutoFallbackSqlSession` otomatis berpindah ke mesin cadangan pada error driver (`IM002`/`IM003`/`IM014`), namun **tidak pernah menelan error autentikasi asli** (`28000` / password salah).
3. **Deteksi Otomatis `acsbundle.jar` / `jt400.jar` & Java 8–25 dari Instalasi IBM ACS / PCOMM (100% Zero-Shell & Zero-EDR-Trigger):**
   - `find_jt400_jar()` mendeteksi otomatis `acsbundle.jar` / `jt400.jar` dari folder aplikasi, lokasi standar **IBM ACS** (`ClientSolutions`, `Documents`, `Downloads`, `Desktop`, `LOCALAPPDATA`, `APPDATA`, `Users\Public`, `C:\IBM\ClientSolutions`), **PCOMM / IBM Client Access** (`jt400\lib\jt400.jar`), *read-only* Windows Registry (`ClientSolutions`, `EHLLAPI`, `App Paths\pcsws.exe`, `MuiCache`, `Uninstall`), serta shortcut `.lnk` Desktop/Start Menu (parser murni Python, 0 PowerShell, 0 `OpenProcess`, 0 recursive disk crawl).
   - `Jt400JdbcSqlSession` kini mendukung penuh **Java 8 hingga Java 25** (Java 11+: langsung `RpaJt400Bridge.java` via JEP 330; Java 8–10 JDK: kompilasi `javac` otomatis sekali; Java 8–10 JRE-only: jembatan teks polos `data/jdbc/RpaJt400Bridge.js` via `jdk.nashorn.tools.Shell`).
   - Jika belum ada driver 64-bit maupun JAR yang terpasang, RPA menampilkan pesan diagnostik Bahasa Indonesia yang jelas (termasuk mendeteksi perbedaan 32-bit vs 64-bit) alih-alih kode mentah `IM002`.
4. **Modal Connection Profile SQL Super Simpel + Status Deteksi Live (`/api/connections/sql_env`):**
   - User cukup mengisi **Host / IP (AS400 / DB2)** dan memilih **Login (Auth Vault Asset)** — seluruh opsi manual (*Library, Timeout, Driver Mode, DSN, JAR Path*) disembunyikan rapi di dalam panel lipat opsional.
   - Banner status real-time **`#cp-sql-auto-env`** langsung menampilkan driver/mesin yang otomatis terdeteksi di laptop (`GET /api/connections/sql_env`).
   - Seluruh modul stabil sebelumnya (`rpa_engine_as400.py`, `rpa_table_core.py`, `rpa_mail_owa.py`, serta TCP/HTTP/MFT dan koneksi 5250 PCOMM/ACS di `rpa_studio.py`) tetap **100% utuh dan tidak diubah**.

---

## Pembaruan Utama v22.20 Final (Hapus Total PowerShell dari Modul SQL — 100% Aman Antivirus/EDR Laptop Kantor + Dinamis PCOMM & IBM ACS)

1. **Penghapusan Total PowerShell & Shell Bawaan Windows dari Modul SQL (`rpa_integrations.py`):**
   - Menghapus **100%** pemanggilan `powershell.exe`, `-EncodedCommand`, `-ExecutionPolicy`, `cmd.exe`, `wscript`/`cscript`, path `SysWOW64`, payload binary Base64, dan pemindaian direktori rekursif (`C:\Program Files`, `%APPDATA%`) dari seluruh modul SQL agar **Antivirus / EDR laptop kantor tidak pernah memblokir atau menghapus `RPA_AS400_Studio.exe`**.
   - **Seluruh koneksi stabil sebelumnya tidak disentuh sama sekali** (`rpa_studio.py`, `rpa_engine_as400.py`, `rpa_table_core.py`, `rpa_mail_owa.py`, serta TCP / HTTP / MFT pada `rpa_integrations.py` tetap 100% identik dan stabil).
2. **Driver Utama Windows: Native In-Process `odbc32.dll` (`NativeOdbcSqlSession` — 0 Child Process, 0 File Temp):**
   - Berkomunikasi langsung dengan Windows ODBC API (`ctypes.WinDLL("odbc32")`) di dalam proses Python itu sendiri — **tanpa menjalankan proses eksternal sama sekali** dan **tanpa menulis file sementara ke disk**.
   - Mendeteksi secara dinamis driver ODBC yang terpasang di laptop melalui Registry `ODBCINST.INI`: mendukung **keduanya — PCOMM (`Client Access ODBC Driver` / `iSeries Access ODBC Driver`) maupun IBM ACS (`IBM i Access ODBC Driver` / `IBM i Access ODBC Driver 64-bit`)**, baik DSN-less (`Host / IP + Login Vault`) maupun Windows DSN.
   - Mendukung penuh `Query (SELECT)`, `Execute (INSERT / UPDATE / DELETE)`, *parameterized binding*, serta `Group Control` (`Begin Group` / `Commit Group` / `Rollback Group`) dengan `SQL_ATTR_AUTOCOMMIT` dan `SQLEndTran`.
3. **Mode Dinamis Sekunder / Eksplisit: `JT400 / IBM ACS JDBC` (`Jt400JdbcSqlSession`):**
   - Mendukung koneksi langsung ke IBM i DB2 melalui **`jt400.jar`** atau **`acsbundle.jar`** (bawaan **IBM ACS**) menggunakan jembatan Java teks polos (`data/jdbc/RpaJt400Bridge.java`, dijalankan langsung via `java -cp <jar> RpaJt400Bridge.java`, tanpa blob binary terkompresi di dalam `.exe`).
   - Deteksi path jar hanya mengecek lokasi eksplisit yang aman (folder aplikasi, `lib/`, `drivers/`, dan folder standar `IBM\ClientSolutions\acsbundle.jar` tanpa *recursive disk crawling*).
   - Pada mode **`Auto`**, Windows otomatis memakai **Native ODBC DLL (PCOMM / IBM ACS)** bila driver/DSN tersedia, dan otomatis beralih dinamis ke **JT400 / `acsbundle.jar`** bila driver ODBC tidak ada namun `jt400.jar`/`acsbundle.jar` + Java tersedia.

---

## Pembaruan Utama v22.19 Final (Fix `[WinError 5]` Laptop Kantor + Kartu SQL Simpel + Login IP/Auth Vault Langsung di Kartu + Istilah 100% General `Group Control`)

1. **Perbaikan `[WinError 5] Access is denied` pada Laptop Kantor Terkunci AppLocker/EDR:**
   - Worker ODBC PowerShell *in-memory* (`_build_ps_inmem_args` di `rpa_integrations.py`) kini meluncurkan **`C:\Windows\SysWOW64\WindowsPowerShell\v1.0\powershell.exe`** dengan argumen minimal **`-NoProfile -EncodedCommand`** (identik dengan worker PCOMM & OWA yang stabil, **tanpa** `-ExecutionPolicy Bypass` dan **tanpa** file `.ps1` sementara di disk).
   - Dilengkapi **Auto-Fallback `SysWOW64` → `System32`** otomatis jika terjadi `PermissionError` (`WinError 5`) atau perbedaan arsitektur driver ODBC 32-bit/64-bit (`IM014` / `IM002`).
2. **Validasi Login Sebelum Jalan + Form Login (IP & Auth Vault) Langsung Terlihat di Kartu SQL:**
   - Baris **`Server / Login (DB2)`** + tombol **`+ Setup Login`** + tombol **`Test Login`** kini tampil langsung di bagian atas kartu `SQL (DB2)` — tidak lagi tersembunyi di dalam *Advanced Options*.
   - Saat memilih **`Direct Login (IP + Auth Vault)`**, input **`Host / IP (AS400)`**, **`Login (Auth Vault)`**, dan **`Library (Optional)`** langsung muncul di kartu.
   - Jika `Host / IP` atau `Login (Auth Vault)` belum diisi, RPA langsung menampilkan pesan jelas (`SQLSTATE: LOGIN_REQ`) sebelum menyalakan worker PowerShell.
3. **Kartu `SQL (DB2)` Jauh Lebih Ringkas & 100% General (`Group Control`):**
   - Menghapus pengaturan berlebih di kartu (`Insert Snippet...`, `Variable Binding`, `Driver Override`, `Override ODBC DSN`, `SQLite DB Path`, dan banner teks panjang) sehingga kartu fokus pada: **Mode SQL → Login Server → Kotak SQL → Export (opsional tersembunyi)**.
   - Menghapus seluruh kata *"Transaction"* / *"transaksi"* dari antarmuka dan pesan log, diganti istilah 100% general: **`Query (SELECT)`**, **`Execute (INSERT / UPDATE / DELETE)`**, dan **`Group Control (Begin / Commit / Rollback)`** (`Begin Group` / `Commit Group` / `Rollback Group`). Tetap *backward-compatible* penuh dengan script lama.

---

## Pembaruan Utama v22.18 Final (General SQL DB2 Action + Persistent Multi-Card Group Commit/Rollback + Interactive Data Grid & 4-Format Export)

1. **1 Kartu Terpadu `SQL (DB2)` (`sql_exec:`) yang 100% General (User Bebas Menentukan Script & Mode Group):**
   - Menambahkan aksi inti ke-24 (`SQL (DB2)`) di kelompok **Integrations (TCP / HTTP / MFT / SQL)** dengan 3 mode bersih:
     - **`Query (SELECT)`**: Guard *Read-Only* otomatis, mendukung `Max Rows`, *Auto-Variables* baris pertama (`[SQL_COL_<COL>]`), akses langsung per sel (`[SQL_R<1..20>_<COL>]` & fungsi ekspresi `sql_cell([SQL_JSON], row, "COL")`), **`For Each (JSON)`** di atas `[SQL_JSON]`, Extract Rules `sql_cell:ROW,COL` (termasuk `*` vertikal), serta opsi **`Export Result to File (Optional)`** yang **tersembunyi by default** agar kartu tetap ringkas (format `xlsx` aman *leading zero*, `csv` UTF-8 BOM, `txt` tab-delimited, `json` → `[SQL_EXPORT_FILE]`, tercatat otomatis di `@ARTIFACTS`).
     - **`Execute (INSERT / UPDATE / DELETE)`**: Mendukung *multi-statement* (`;`), *Auto-Rollback* otomatis bila ada error, deteksi perintah berbahaya (*UPDATE/DELETE tanpa WHERE*, *DROP/TRUNCATE*), **dialog konfirmasi wajib saat Live Test** (`Test Dry-Run (Rollback)` vs `Execute & Commit`), serta diagnostik detail `[SQL_OK]`, `[SQL_AFFECTED]`, `[SQL_TX_STATUS]`, `[SQL_SQLSTATE]`, `[SQL_SQLCODE]`, dan `[SQL_ERROR]`.
     - **`Group Control (Begin / Commit / Rollback)`**: Sesi DB2 persisten (`SqlSessionManager`) sehingga **5 kartu SQL terpisah maupun 100+ iterasi loop** berbagi 1 sesi Group yang sama (sukses semua → **Commit Group**; gagal satu → **Rollback Group** seluruhnya), dilengkapi **Anti-Lock Auto-Rollback** otomatis di blok `finally:` engine jika workflow berhenti mendadak.
2. **Koneksi IBM i / AS400 DB2 via ODBC (In-Memory PowerShell, 100% Offline & AppLocker-Safe):**
   - Connection Profile baru jenis **`DB2 / SQL`** (`IBM i Access ODBC Driver` / *Auto-Detect* / *DSN* / *Local SQLite*) dengan kredensial terenkripsi DPAPI Windows (`_RPA_SQL_PWD` dikirim via *environment variable*, tidak pernah tertulis di *connection string* maupun log) dan eksekusi *in-memory* tanpa file `.ps1` sementara.
   - Workflow yang hanya berisi `sql_exec:` berjalan mandiri tanpa perlu membuka emulator layar 5250.
3. **Editor SQL Bernomor Baris & Interactive Data Grid di Live Test (`studio_ui.py`):**
   - Editor SQL dengan *line-number gutter*, tombol **Format** & **Expand**, serta autocomplete variabel `[` / `Ctrl+Space`.
   - Hasil Live Test Query menampilkan **SQL Data Grid** interaktif (*sticky header*, *filter*, klik *header* kolom → salin `[SQL_COL_*]` / `[ROW_*]` atau tambah Extract vertikal; klik sel → salin `[SQL_R<N>_*]` / `sql_cell(...)` atau langsung tambahkan ke Extract Rules kartu).

---

## Pembaruan Utama v22.17 Final (MFT Anchor-First Dual Download + Dynamic Download-Only Card + IFS Keep/Delete/Move)

1. **Unduh File Anchor Duluan, Lalu File Aslinya (Kedua File Terunduh ke Lokal):**
   - Ketika file anchor/penanda (misal `xyzO*`) muncul di folder IFS, engine `execute_mft_sftp` kini **mengunduh file anchor terlebih dahulu** ke `Local Output Folder` dan mengisi variabel **`[MFT_READY_FILE]`** (nama file) serta **`[MFT_READY_PATH]`** (path lengkap lokal), lalu **mengunduh file data aslinya** (`xyz*` → `[MFT_OUT_NAME]`, `[MFT_OUT_FILE]`, `[MFT_CONTENT]`).
   - Kedua file terunduh lengkap ke lokal dan tercatat di `artifacts` runner (`@ARTIFACTS` / Audit Pack). Jika berada di folder yang sama (misal `wait_pattern="xyz*"` dan `ready_pattern="xyzO*"`), file anchor otomatis dikecualikan saat mencocokkan file output sehingga kedua file tidak pernah tertukar.
2. **Kartu `MFT / SFTP` Dinamis & Tidak Penuh Sesak (Khusus Mode Download):**
   - Kotak pengaturan Anchor/Ready File kini **tersembunyi secara default** di balik satu baris centang ringkas **`Use Anchor / Ready File (Optional)`**, dan **hanya tampil di mode download** (`Send & Wait` dan `Wait & Download`; tidak muncul di `Upload Only`).
   - Pengaturan `Stable Size Wait (s)` dipindahkan rapi ke `Advanced Options` agar tampilan kartu default tetap lega dan mudah dipindai.
3. **Opsi Keep / Delete / Move IFS Terintegrasi untuk Kedua File:**
   - Default **`Anchor Action on IFS`** kini **`Same as Output (Keep / Delete / Move)`** sehingga opsi `After Download (IFS)` (`Keep on IFS` / `Delete from IFS` / `Move to Archive Dir`) langsung berlaku konsisten untuk file anchor maupun file output — dan tetap dapat diatur berbeda secara individual (`Keep` / `Delete` / `Move`) jika dibutuhkan.

---

## Pembaruan Utama v22.16 Final (Optional MFT Ready / Trigger File Pattern `*` + Strict Anti-Partial & 0-Byte Guard)

1. **Optional Ready / Trigger File Pattern (`ready_pattern`, mendukung beda nama, wildcard `*`, variabel `[VAR]` & lintas folder):**
   - Kartu **`MFT / SFTP`** (mode `Send & Wait` dan `Wait & Download`) kini dilengkapi kotak bersih bertajuk **`File Readiness & Anti-Partial Guard`** yang bersifat **opsional**.
   - Jika **`Ready / Trigger File Pattern (*, optional)`** diisi (misal `DONE_[BATCH]*.ok`, `FLAG_*.trg`, atau bahkan folder berbeda seperti `/ifs/flags/DONE_*.ok`), RPA **menunggu file penanda tersebut muncul terlebih dahulu** sebelum mengunduh file data utama (`wait_pattern`).
   - Di mode `Send & Wait` + `Only Newer = Yes`, folder penanda juga di-snapshot sebelum upload agar file penanda lama tidak memicu *false-positive*. Jika berada di folder yang sama dan `wait_pattern="*"`, file penanda otomatis dikecualikan agar tidak pernah keliru diunduh sebagai file data.
   - Nama file penanda yang cocok otomatis tersimpan ke variabel **`[MFT_READY_FILE]`** (otomatis muncul di autocomplete `[` / `Ctrl+Space`, Auto-Vars kartu, dan Pre-Flight AST), serta tersedia opsi **`Ready File Cleanup`** (`Keep Ready File` / `Same as Output (Delete / Move)`) di Advanced Options.
2. **Strict Anti-Partial & Zero-Byte Protection (`stable_sec`, `allow_empty`, `wait_timeout=0`):**
   - **`Stable Size Wait (s)`** (default `Auto` = mengikuti `Poll Interval` hingga 3 detik penuh, bukan lagi 0,4 detik): file data hanya diunduh setelah ukurannya **tetap tidak berubah** selama durasi stabil penuh di minimal 2x scan berturut-turut.
   - **Tolak File 0 Byte secara default** (`Allow 0-Byte File = No`): mencegah pengunduhan file kosong yang baru dibuat server AS/400 sebelum selesai diisi (bisa diizinkan lewat Advanced Options bila memang ada laporan 0 byte yang sah).
   - **Auto-Skip File Sementara:** otomatis mengabaikan file `.tmp`, `.part`, `.crdownload`, `.filepart`, `.writing`, `.inprogress`, `.partial` saat wildcard `*` kecuali pola memintanya secara eksplisit.
   - **Larangan Ambil File Setengah Jadi Saat Timeout:** apabila batas waktu habis sementara file penanda belum muncul, ukuran file masih bertambah, atau file masih 0 byte, langkah **GAGAL aman** dengan pesan diagnostik spesifik tanpa mengunduh file setengah jadi. Mendukung **`Wait Timeout = 0`** untuk menunggu tanpa batas waktu hingga file siap atau tombol Stop ditekan.

---

## Pembaruan Utama v22.15 Final (Universal Auto-Detect Variable Autocomplete untuk Extract, For Each & Semua Aksi Penghasil Variabel)

1. **Deteksi Otomatis Variabel dari SEMUA Aksi Penghasil Variabel (`collectStepProducedVars`):**
   - **Extract Data Rules (`tcp_send`, `http_req`, `mft_sftp`):** Setiap aturan extract baru langsung terdeteksi otomatis (`[VAR]`), dan untuk aturan multi-baris (`pos:1-*`, `pos:2-5`, `xml:...#lines`, `json:...#lines`, `json_find:...|all`) otomatis menambahkan **`[VAR_COUNT]`** dan **`[VAR_1]`** ke daftar autocomplete, Variable Chips, serta Condition Builder (`If / Else` & `While`).
   - **`For Each` (`for_each:`):** Otomatis mendeteksi **`[PREFIX_INDEX]`**, **`[PREFIX_TOTAL]`**, **`[PREFIX_LINE]`**, **`[PREFIX_JSON]`**, seluruh kolom **Fixed-Width** (`KOL5=5,2 | NO=1,4` → **`[PREFIX_KOL5]`** & **`[KOL5]`**), seluruh kolom **Delimiter** (`[PREFIX_COL_COUNT]`, `[PREFIX_NAME]`, `[NAME]`, `[PREFIX_1..N]`, `[PREFIX_COL_1..N]`), serta **Smart Nested JSON Key Discovery** (ketika Live Test pernah dijalankan, key objek JSON seperti **`[CUST_name]`**, **`[CUST_accounts]`**, hingga nested **`[ACC_status]`** otomatis terbaca ke autocomplete).
   - **Seluruh Aksi Lain & Live Test:** `Read Screen` (`read`, `read_near`), `Variable` (`var`), `Operator Dialog` (`ask`), `Lookup Table` (`gets` + `target`), `Raw DSL`, serta variabel hasil **Live Test (`▶`)** (`[HTTP_JSON_*]`, `[TCP_XML_*]`, `[MFT_JSON_*]`) langsung masuk otomatis tanpa ketik manual.
2. **Smart Autocomplete `[` + `Ctrl+Space` & Ranking Prioritas:**
   - Cukup ketik **`[`** (atau tekan **`Ctrl+Space`**) di kotak input mana saja (Editor maupun Modal) — variabel buatan user (**`EXTRACT`**, **`LOOP`**, **`VAR`**, **`LIVE`**, **`EXCEL`**) selalu tampil paling atas dengan badge warna kontras (Dark & Light Mode) sebelum variabel sistem (`SYS`).
   - Pencarian memprioritaskan kecocokan awalan (*prefix match*), menampilkan hingga 30 saran yang bisa di-scroll dengan panah atas/bawah + Enter/Tab, dan mencegah kurung ganda `]]`.
3. **Bar `Auto-Vars` Langsung di Kartu Extract & `For Each` (Live Update):**
   - Kartu `TCP Send` / `HTTP Request` / `MFT / SFTP` (Extract Data Rules) dan kartu `For Each` kini menampilkan deretan chip **`Auto-Vars`** secara *real-time* saat mengetik — cukup klik chip untuk langsung menyisipkan atau menyalin `[VAR]` tanpa takut lupa nama variabel.
4. **Sinkronisasi Pre-Flight & AST Extractor (`rpa_table_core.py` & `rpa_studio.py`):**
   - `extract_ast_variables()` dan Pre-Flight Mode NONE kini mengenali penuh variabel hasil `extract` (`[VAR]`, `[VAR_COUNT]`, `[VAR_N]`), `for_each` (fixed `|`, delim, dan dynamic JSON prefix `[CUST_*]`), `lookup.target`, `raw`, serta langkah di blok `[END]` agar tidak pernah muncul peringatan palsu "kolom tidak ditemukan di Excel".

---

## Pembaruan Utama v22.14 Final (Fix Designer Play Excel + Excel Vertical Auto-Shift + Multi-Row Extract 2D Picker + Nested JSON + For Each Loop)

1. **Fix Designer Play (`[SETUP]` / `Save Data`) Excel Output & UTF-8 Live Logs:**
   - Saat klik tombol **Play (`▶`)** di Visual Designer dengan `source_path` dan `output_path` keduanya terisi (mis. `data\data.xlsx`), `build_debug_runner_config` kini selalu mempertahankan `output_path` & `output_sheet` (otomatis *fallback* ke `source_sheet` bila `output_path == source_path`).
   - `_init_output_only_workbook()` kini memuat workbook `.xlsx` yang sudah ada di disk sehingga data eksisting tidak pernah terhapus/tertimpa kosong.
   - Subprocess engine memakai `PYTHONUTF8=1` dan `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` agar Live Log di Windows bersih dari karakter mojibake (``).
2. **Excel Vertical Save (`vertical=yes`, `split_lines=yes`, `sheet=`, `caption_col=`) + Auto-Shift `Insert Row` Anti-Timpa:**
   - Kartu **`Save Data`** (`save:` / `save_img:`) dan **`Capture`** (`snap:` / `snap_err:`) mendukung penulisan **Vertical (Append Down)** ke bawah dalam 1 kolom, **`Split Multi-Line`** (memecah teks multi-baris seperti `[MFT_CONTENT]` menjadi baris-baris ke bawah), **`Target Sheet`** (statis maupun dinamis seperti `sheet=[ACCOUNT]`), serta **`Caption Column` & `Caption Text`**.
   - **Auto-Shift `Insert Row` saat Excel `[LOOP]`:** ketika Baris #1 (`ACC-001`) menulis N baris/gambar secara vertikal pada sheet yang sama, engine otomatis menyisipkan baris baru di bawahnya, menggeser anchor gambar `openpyxl` + tinggi baris + seluruh referensi baris akun berikutnya (`ACC-002`, `ACC-003`), sehingga baris berikutnya tetap dibaca dan diproses utuh **tanpa pernah tertimpa**.
3. **Multi-Row Fixed-Width Extract (`pos:1-*,5,2`, `pos:2-5,5,2`) + Nested JSON Arrays (`#lines`, `json_find:...|all`) + XML `#lines`:**
   - Mendukung rentang baris bebas yang ditentukan penuh oleh user (`1-*`, `2-*`, `2-5`, `*`, `2-last-1` — tanpa penguncian header/footer di program) untuk mengambil satu kolom dari banyak baris sekaligus ke bawah.
   - Mendukung **JSON array di dalam array** (`customers[*].accounts[*].status#lines` dan `json_find:customers[*].accounts[*]|status|eq|GG|no|all`) serta **`xml:Tag#lines`**.
   - Otomatis membuat variabel pendamping **`[VAR_COUNT]`** dan **`[VAR_1..N]`**, serta 3 operator kondisi langsung di **`If / Else`**: **`Any Line =`** (`any_line_eq`), **`All Lines =`** (`all_lines_eq`), dan **`Any Line Has`** (`any_line_contains`).
4. **Mode Baru `For Each (Multi-Row Text / JSON Array)` (`for_each:`) di `Loop / Monitor`:**
   - Memproses setiap baris teks (dengan `start`/`end` bebas, `skip_empty`, parser kolom **Fixed-Width** seperti `KOL5=5,2 | NO=1,4` atau **Delimiter** `|` / `,` / `;` / `TAB`) maupun **JSON Array** (termasuk *nested* `For Each` dengan `prefix=CUST` → `prefix=ACC` looping `[CUST_accounts]` tanpa bentrok variabel).
5. **Upgrade Interactive Visual Picker (2D Multi-Row Ruler Drag & Nested JSON Picker):**
   - **Fixed-Width Text Ruler:** mendukung **blok 2D drag** (geser kanan untuk panjang + tarik ke bawah untuk banyak baris sekaligus) serta centang **`To Last Line (*)`** (`pos:1-*,col,len`) lengkap dengan *preview* nilai multi-baris.
   - **Visual JSON Picker:** otomatis memetakan array bersarang (`[*]`), menyediakan tombol **`+ All Lines`** (`#lines`) sekali klik dan pilihan **`Match Mode: All (Vertical)`** pada `Find Where`.

---

## Pembaruan Utama v22.13 Final (Stabilisasi SFTP/MFT + Fix Light Mode + Fix Extract Dropdown & Layout)

1. **Fix SFTP `list_dir` Gagal Mendeteksi File (`test.txt`) Walau File Ada & `Only Newer = No`:**
   - Parser `_parse_ls_la_entries` ditingkatkan agar mengenali format `ls -la` / `LIST` lintas server Linux, IBM i IFS, Windows OpenSSH, dan FTP: permission 10/11-karakter (`+`/`@`/`.`), nama grup berspasi (`DOMAIN\Domain Users`), tanggal ISO (`YYYY-MM-DD HH:MM:SS`), tanggal *day-first* (`12 Apr 2026`), DOS FTP LIST, symlink (`->`), serta pembersihan kode ANSI.
   - Fallback otomatis ke **`ls -1`** / **`NLST`** (`_parse_ls_1_entries`) apabila `ls -la` menghasilkan 0 entri ter-parse, dilengkapi diagnostik `last_raw_ls_sample` bila terjadi timeout.
2. **Real-Time Step-by-Step MFT Logs & Panel `Execution Trace / Activity Log`:**
   - `execute_mft_sftp` kini mencatat seluruh alur langkah berurutan (konfigurasi, snapshot pra-upload, upload, scan polling + daftar file terdeteksi, cek stabilitas ukuran, unduh, cleanup, dan parsing) lalu mengembalikannya lewat `/api/integration/test_step`.
   - Modal Live Test (`▶`) menampilkan panel **`Execution Trace / Activity Log`** agar operator dapat memantau progres & penyebab error MFT secara transparan.
3. **Perbaikan Visibilitas Light Mode + Debug Variable Inspector Interaktif:**
   - Menghapus warna putih/pucat *hardcoded* (`#fff`, `#6ee7b7`, `#7dd3fc`, `#fca5a5`, `#fde68a`) pada Debug Variable Inspector dan 6+ panel lainnya (Pre-Flight Safety Gate, Debug Watch Vars, Raw Field List, Subfile Mapper, Scan Groups, Excel Preview, Monitor, Scheduler, Auth Verify, Email Profiles, serta tag `<code>`) dan menggantinya dengan CSS theme tokens (`var(--text)`, `var(--accent)`, `var(--ok)`, `var(--amber)`, `var(--red)`).
   - **Debug Variable Inspector** kini dilengkapi kotak **Filter Live**, klik-untuk-salin `[VAR]`, counter jumlah variabel, dan indikator `(kosong)` yang jelas.
4. **Fix `Extract Data Rules` Dropdown Switching & Anti-Clipping Layout:**
   - Mengganti mode di dropdown (`Koordinat Text` ↔ `Tag XML` ↔ `Tag JSON` ↔ `JSON Array Find Where`) tidak lagi menghilangkan baris; `serializeExtractRulesList` tetap mempertahankan baris yang sedang diedit dan auto-mengisi contoh default yang valid saat berpindah mode.
   - Perbaikan CSS `.ex-rule-params` (`min-width: 0; width: 100%; box-sizing: border-box;`) dan layout **2 baris (`repeat(3, minmax(0, 1fr))`)** untuk `JSON Array Find Where` agar tidak ada input yang terpotong di dalam kartu.
5. **Kartu `MFT / SFTP` Lebih Ringkas & Kontekstual:**
   - Panel `Extract Data Rules` dan opsi `Read Output As` otomatis disembunyikan saat `Transfer Mode = Upload Only`, dan `Extract Data Rules` otomatis disembunyikan saat `Read Output As = Download File Only`.

---

## Pembaruan Utama v22.12 Final (Fixed-Width Text Ruler 10.000+ Karakter Tanpa Lag + Dropdown Extract Ringkas)

1. **Fixed-Width Text Ruler Mendukung 10.000–100.000+ Karakter (Hapus Batas 200 Kolom & 60 Baris):**
   - **Mode Wrap-100 + Pagination (0 Lag):** Baris panjang hingga puluhan ribu karakter tidak lagi terpotong di kolom 200, melainkan dibungkus rapi ke bawah per **100 kolom** (`L13 : 1`, `L13 : 101`, ..., `L13 : 10001`) dengan nomor halaman (`◀ Prev` / `Next ▶`) agar browser tetap ringan dan tanpa perlu scroll horizontal jauh.
   - **Kotak `Find & Jump` (Cari Nilai → Langsung Dapat Koordinat):** Ketik teks/nilai yang dicari (mis. `19900101` atau nomor CIF), lalu klik **`Find`** / `◀` `▶` — Ruler otomatis melompat ke halaman & posisi tersebut, menyorot teks dengan warna biru, dan langsung mengisi `Line`, `Start Col`, `Length`, serta `Preview Sample`.
   - **Tombol `Auto-Scan Fields` (Lewati Lautan Spasi Kosong):** Memindai seluruh response 10.000+ karakter secara otomatis dan mendaftar semua potongan teks non-spasi beserta `(Line, Start, Len, Sample)` dengan tombol cepat **`Jump`** & **`+ Pick`**.
   - **Auto-Scroll Saat Ketik Manual + Penanda Spasi (`·`):** Mengetik manual `Line` / `Start Col` / `Length` langsung menggeser halaman Ruler ke koordinat tersebut dengan penanda spasi samar (`·`) opsional agar batas panjang kolom langsung jelas.
2. **Dropdown `Extract Data Rules` Diringkas Menjadi 4 Pilihan Inti:**
   - Pilihan utama di kartu `TCP Send`, `HTTP Request`, dan `MFT / SFTP` kini ringkas dan fokus pada yang paling sering dipakai: **`Koordinat Text (Line / Start / Len)`**, **`Tag XML`**, **`Tag JSON (Field / Array)`**, dan **`JSON Array (Find Where)`**.
   - Opsi *legacy* (`Between Text`, `Split / Delimiter`, `Regex`) tetap didukung 100% di engine bila membuka script lama agar tidak merusak konfigurasi eksisting.

---

## Pembaruan Utama v22.11 Final (Visual Extract Builder Tanpa Syntax + Interactive Response Picker + Eksekusi Non-5250 Tanpa Emulator AS/400)

1. **Eksekusi Mandiri Tanpa Wajib Emulator AS/400 untuk Workflow/Aksi Non-5250 (`workflow_requires_5250`):**
   - Workflow yang hanya berisi aksi non-layar 5250 (seperti `TCP Send`, `HTTP Request`, `MFT / SFTP`, `If / Else`, `Variable`, `Lookup`, `Save Data`, `Zip`, `Send Email`, `Log`, dll.) kini **langsung bisa dijalankan tanpa harus membuka atau mendeteksi sesi PCOMM / IBM ACS**.
   - Berlaku menyeluruh di **Tab 1 Run**, **Preflight Validator**, **Multi-Job**, **Scheduler**, **Designer Play / Debug Workbench**, maupun **Live Test (`▶`)**. Jika workflow tetap memakai minimal 1 aksi layar 5250 aktif (`fill:`, `press:`, `wait_text:`, `read_at:`, `snap:`, dsb., termasuk di dalam `[SUB]` yang dipanggil), proteksi deteksi sesi emulator tetap berjalan otomatis.
2. **Visual Extract Builder Berbasis Pilihan Dropdown di Kartu (`Extract Data Rules` — Tanpa Hafal Syntax):**
   - Kolom `Custom Extract` teks mentah pada kartu **`TCP Send`**, **`HTTP Request`**, dan **`MFT / SFTP`** kini diganti menjadi daftar aturan terstruktur **`+ Add Extract`** dengan 7 mode pilihan langsung:
     - **`Fixed Pos (Line/Start/Len)`** — cocok untuk TCP fixed-width / ISO 8583 (pilih `Line` / `Full Stream`, `Start Col`, `Length`, opsi `Raw`).
     - **`XML Tag`** — pilih nama tag/path XML + urutan kemunculan (`#1`, `#2`, `#last`, `#count`, `#all`), termasuk dukungan fragmen XML di TCP.
     - **`JSON Field / Array`** — ambil field langsung, indeks array (`accounts[0].balance`), atau gabungan seluruh elemen (`accounts[*].id`).
     - **`JSON Array (Find Where)`** — cari elemen dalam array JSON berdasarkan syarat (`=`, `!=`, `contains`, `starts`, `ends`, `>`, `<`, `>=`, `<=`, mendukung `[VAR]`), mis. cari `accounts` yang `type = GIRO` lalu ambil kolom `balance`.
     - **`Between Text`** — ambil teks di antara penanda awal & akhir (mendukung `[VAR]`).
     - **`Split / Delimiter`** — pecah berdasarkan `|`, `,`, `;`, `Tab`, `Spasi`, atau pemisah custom lalu pilih nomor kolom (`#1`, `#2`, `last`).
     - **`Regex (Advanced)`** — tetap tersedia untuk pola khusus, dan 100% kompatibel mundur dengan syntax lama (`slice:`, `line:`, `json:`, `xml:`, `regex:`).
3. **Interactive Visual Response Picker (`Visual Pick & Extract`) di Modal Live Test (`▶`):**
   - Modal Live Test kini memiliki 2 tab: **`Response & Auto Vars`** dan **`Visual Pick & Extract`**.
   - Setelah klik **`▶`** pada kartu `TCP Send`, `HTTP Request`, atau `MFT / SFTP`, Anda dapat langsung mengklik **`+ Pick`** pada field/array **JSON** (termasuk form **`Find Where`** instan untuk array), memilih tag **XML**, atau **drag teks di Fixed-Width Text Ruler** (penggaris kolom `1..10..20..`) untuk melihat koordinat `Line / Start / Len` dan pratinjau nilai secara real-time, lalu klik **`+ Add to Card`** agar aturan langsung masuk ke kartu Designer!

---

## Pembaruan Utama v22.10 Final (Fix False-Positive Koneksi TCP & Balasan Kosong 0 Bytes)

1. **Deteksi Gagal Nyata pada `TCP Send` (`tcp_send:`) Saat Host Memutus Koneksi / Balasan 0 Bytes:**
   - Sebelumnya, bila host/simulator/firewall menerima handshake TCP lalu langsung memutus koneksi (`FIN/EOF`, 0 bytes dalam ~20ms), `execute_tcp_send` tetap mengembalikan `[TCP_OK] = True` dengan body kosong.
   - Kini selama **`Expect Reply = Yes`** (default), balasan 0 bytes / EOF atau header framing terpotong (`raw`, `len2_be`, `len4_ascii`, `crlf`, `etx`) langsung dinyatakan **GAGAL** (`[TCP_OK] = False`, `[TCP_ERR]` berisi penyebab jelas) sehingga kondisi `if: [TCP_OK] == True` di workflow selalu akurat.
2. **Validasi Sesi Aktif pada `Test Connection` Profil TCP (Bukan Sekadar Ping/Handshake):**
   - `test_connection_profile` untuk TCP kini melakukan *peer-drop probe* (`select` + `MSG_PEEK`) setelah terhubung untuk mendeteksi bila host/firewall langsung memutus atau me-reset (`FIN`/`RST`) sesi — sehingga koneksi yang mental/ditolak langsung tampil **GAGAL** dengan pesan diagnostik.
3. **Tampilan Error Tegas di Modal Live Test (`#integ-test-modal`):**
   - Saat pengujian gagal dengan body kosong, modal Live Test menampilkan badge merah **`FAILED`**, pesan **`[GAGAL] ...`** langsung di kotak *Response Body*, serta `[TCP_OK] = false` dan `[TCP_ERR]` di tabel variabel.

---

## Pembaruan Utama v22.9 Final (Kelompok 5: Integrasi TCP XML/ISO 8583, HTTP Request + Header Setup, MFT/SFTP IFS & Connection Profiles)

1. **Kelompok 5 — Integrasi Eksternal (23 Aksi Inti Terpadu dalam 5 Kelompok):**
   - **`TCP Send` (`tcp_send:`):** kirim payload **Free Text (default)**, XML, atau ISO 8583 cukup dengan **IP + Port + Payload** (mendukung variabel `[VAR]`), plus opsi lanjutan opsional (`Framing`: Raw / 2-Byte Big-Endian / 4-Char ASCII / CRLF / ETX, TLS, Encoding, Timeout, Custom Extract). Respons otomatis terisi ke `[TCP_OK]`, `[TCP_RESP]`, `[TCP_LEN]`, `[TCP_MS]`, `[TCP_ERR]`, serta auto-flatten `[TCP_XML_*]` / `[TCP_JSON_*]`.
   - **`HTTP Request` (`http_req:`):** klien HTTP/HTTPS bergaya Postman dengan **HTTP Headers Setup (Key / Value)** langsung di kartu (tombol cepat `+ JSON`, `+ XML`, `+ Form`, `+ Add Header`, otomatis digabung dengan *Default Headers* profil), **Auth Vault** (`Bearer` / `Basic` / `API Key` dari `auth.enc`), serta pemisahan status & isi respons otomatis ke `[HTTP_OK]`, `[HTTP_STATUS]`, `[HTTP_BODY]`, `[HTTP_HEADERS]`, `[HTTP_HDR_*]`, `[HTTP_MS]`, `[HTTP_ERR]`, `[HTTP_JSON_*]`, `[HTTP_XML_*]`.
   - **`MFT / SFTP` (`mft_sftp:`):** 100% berjalan otomatis di background (Windows OpenSSH `sftp.exe` + `SSH_ASKPASS` in-process tanpa `.ps1`/`.bat`, plus fallback FTPS TLS bawaan Python) tanpa perlu aplikasi tambahan (WinSCP). Mendukung 3 mode (**`Send & Wait Output`**, **`Upload Only`**, **`Wait & Download`**), pengaturan folder input/output lokal & IFS, pencocokan nama file output **wildcard `*`** (mis. `RESP_[NO_CIF]*.xml`), snapshot pra-upload anti-*clock-skew* (`only_newer`), pemeriksaan stabilitas ukuran file sebelum diunduh, proteksi *path traversal*, serta baca & parse otomatis ke `[MFT_OK]`, `[MFT_UPLOADED_FILE]`, `[MFT_OUT_NAME]`, `[MFT_OUT_FILE]`, `[MFT_CONTENT]`, `[MFT_LINES]`, `[MFT_ERR]`, `[MFT_XML_*]`, `[MFT_JSON_*]`, `[MFT_CSV_*]`.
2. **Profil Koneksi Reusable di Tab `4. Assets → Connections`:**
   - Simpan profil koneksi TCP, HTTP (lengkap dengan **Default Headers**), dan SFTP/IFS di `data/connection_profiles.json` dengan kredensial selalu merujuk alias terenkripsi `auth.enc` (tanpa password plaintext). Setiap kartu di Designer dapat memilih profil dan tetap menimpa (*override*) endpoint, header, atau folder per langkah.
3. **Live Test (`▶`) & Response Preview Inspector di Designer:**
   - Klik **`▶`** pada kartu `TCP Send`, `HTTP Request`, atau `MFT / SFTP` untuk mengeksekusi langsung dan meninjau Status Code, Response Headers, Body/Content, serta tabel seluruh `[VAR]` otomatis yang langsung tersimpan ke Debug Vars Designer (dan otomatis dikecualikan dari Generator Template Excel).

---

## Pembaruan Utama v22.8 Final (20 Aksi Inti Terpadu + Calm Step Cards + Universal `Ctrl+K` Live Quick Toggle)

1. **Antarmuka Enterprise Bersih Tanpa Nomor Versi (Zero Version in UI):**
   - Seluruh teks/badge versi dihapus dari `<title>`, sidebar kiri, footer, dan tooltip agar antarmuka tampil rapi layaknya aplikasi *enterprise* perbankan; penomoran versi (`v22.8`) tetap tercatat di paket rilis ZIP, `README.md`, `CARA_COMPILE_1EXE.txt`, serta suite & laporan hasil uji.
   - `Copyright (c) Hendrawan CBS 2026. All Rights Reserved.` tetap dipertahankan utuh di seluruh file dan footer.
2. **Penyederhanaan 38+ Perintah → 20 Aksi Inti Terpadu dalam 4 Kelompok + In-Card Mode Switcher:**
   - **Kelompok 1 — Input & Navigasi Layar (3):** `Input` (`By Label` | `Subfile Row` | `Coordinate` | `Current Cursor` + Erase/Field Exit/Auto-Mark), `Cursor` (`By Label` | `Find Text` | `Subfile Row` | `Coordinate` + opsi **`Then Press`**), dan `Press Key` (mendukung **`Repeat` 1–50** & **`Wait After`** dalam 1 kartu).
   - **Kelompok 2 — Baca & Tunggu Layar (3):** `Read Screen` (`Near Label` | `Coordinate` | **`Line 24 (Error Bar)`** | `Subfile Table` + **`Clean Output`**: `Trim` / `Digits` / `No Comma`), `Wait` (`Appear` | **`Disappear`** | `System Ready` | `Fixed Delay`), dan `Dump Text` (`Single` / `Multi-Page`).
   - **Kelompok 3 — Bukti, Data, File & Email (8):** `Mark`, `Capture` (`Normal` / `Error` + **`Save to Excel Col`** langsung tempel gambar ke Excel), `Save Data` (`Text Value` | `Embed Image`), `Variable` (tambah operasi **`Set Value`** & **`Replace Text`**), `Lookup Table`, `Zip Files`, `Send Email (OWA)`, dan `Log`.
   - **Kelompok 4 — Alur, Kontrol & Kredensial (6):** `If / Else`, `Loop / Monitor` (`While Fast` | `Do-While Fast` | `Monitor Interval`), `Call Sub`, `Flow Control` (`NEXT ROW` / `BREAK` / `PAUSE` / `STOP` / `CLOSE 5250`), `Operator Dialog` (`Info Popup` | `Choice Buttons` | **`Text Input`**), dan `Use Auth`.
   - Ganti mode langsung lewat dropdown di dalam kartu tanpa hapus-buat ulang, sambil mempertahankan nilai input yang sudah diisi.
3. **Kartu Langkah Modern & Tegas (*Calm Enterprise Cards*) + Smart Record Repeat Collapse:**
   - Garis aksen tipis 3px per kategori, chip sub-mode + ringkasan 1 baris yang tetap terbaca jelas saat kartu dilipat, serta panel **`Opsi Tambahan`** (`<details>`) yang bisa dilipat lengkap dengan badge jumlah opsi aktif.
   - Kartu **Flow Control** selalu tampil dengan badge warna tegas yang langsung terbaca saat audit: **`STOP`** (Merah), **`BREAK`** (Amber), **`NEXT ROW`** (Biru), **`PAUSE`** (Ungu), dan **`CLOSE 5250`** (Abu-abu) — tidak pernah memakai label generik `"Flow Control"`.
   - **Smart Record Repeat Collapse:** penekanan tombol non-scroll beruntun (mis. `F3` 3×) otomatis diringkas menjadi 1 kartu `press: F3 | repeat=3` tanpa mengganggu *auto-collapse* tombol scroll subfile (`PgDn`/`PgUp`/`F8`/`F7`).
4. **Universal `Ctrl+K` Search (Always-Visible Topbar + 100% UI Auto-Scanner + Live Quick Toggle `[ON/OFF]`):**
   - Bilah pencarian atas permanen (`#global-topbar` / `#btn-global-cmdk`) tampil di setiap tab untuk membuka `Ctrl+K` dalam 1 klik.
   - Auto-scanner otomatis memindai seluruh kontrol pengaturan & checkbox lintas tab (`Run`, `Monitor`, `Assets`, serta header boolean Designer) lengkap dengan breadcrumb lokasi dan sinonim Bahasa Indonesia (mis. ketik `suara` / `mute` / `alert` → langsung menemukan **`Alert Sound`**).
   - Opsi boolean dapat langsung diubah **`[ON]` / `[OFF]`** seketika dari dalam `Ctrl+K` (klik atau tekan `Enter`) atau klik tombol **`↗`** untuk lompat, membuka otomatis seluruh `<details>` induk (`openAllParentDetails`), menggulir, dan menyorot kontrol tujuan.

---

## Pembaruan Utama v22.7 Final (Clean Smart Record Mode + Zero-Delay Instant Render + `Ctrl+K` Universal Search)

1. **Clean Record Workspace (Bebas Total dari Tombol Manual Pick Mode):**
   - Saat tombol **`● Record`** aktif, seluruh tombol & panel Pick manual (`Coord/Text`, tab `Input/Read/Cursor/Mark`, `Scan Fields`, `Raw Field List`, `Field Dir`, floating Pick bar, dan toggle `Pick/Control`) otomatis disembunyikan (`#pane-picker.rec-active`) agar layar 5250 lebih lega dan bebas salah klik.
   - Hanya menampilkan **HUD Rekaman Ringkas**, **Aksi Penting Saat Rekam** (`Capture`, `Dump`, `Subfile Read`, `Wait Screen`, `Line 24`, `Mark Area`, `Bind [VAR]`, `Pause/Resume`, `Undo`, `Stop`), serta **Keypad 5250 Lengkap** (`ENTER`, `TAB`, `S-TAB`, `FLDEXT`, `NL`, `HOME`, `END`, `RESET`, `ERASE`, `PgUp`, `PgDn`, `← ↑ ↓ →`, `↻ Refresh`, dan **`F1–F24` selalu tampil penuh**).
2. **Smart Fill Auto + Deteksi Subfile Otomatis (`fill_row:` + `scroll=auto`) & Opsi `Force fill_row`:**
   - **`Smart Fill Auto` (Default):** Form/menu biasa otomatis direkam sebagai **`fill:`** (berbasis label, field password otomatis `[AUTH_PASS]`), sedangkan baris **Subfile** (terdeteksi ≥ 3 baris kolom input berulang oleh `detect_subfile_field_context`) otomatis direkam sebagai **`fill_row:`** lengkap dengan teks kunci baris (`match`), arah (`dir=left/right`), rentang baris (`rows`), dan **`scroll=auto`** (`Auto Down → Up`, `end=Bottom`).
   - **`Force fill_row`:** toggle cepat di HUD bila layar mirip subfile hanya berisi 1–2 baris data; field password tetap dilindungi agar tidak pernah berubah menjadi `fill_row:`.
   - **Auto-Match Excel Baris #1:** bila file Excel sumber sudah dimuat di Designer dan anchor baris subfile cocok dengan isi Baris #1 Excel, target `match` otomatis di-bind menjadi `[NAMA_KOLOM]`.
   - **Strip Langkah Terakhir (`#rec-last-step-bar`):** tampil langsung di bawah layar 5250 lengkap dengan tombol konversi 1-klik (`→ fill_row` / `→ fill`), `Bind Match`, serta `+Mark After` / `+Mark B/A`.
3. **Auto-Collapse Tombol Scroll Sebelum `fill_row:` (Termasuk Tombol Custom `F8`/`F7`, `F19`/`F20`, `F22`/`F23`):**
   - Jika saat merekam operator menekan `PgDn` / `PgUp` (atau `F8`/`F7`) beberapa kali untuk mencari nasabah lalu mengetik di baris subfile, `collapseTrailingScrollKeysForFillRow()` otomatis menghapus rentetan `press:` scroll redundant tersebut dan menyatukannya langsung ke kartu `fill_row: | scroll=auto` (termasuk mengisi `key_down` & `key_up` otomatis untuk tombol custom!).
4. **Live Record Marking (2 Skenario + Guard Anti-Lupa + Preview Kotak Merah Live):**
   - **Auto-Mark Field (`Mark: Off | After | B/A` di HUD + 1-Klik `+Mark After` / `+Mark B/A` di Strip Terakhir):** menempelkan `mark=after` / `mark=before_after` langsung ke langkah input saat merekam (`mark_target=row` / Full Row default untuk `fill_row:`, `field` untuk `fill:`/`fill_at:`), dilengkapi **Auto-Off Guard** yang otomatis mengembalikan `Mark` HUD ke `Off` saat menekan `ENTER`/`F1–F24` agar tidak kebablasan me-mark layar berikutnya.
   - **One-Shot `Mark Area` Drag (`#btn-rec-mark-area`):** klik 1× → drag teks/area read-only (status konfirmasi, saldo, nomor jurnal) langsung di layar 5250 → otomatis membuat `mark: text` (atau `mark: coord` untuk area angka/multi-baris) dan langsung kembali ke Record Control Mode (`Esc` = batal).
   - Seluruh Auto-Mark (`fill:`, `fill_row:`, `fill_at:`) dan `mark:` tampil langsung sebagai **kotak merah live** di layar 5250 Picker.
5. **Fix Total Delay & Instant Render Saat Record Selesai (Zero-Drop Drain + Hint Cache):**
   - **Langsung Muncul Seketika Tanpa Perlu Pindah Menu:** klik **`■ Stop Rec`** (`stopTermRecordCleanly()`) kini menunggu antrean ketikan/tombol yang masih berjalan tuntas (`flushAndDrainTermQueue()`), otomatis keluar dari mode Expand/Fullscreen, menghapus filter pencarian step yang menghalangi kartu baru, me-render ulang panel kartu langkah + daftar blok + **Code Preview** seketika, serta auto-scroll & sorot kartu terakhir (`.step-rec-flash`).
   - **Guard Target Rekaman Otomatis (`ensureValidRecordTargetSection()`):** saat mulai merekam dari halaman `Settings`, `Tables`, atau `Debug Workbench`, otomatis berpindah ke blok `[LOOP]`/`[SETUP]` yang aktif dan membersihkan `activePickerTarget` yang sudah tidak terpasang.
   - **Zero-Lag Saat Mengetik & Menekan Tombol:** melewati pembangunan ulang 1.920 `<span>` grid layar yang tidak perlu (`skipGrid: true`) dan men-debounce sinkronisasi Code Preview saat merekam, mempercepat coalescing ketikan (`20ms` → `12ms`), mem-cache deteksi field (`_record_hint_cache` per revisi layar) di backend `InteractiveTerminalManager`, serta memangkas delay settle tombol host (`70ms` → `30ms`).
6. **Pencarian Universal Full-Fitur via `Ctrl+K` (Pengaturan, Opsi, Langkah, Modul & Aset):**
   - Tekan **`Ctrl+K`** di mana saja untuk mencari dan langsung melompat ke **seluruh pengaturan** (`?` Settings: *Skip Completed / Has Image*, *Screen Activity Trace*, *Screenshot Mode*, *OWA Email*, *Folder Output*, *Timing & Hotkey*, *Auto-Launch/Close* — otomatis membuka tab Settings + accordion Advanced + sorot kontrol tujuan), **aksi & tab** (`>` Actions), **tambah langkah** (`+` Add Step dengan sinonim Indonesia/perbankan), **langkah aktif di semua blok** (`#` Workflow Steps), **daftar modul** (`@` Modules), hingga **Snippets, Auth Vault, OWA Profile, Jadwal, dan Screen Trace**.
   - Mendukung tab kategori (`Tab` untuk berpindah kategori), pencarian multi-kata berperingkat, dan navigasi penuh keyboard (`↑` `↓` `Enter` `Esc`).

---

## Pembaruan Utama v22.6 Final (Continuous 5250 Screen Activity Trace 24×80 + Auto-Diff Replay Viewer)

1. **Perekam Aktivitas Layar 5250 Terus-Menerus (`screen_trace: yes | no`, Default `no`):**
   - Cukup aktifkan 1 toggle **`Screen Trace (24×80)`** di Tab **1. Run** atau **Designer → Settings → Screen Activity Trace** untuk merekam bentuk layar 5250 (**24 baris × 80 kolom**) di setiap aksi sepanjang eksekusi (`[SETUP]`, `[LOOP]`, `[SUB]`, `[END]`, `[ON_ERROR]`).
   - **Rekam Semua Aktivitas untuk Audit & Debug Akurat:**
     - Setiap penekanan tombol host (`press: ENTER`, `F1–F24`, `PAGEDOWN`, `PAGEUP`, `RESET`, dll.) direkam berpasangan **`BEFORE` → `AFTER`** lengkap dengan waktu respon (`+Xms`) dan status OIA.
     - Seluruh langkah pengisian, baca, navigasi, dan scroll internal (`fill:`, `fill_row:`, `fill_at:`, `type:`, `type_at:`, `focus:`, `cursor_at:`, `cursor_text:`, `read:`, `read_near:`, `wait_text:`, `snap:`, `dump:`, `read_subfile:`, serta auto-scroll `PAGEDOWN`/`PAGEUP`/`RESET`) terekam lengkap beserta status **`OK` / `FAIL (reason)`** sehingga langsung terlihat titik persis kegagalan saat debugging.
     - Ketika terjadi **Row Error / Fatal Error / Emergency Stop**, engine otomatis merekam frame khusus **`ERROR`** berisi kondisi layar 24×80 tepat pada detik kegagalan.
2. **Format File Teks `.txt` Ringan + Deduplikasi Cerdas + Batas Aman (`screen_trace_max_frames`):**
   - Disimpan sebagai 1 file teks kronologis per eksekusi di `logs\screen_trace\trace_<modul>_<YYYYMMDD_HHMMSS>.txt` (~2 KB/frame, bisa langsung dibuka di Notepad / Notepad++ dan dicari dengan `Ctrl+F`).
   - Menyertakan penanda **`Δ Baris berubah: ...`** di setiap frame serta deduplikasi otomatis `(Layar identik dengan frame #NNNN)` pada frame yang tidak berubah agar ukuran file tetap hemat.
   - Dilengkapi batas aman **`screen_trace_max_frames`** (default **`5000`**, `0` = tanpa batas) agar loop tak berujung tidak pernah memenuhi disk PC kantor, serta variabel bawaan baru **`[LAST_TRACE_FILE]`** & **`[TRACE_FRAME_COUNT]`**.
3. **Keamanan Perbankan 2 Lapis (Anti-Kebocoran Password):**
   - Lapisan 1: Seluruh layar 24×80 dibaca melalui `strip_hidden_5250_chars()` sehingga seluruh field Non-Display (`DSPATR(ND)`) otomatis terhapus dari teks trace.
   - Lapisan 2: Nilai `[AUTH_PASS]` dan field berlabel password/sandi/PIN disensor otomatis menjadi `***` baik di header aksi maupun di isi layar.
4. **Screen Activity Trace Replay Viewer di Studio + Integrasi Audit Pack `.zip`:**
   - Dapat dibuka langsung dari tombol **`Screen Trace`** di Tab **1. Run**, tombol **`Screen Trace` / `Trace`** di Tab **3. Monitor**, maupun tabel **Execution History**.
   - Menyediakan navigasi frame **`First` / `Prev` / `Next` / `Last`** (mendukung panah keyboard `←`/`→`), **Auto-Highlight Diff** (menyorot baris 5250 yang berubah dibanding frame sebelumnya), filter **`Errors / Fails Only`**, pencarian teks layar/aksi, serta tombol **`Open .txt`**.
   - File `trace_*.txt` otomatis dibungkus ke dalam **Audit Pack `.zip`** pada folder `trace/` serta terkelola oleh fitur pembersihan log lama (`logs\screen_trace`).
   - Endpoint Studio baru: `GET /api/monitor/trace_list` dan `POST /api/monitor/trace_view` (dengan validasi path ketat di dalam `BASE_DIR` anti-traversal).

---

## Pembaruan Utama v22.5 Final (20 Perbaikan Bug Hasil Audit Menyeluruh — Stabilisasi Engine, Excel, DSL, OWA Mail, Studio & UI)

### A. Excel Data Engine & Integritas Data Perbankan (`rpa_engine_as400.py`, `rpa_table_core.py`, `rpa_studio.py`)
1. **Baris Kosong di Tengah Sheet Excel Tidak Lagi Memotong Sisa Data:**
   - Mengubah `break` menjadi `continue` pada pemuatan baris Excel di `DataStore.load()` (baik `openpyxl` maupun Microsoft Excel COM), `read_excel_metadata()`, dan `_validate_excel_field_specs()`. Baris data setelah jeda baris kosong kini tetap diproses dan divalidasi utuh.
2. **Evaluasi Nilai Hasil Rumus Excel (`data_only=True`) Tanpa Merusak Formula:**
   - `DataStore.load()` kini membuka pembacaan sekunder `read_only=True, data_only=True` untuk mengambil nilai hasil hitung rumus (seperti `=VLOOKUP(...)`, `=CONCAT(...)`, `=B2*2`), sementara workbook utama tetap dibuka dengan `data_only=False` agar rumus asli di Excel tetap utuh saat disimpan kembali.
3. **Preservasi Tanggal & Nomor Rekening/CIF di Excel COM:**
   - `_PS_EXCEL_READ_SCRIPT` beralih dari `$rng.Value2` ke `$rng.Value` agar tipe `[DateTime]` asli terbaca sebagai `YYYY-MM-DD` (bukan angka serial Excel seperti `45678`).
   - `_PS_EXCEL_WRITE_SCRIPT` kini menerapkan `$cObj.NumberFormat = "@"` sebelum menulis nilai string pada `cell_writes` maupun `subfile_sheets` sehingga angka nol di depan (`000123456`) dan nomor rekening/kartu 16+ digit tidak dibulatkan atau diubah menjadi notasi ilmiah.
4. **Anti-Duplikasi & Idempotensi `DataStore.flush()` Ganda:**
   - Setelah `flush()` sukses (mis. auto-flush sebelum lampiran email di `[END]` lalu flush akhir di `finally:`), `subfile_rows` dan antrean tulis COM langsung dibersihkan (`clear()`) serta `src_path` disinkronkan ke `out_path` — sehingga sheet `Subfile_Data` tidak pernah terduplikasi 2× dan hasil tidak pernah tertimpa file sumber lama.
5. **Auto-Flush Output-Only Excel (`mode: none` + `output_path`) Sebelum Email & ZIP:**
   - `_flush_store_if_referenced()` kini juga melakukan auto-flush ketika `store._output_only` aktif di `mode: none`, sehingga `@EXCEL` / `@OUTPUT` langsung terisi saat dilampirkan di `[END]`.
6. **Fallback Microsoft Excel COM pada Live Data Preview (`read_excel_preview_rows`):**
   - Panel **Data Preview** kini otomatis beralih ke `excel_com_read_workbook` bila file `.xls` / `.xlsb` atau file ber-Sensitivity Label gagal dibaca oleh `openpyxl`.

### B. OWA Web Mail Automation (`rpa_mail_owa.py`)
7. **Anti-Tabrakan Profil Edge CDP (`edge_MAIL` vs `edge_MAIL_OPS`):**
   - `_PS_INSPECT_EDGE_DIR` kini mencocokkan batas path profil dengan regex presisi (`[regex]::Escape($needle)` + boundary) menggantikan `.Contains($needle)` agar profil berawalan nama sama tidak saling salah tutup/deteksi.
8. **Verifikasi Ketat Timeout Upload Lampiran & Pengiriman Email OWA:**
   - `_attach_files_via_cdp()` kini mengembalikan `False, "ATTACH_UPLOAD_TIMEOUT"` bila unggahan belum selesai saat timeout (tidak lagi mengembalikan `True` palsu).
   - `send_email_owa()` kini memantau penutupan modal compose setelah klik Send dan mengembalikan `False, "SEND_VERIFY_TIMEOUT_COMPOSE_STILL_OPEN"` bila jendela compose tidak kunjung tertutup.

### C. Engine 5250, DSL Parser & Subfile (`rpa_engine_as400.py`, `rpa_table_core.py`)
9. **Path Windows & UNC Aman dari Pemotongan `\n` (`expand_text_newlines` & `Send-ActiveText`):**
   - Path seperti `C:\data\new_file.txt` dan `\\server\share\new\notes.txt` (termasuk di dalam body email bersama `\n` baris baru) tidak lagi rusak terpotong menjadi baris baru, sementara script multi-baris SQL (`STRSQL`) dan `{NL}` tetap berjalan 100%.
10. **Karakter Literal `[` Aman di Backend PCOMM (`Send-PcommLiteralSegment`):**
    - Teks berisi `[` (mis. `[URGENT]`, `[REF-01]`) pada backend PCOMM kini ditulis via `$script:ps.SetText(...)` + reposisi kursor sehingga tidak salah dianggap sebagai token mnemonic `SendKeys`.
11. **Perbaikan Batas Kursor `Field Exit` pada `fill_at` (`-lt` vs `-le`):**
    - Mengubah `$cp.col -le ($sc + $flen)` menjadi `$cp.col -lt ($sc + $flen)` agar pengisian teks tepat sepanjang ukuran field tidak memicu `[fldext]` ke field berikutnya.
12. **`read_subfile:` Lebih Tahan Banting (Baris/Kolom Tunggal, Anti-Loop Layar Statis, & Ekspor `out_file` CSV):**
    - Mendukung `rows="8"` dan `cols="ACC=5"` tanpa tanda `-`, menghentikan loop otomatis bila layar tidak berubah setelah `PAGEDOWN` (mencegah duplikasi 50×), serta mendukung penulisan langsung ke file CSV via `out_file` yang otomatis masuk `artifacts`.
13. **Kelengkapan Variabel Bawaan & `[SUMMARY_FILE]` Siap Pakai di `[END]`:**
    - Menambahkan `SCROLL_KEY`, `DUMP_PAGES`, `DUMP_LINES`, dan `DUMP_MATCH_COUNT` ke `BUILTIN_VARS_SET` agar tidak muncul sebagai kolom palsu di Generator Template Excel.
    - `_refresh_summary_vars(write_file=True)` kini dijalankan sebelum blok `[END]` (dan memperbarui file `summary_*.txt` yang sama saat `finally:`), sehingga `[SUMMARY_FILE]` sudah eksis dan siap dilampirkan di `send_email:` maupun `@ARTIFACTS`.
14. **Perbaikan Parser & Serializer DSL (SQL `||`, Anti-Double Backslash, `end=""` Kosong, Ekspresi Multi-Baris, & Skip `@disabled`):**
    - `_extract_trailing_pipe_opts()` hanya memecah `|` tunggal di luar tanda kutip (operator SQL `||` aman 100%) dan memakai `_unesc_dsl_quoted()` agar backslash/kutip tidak pernah berlipat ganda saat simpan/muat ulang.
    - `fill_row:` mempertahankan `end=""` eksplisit saat round-trip; `compile_expr_tokens()` meng-escape `\r`/`\n`/`\t` di dalam string `[VAR]` agar `eval_expr` tidak memicu `SyntaxError`; `extract_ast_variables()` melewati langkah `@disabled`.
15. **Auto-Mark `Before & After` Lebih Presisi + Validasi `spec=` Merata + Deteksi `STATUS` Error Deskriptif:**
    - `fill:` Multi-Slot tanpa slot aktif dan `fill:` Single-Slot dengan label tidak ditemukan di layar tidak lagi mengambil foto `Before` kosong/palsu.
    - `_exec_fill_row()` dan `_exec_fill_at()` kini memvalidasi `spec=` seperti `_exec_fill()`.
    - `save: STATUS = ...` kini menandai `[HAS_ERROR] = True` untuk status deskriptif seperti `"GAGAL - Saldo Kurang"`, `"FAIL: Timeout"`, `"ERROR_99"`, atau `"ERR01"` (konsisten dengan `retry_failed_only`).

### D. Studio Backend, Keamanan Paket & UI (`rpa_studio.py`, `studio_ui.py`)
16. **Keamanan Ekstraksi `import_module_package()` (ZIP Slip & Entri Direktori):**
    - Melewati entri folder (`info.is_dir()`), memblokir path absolut/drive Windows (`C:\...`), parent traversal (`..`), serta memverifikasi tujuan ekstraksi selalu berada di dalam `BASE_DIR`.
17. **Validasi Pre-Flight `scroll_sub` pada `fill_row:`:**
    - `_validate_steps_safety()` kini memeriksa keberadaan `[SUB]` target untuk opsi `After Scroll` pada `fill_row:` sebelum bot dijalankan.
18. **Akurasi Counter Log & Anti-Hilang Baris Log Identik (`JobInstance._ingest_log_line`):**
    - Memisahkan deduplikasi `stdout` vs `tail` sehingga baris `log:` yang sah dan identik tidak terbuang, serta menghitung `success_count`/`fail_count` per baris (bukan per `[SNAP]`, sehingga mode `Before & After` tidak menggandakan counter sukses).
19. **Deteksi Konflik Sesi & File Output pada Multi-Job Paralel (`/api/runner/start`):**
    - Menolak batch paralel apabila dua job menargetkan sesi konkret yang sama (selain `AUTO`) atau menulis ke file Excel `output_path` yang sama secara bersamaan.
20. **Perbaikan UI Subfile Mapper, Runner, Batch Queue & Multi-Job Runner (`studio_ui.py`):**
    - Subfile Mapper kini selalu memberi default `End Text = "Bottom"` (bukan `"More..."` saat dibuka di halaman pertama).
    - `buildCurrentRunnerJob()` mempertahankan `output_sheet` config pada mode Output-Only / separate output serta tidak mereset `start_row`/`end_row` mode CSV/TXT.
    - `startBatchQueue()` dan `launchMultiJobs()` memeriksa **Production Safety Gate** untuk seluruh sesi unik di batch, serta `launchMultiJobs()` mempertahankan `output_path` terpisah dan mode Output-Only (`mode: none`).

---

## Pembaruan Utama v22.4 Final (`After Scroll [SUB]` + Batas Kata Atas `Top Text` & Bawah `Bottom Text` + Fix Balik Arah `Bottom → PageUp`)

1. **Hook Dinamis `After Scroll` (`Off` | `Run [SUB]`) pada `fill_row:` Auto-Scroll:**
   - Default **`Off`** (kartu tetap ringkas tanpa elemen tambahan).
   - Saat dipilih **`Run [SUB]`** (`scroll_sub="..."`), engine otomatis memanggil `[SUB]` pilihan Anda **setiap selesai 1x aksi tombol scroll** (baik turun maupun naik), dilengkapi variabel **`[SCROLL_KEY]`** berisi tombol yang baru ditekan.
   - **Kendali Penuh & Aman Saat Reset Menu di Dalam `[SUB]`:**
     - **`break`** di dalam `[SUB]` → **langsung memutus seluruh Auto-Scroll** (dijamin tidak akan menekan tombol scroll lagi!), mengisi `[FILL_OK] = False` & `[FILL_REASON] = "SCROLL_ABORTED_BY_SUB"`, lalu lanjut ke langkah di bawah `fill_row:`.
     - **`continue`** di dalam `[SUB]` → **langsung memutus Auto-Scroll + melewati sisa langkah baris ini + lanjut ke baris Excel berikutnya** (ideal setelah `RESET_MENU_UTAMA` di tengah `[LOOP]`).
     - **`stop`** di dalam `[SUB]` → langsung menghentikan seluruh proses RPA.
2. **Penanda Batas Halaman Atas & Bawah Dinamis (`Bottom Text` & `Top Text`, Smart Word-Boundary + Multi-Kata `|`):**
   - Selain **`Bottom Text (opt)`** (`end="..."`, default `"Bottom"`), kini tersedia **`Top Text (opt)`** (`top="..."`, mis. `"Top"`, `"Page 1"`, atau `"Top|Page 1"`) untuk membatasi scroll ke atas agar tidak melampaui halaman awal.
   - Menggunakan pencocokan **batas kata utuh (*word-boundary*)** sehingga `"Page 1"` tidak salah cocok dengan `"Page 10"`/`"Page 12"` dan `"Top"` tidak salah cocok dengan `"Stop"`/`"Topup"`, serta pada Fase 2 `Auto` tidak pernah berhenti sebelum `PAGEUP` pertama bila baru turun ke `Bottom`.
   - Tampil dinamis mengikuti arah scroll: `Down Only` hanya menampilkan `Bottom Text`, `Up Only` hanya menampilkan `Top Text`, sedangkan `Auto (Down → Up)` & `Top → Down` menampilkan keduanya.
3. **Perbaikan Balik Arah `Bottom → PageUp` pada `Auto (Down → Up)` + Log `[SCROLL]` Transparan:**
   - Mengarahkan kursor kembali masuk ke baris subfile **sebelum setiap langkah `PAGEDOWN` / `PAGEUP`** (dan memilih field tengah bila `Subfile Rows` kosong agar tidak nyangkut di input filter header baris 4–5), sehingga `PAGEUP` di Fase 2 tidak pernah ditolak AS/400 setelah mencapai `Bottom`.
   - Memindai setiap halaman saat Fase 2 naik (menghapus skip `up_steps <= down_steps` yang rawan melewatkan baris pada halaman terakhir *partial* / loncatan subfile AS/400), plus menambahkan log `[SCROLL]` yang jelas untuk transisi Fase 1 → Fase 2.

---

## Pembaruan Utama v22.3 Final (Fix Auto-Capture `Before & After` pada `fill:` Single & Multi-Slot + Custom Editable Marking Labels)

1. **Perbaikan Bug `fill:` `Before & After` Tidak Auto-Capture + Dukungan Multi-Slot `fill:`:**
   - Memperbaiki typo parameter internal (`line_offset` → `line`) pada `_resolve_fill_label_rect` yang sebelumnya membuat deteksi koordinat kotak mark `fill:` gagal diam-diam (`TypeError`) sehingga capture `before`/`after` ikut dilewati.
   - Menambahkan **fallback posisi label** saat layar tidak melaporkan daftar field COM secara lengkap, memastikan capture `Before & After` tetap dieksekusi dengan andal (tidak pernah dilewati diam-diam).
   - Menambahkan dukungan **Auto-Mark (`After Only` & `Before & After`) penuh pada kartu `fill:` Multi-Slot** — seluruh slot aktif pada kartu yang sama akan langsung di-mark sekaligus sebelum & sesudah pengisian.
2. **Label Marking Dinamis yang Bisa Diubah Sendiri oleh User (`mark_label`, `label_before`, `label_after`):**
   - **`After Only`:** tampil input **`Mark Label`** (default terisi `"after"`, bisa diganti teks bebas / variabel `[VAR]`, atau dikosongkan `""` untuk kotak merah tanpa teks).
   - **`Before & After`:** tampil input **`Label Before`** (default `"before"`) dan **`Label After`** (default `"after"`) yang keduanya bisa diubah bebas (mis. `LAMA` / `BARU`, `PRE [ID]` / `POST [ID]`, atau dikosongkan) dan otomatis dipakai juga sebagai tag nama file screenshot unik.
   - Tersedia merata dan tampil dinamis (hanya muncul saat `Auto-Mark` ≠ `Off`) pada **`fill:`** (single & multi-slot), **`fill_row:`**, dan **`fill_at:`**.

---

## Pembaruan Utama v22.2 Final (Mode Tombol Custom Auto-Scroll Dinamis: `F8`/`F7`, `ENTER`, `F19`/`F20`, dll.)

1. **Custom Scroll Keys Dinamis di `fill_row:` (`key_down` & `key_up`):**
   - Saat **`Subfile Scroll`** aktif (`Auto` / `Down Only` / `Up Only` / `Top → Down`), tersedia pilihan **`Scroll Keys`**:
     - **`Default (PageDown / PageUp)`** *(default — tidak memunculkan dropdown tambahan, tampilan tetap bersih)*
     - **`Custom Keys`** *(hanya muncul jika dipilih!)* — menampilkan pilihan tombol **`Next / Down Key`** dan/atau **`Prev / Up Key`** secara dinamis sesuai arah scroll yang aktif (mendukung seluruh tombol AS/400 seperti `F8`/`F7`, `ENTER`, `F19`/`F20`, `F22`/`F23`, `PAGEDOWN`/`PAGEUP`, dll.).
   - Contoh DSL: `fill_row: "[NO_CIF]" = 2 | dir=left | rows=6-18 | scroll=auto | key_down=F8 | key_up=F7`.

---

## Pembaruan Utama v22.1 Final (Fix Nama File `snap:` / `Before & After` Tidak Pernah Saling Timpa)

1. **Nama File Screenshot Dijamin 100% Unik (`_before_` / `_after_` + Milidetik + Nomor Urut + Cek Bentrok):**
   - Sebelumnya `snap:` hanya memakai timestamp per detik (`HHMMSS`), sehingga saat `Before & After` + `snap:` tambahan di bawahnya berjalan di detik yang sama, file `after` tertimpa oleh `snap:` baru.
   - Kini setiap capture otomatis memakai format unik `snap_row1_before_YYYYMMDD_HHMMSS_mmm_001.png`, `snap_row1_after_..._002.png`, dan `snap_row1_..._003.png` (ditambah pengecekan `os.path.exists` anti-bentrok), sehingga **mustahil saling menimpa** meski berjalan dalam 1 milidetik yang sama.

---

## Pembaruan Utama v22.0 Final (Subfile Auto-Scroll `PageDown ↔ PageUp`, Clean 1-Drag Picker & Auto-Mark `Before & After`)

1. **Screen Picker 1-Drag Bersih (Hapus Multi-Key `+ Add Key`):**
   - Menghapus tombol `+ Add Key`, chip *Pinned Keys*, dan pintasan `Ctrl+Click` pin yang rawan salah baris.
   - Cukup **drag 1 bentang teks** (boleh 1 kolom atau 2+ kolom bersebelahan di baris yang sama) → klik **`+ FILL_ROW`** → rentang baris subfile (`rows`) otomatis terdeteksi dan spasi fleksibel otomatis cocok meski jarak spasi antar baris berbeda.
2. **Subfile Auto-Scroll 2-Arah pada `fill_row:` (`scroll=off | auto | down | up | top_down`):**
   - Default **`Off`** (layar aktif saja). Saat **`Auto (Down → Up)`** aktif: cek layar saat ini → `PAGEDOWN` sampai mentok bawah → otomatis balik **`PAGEUP`** melewati halaman yang sudah dicek sampai mentok atas.
   - **4 Pengaman AS/400 Bawaan:**
     1. Otomatis arahkan kursor masuk ke area baris subfile (`rows`) sebelum `PAGEDOWN`/`PAGEUP` agar tidak ditolak header AS/400.
     2. Deteksi mentok 3 lapis (area subfile tidak berubah — mengecualikan header baris 1–3 & footer 22–24 jika `rows` kosong — plus `end_text` & `max_pages`).
     3. Auto-`RESET` bila baris 24 terkunci (*rolled past first/last record*) sebelum balik arah.
     4. Opsi **`Exact Match`** (`exact=yes`) agar `"10"` tidak nyasar ke `"105"`, dukungan **`Slot #`** (`dir=right | slot=1/2/3`), serta **Value kosong = berhenti & fokus kursor saja** dengan output **`[FOUND_ROW]`** & **`[FOUND_COL]`**.
3. **Auto-Mark & Bukti Perubahan Opsional (`Off` | `After Only` | `Before & After`) pada `fill:`, `fill_row:`, & `fill_at:`:**
   - Default **`Off`** (kartu tetap ringkas).
   - **`After Only` (`mark=after`):** pasang kotak merah tepat di field (atau `Full Row` pada `fill_row:`) setelah diisi — menumpuk rapi untuk `snap:` berikutnya.
   - **`Before & After` (`mark=before_after`):** 1 kartu otomatis menjalankan `Mark & Snap Before ([LAST_BEFORE_IMG]) → Fill → Mark & Snap After ([LAST_AFTER_IMG])`, plus opsi **`Excel Col Before`** & **`Excel Col After`** (`save_before` / `save_after`) untuk langsung menempel gambar ke Excel (otomatis masuk juga ke Generator Template Excel dan nyambung dengan *Custom Skip Completed → Has Image* v20.9!).

---

## Pembaruan Utama v21.1 Final (Control Picker Layar Lancar Tanpa Delay + Fix Karakter Pertama Tertimpa Saat Ketik Cepat)

1. **Perbaikan Total Bug Karakter #1 Tertimpa Terus Saat Mengetik Cepat:**
   - Mengganti pengiriman paralel yang tumpang-tindih dengan **Strict Serialized FIFO Action Queue** (`enqueueTermAction` + `pumpTermActionQueue`) yang menggabungkan karakter ketikan beruntun (*coalescing* 20ms) dan tidak pernah menjatuhkan tombol (`ENTER`, `TAB`, `Backspace`, `Arrows`) saat request sebelumnya sedang berjalan.
   - `InteractiveTerminalManager.interact(act="type")` kini **tidak lagi memaksa `set_cursor` mundur** ke koordinat lama, sehingga kursor 5250 selalu melaju maju secara berurutan tanpa pernah menimpa karakter pertama.
2. **Backend Fast-Snap (~10ms, 50× Lebih Cepat dari Sebelumnya):**
   - Pada aksi lokal (`click`, `type`, dan tombol navigasi `UP/DOWN/LEFT/RIGHT/TAB/BACKTAB/BACKSPACE/DELETE/HOME/END/FIELDEXIT`), worker 5250 (`fast_snap=True`) melewati pemindaian ulang `Get-FieldList`, `Get-PcommAllFields`, `Invoke-EhllapiColorRead`, dan jeda sleep, lalu menggunakan cache layout & warna sesi (field password tetap di-mask aman).
   - Refresh penuh otomatis tetap dijalankan saat menekan tombol host (`ENTER`, `F1–F24`, `PAGEUP`, `PAGEDOWN`, `RESET`) atau `Refresh`.
3. **Optimistic Local Echo (0ms) + In-Place DOM Patch (<0.5ms) + Paste (`Ctrl+V`) & `Shift+Enter` (`NEWLINE`):**
   - Karakter yang diketik, `Backspace`, dan panah langsung tampil instan (**0ms**) di sel layar sambil disinkronkan di belakang layar; update respon memakai `patchTerminalSnapshotFast()` yang hanya menambal sel berubah tanpa menghancurkan/membangun ulang 1.920 elemen `<span>`.
   - Mendukung **`Ctrl+V` Paste** langsung ke layar Control Picker dan **`Shift+Enter`** untuk mengirim 5250 `NEWLINE` (pindah baris SQL di `STRSQL`).

---

## Pembaruan Utama v21.0 Final (Global Step Progress Opsi B + `[SUMMARY_TEXT]` Siap Email + Multi-Line SQL `\n` / `{NL}`)

1. **Global Combined Step Progress & Total Counter (Opsi B: `SETUP + (LOOP × Total Baris) + END`):**
   - Engine menghitung total langkah aktif terencana (`total_planned_steps`) secara akurat (mengabaikan langkah yang di-disable), memajukan progress otomatis saat baris di-skip agar tetap mencapai `100%`, serta melacak **total langkah kumulatif yang benar-benar dieksekusi** (`EXECUTED_STEPS`, termasuk isi blok `if`/`while`/`call: SUB`).
   - Tampil live di **Tab 1 Run** (`#run-step-progress-card` — bekerja di **Mode None maupun Mode Excel/CSV/TXT**), **Tab 2 Designer Play Bar / Debug Workbench**, **Tab 3 Monitor**, sheet `Summary` Excel (`Total Step Dijalankan`), serta baris akhir log (`SELESAI: ... | Step: N`).
2. **Summary Text Siap Body Email (`[SUMMARY_TEXT]`, `summary_*.txt`, & Tombol 1-Klik `Copy Summary`):**
   - Variabel bawaan baru: `[SUMMARY_TEXT]`, `[SUMMARY_FILE]`, `[TOTAL_ROWS]`, `[PROCESSED_COUNT]`, `[SUCCESS_COUNT]`, `[FAIL_COUNT]`, `[SKIP_COUNT]`, `[TOTAL_STEPS]`, `[EXECUTED_STEPS]`, dan `[DURATION_SEC]`.
   - Otomatis terisi **sebelum blok `[END]` berjalan**, sehingga `send_email:` di `[END]` cukup menulis `body="Halo Tim,\n\n[SUMMARY_TEXT]"` untuk melampirkan ringkasan rapi langsung di body email (support `\n` / `{NL}` untuk baris baru!).
   - Disimpan otomatis menjadi file `logs\activity\summary_<modul>_<ts>.txt`, otomatis masuk ke **Audit Pack `.zip`**, dan bisa disalin 1 klik lewat tombol **`Copy Summary`** di Tab 1 Run maupun tombol **`Summary`** di Tab 3 Monitor.
3. **Dukungan Teks Multi-Baris / Script SQL (`STRSQL`) dalam 1 Langkah `fill:` / `fill_at:` / `type:` / `type_at:`:**
   - Cukup tulis **`\n`** atau **`{NL}`** di dalam nilai `fill:` / `type:` / `type_at:` / `fill_at:` (atau ambil langsung dari sel Excel multi-baris).
   - Engine otomatis memecah baris dan mengirim sinyal 5250 **`[newline]`** (IBM PCOMM) / **`@N`** (IBM i ACS EHLLAPI) antar baris — berpindah ke baris input SQL berikutnya **tanpa menekan `ENTER`**, lalu jalankan SQL dengan 1 langkah `press: ENTER` setelahnya. Tombol `NEWLINE` juga kini tersedia pada perintah `press: NEWLINE`.

---

## Pembaruan Utama v20.9 Final (Custom `Skip Completed`: Nilai Teks, Tidak Kosong, & Deteksi Gambar Tertanam)

1. **Aturan Custom `Skip Completed` Multi-Kolom (Engine + Excel COM + UI Dinamis):**
   - Header baru (100% kompatibel mundur): `skip_check_cols` (default `STATUS`, bisa 1 atau banyak kolom dipisah koma seperti `BEFORE, AFTER`), `skip_condition` (`value` | `not_empty` | `has_image` | `not_empty_or_image`), dan `skip_done_values` (default `BERHASIL, OK, DONE, SUKSES`).
   - **Deteksi Gambar Tertanam Asli (`Has Image` / `Not Empty or Image`):** membaca posisi *anchor* gambar pada `ws._images` (`openpyxl`) maupun `ws.Shapes.TopLeftCell` (Microsoft Excel COM untuk file ber-Sensitivity Label).
   - **Keamanan Multi-Kolom (Logika ALL) & Anti-Skip Error:** bila lebih dari 1 kolom diisi (mis. `BEFORE, AFTER`), baris hanya di-skip jika **semua** kolom terpenuhi (baris setengah jalan tetap diproses ulang); mode `Not Empty` otomatis mengecualikan teks error (`GAGAL`/`FAIL`/`ERROR`).
   - **UI Dinamis di Designer Settings & Tab 1 Run:** panel custom skip otomatis muncul **hanya saat `Skip Completed` aktif**, dilengkapi saran kolom otomatis (`<datalist>`) dari sheet Excel aktif, dan field `Done Values` hanya tampil saat kondisi `Value Matches` dipilih.

---

## Pembaruan Utama v20.8 Final (Hapus Popup Putih Autofill Browser + Navigasi Keyboard Add Action)

1. **Matikan Total Popup Putih Riwayat/Autofill Browser (Edge & Chrome) di Seluruh Input:**
   - Seluruh kotak pencarian (`#palette-search`, `#cmdk-input`, `#step-search-input`, `#wb-var-filter`, `#log-search-input`) diubah ke `type="search"` dengan `autocomplete="off"`, `autocorrect="off"`, `autocapitalize="off"`, `spellcheck="false"`, `aria-autocomplete="none"`, dan tombol clear biru bawaan browser disembunyikan rapi.
   - Ditambahkan proteksi global `suppressBrowserAutofill()` via event `focusin` di seluruh aplikasi (termasuk semua input kartu langkah dinamis) yang secara otomatis memasang `autocomplete="off"` & atribut `name` acak sesaat sehingga Microsoft Edge / Chrome tidak pernah lagi memunculkan kotak putih riwayat ketikan yang menghalangi tampilan atau mencuri tombol `Enter`.
2. **Navigasi Keyboard Penuh di Modal `Add RPA Step` (`↑ ↓ ← →` + `Enter` + `Esc`):**
   - Kartu aksi yang sedang disorot tampil jelas dengan garis & latar aksen biru (`.pal-card.is-active`).
   - Ketik kata kunci (mis. `save`), pindah pilihan dengan tombol panah (`↑`/`↓`/`←`/`→`) atau arahkan mouse, lalu tekan **`Enter`** untuk langsung menambahkan kartu yang disorot (dan `Esc` untuk menutup modal).

---

## Pembaruan Utama v20.7 Final (Data Preview By-Click di Left Rail + Ikon Duplikat di Kartu + Tombol Batal Seleksi)

1. **Data Preview Excel By-Click di Left Rail (Dinamis & Tidak Menuh-menuhi Layar):**
   - Panel **Live Data Preview** kini **tidak muncul otomatis** saat membuka config — ruang kartu tetap lega 100%!
   - Ditambahkan tombol dinamis **`▤ Data Preview`** (`#btn-rail-data-preview`) di navigasi samping kiri tepat di bawah **`+ Add Action`** & **`+ Snippet`**, yang **hanya muncul bila workflow memakai file data sumber (`Excel/CSV/TXT`)**.
   - Klik **`Data Preview`** untuk membuka pratinjau 5 baris + chip kolom `[COLUMN]` (tombol berubah biru aktif); klik lagi atau tekan tombol **`✕`** di pojok kanan panel untuk menutupnya kembali.
2. **Ikon Duplikat 1-Klik Langsung di Header Kartu Langkah:**
   - Setiap kartu langkah kini memiliki ikon **Duplicate** (inline SVG tajam) tepat di sebelah tombol Play (`▶`), sehingga menggandakan langkah cukup 1 klik tanpa perlu membuka menu `⋯` terlebih dahulu.
3. **Tombol Batal Seleksi (`✕ Cancel`) & `Select All / Unselect All` Jelas di Bulk Action Bar:**
   - Saat memilih satu atau beberapa kartu, bar seleksi langsung menampilkan **`Select All` / `Unselect All`** serta tombol mencolok **`✕ Cancel`** (`#btn-bulk-cancel`) untuk membatalkan semua centang sekaligus dalam 1 klik (atau tekan `Esc`).

---

## Pembaruan Utama v20.6 Final (Template Excel Bersih + Fix Live Data Preview 5 Baris + Anti-Tumpang Tindih Menu & Bulk Bar)

1. **Template Excel 100% Bersih Sesuai Kolom User Saja:**
   - `generate_excel_template` ([rpa_studio.py](rpa_studio.py)) kini **tidak lagi memaksa** menambahkan kolom `STATUS`, `KETERANGAN`, `BUKTI` secara otomatis.
   - Header Excel yang dihasilkan murni hanya kolom yang benar-benar dibuat/dipakai user di seluruh blok (`[SETUP]`, `[LOOP]`, `[END]`, `[ON_ERROR]`, `[SUB]`), mencakup variabel kolom `[NAMA_KOLOM]` maupun nama kolom target pada perintah `save:` dan `save_img:` (mis. `BEFORE`, `AFTER`). Bila belum ada kolom sama sekali, muncul notifikasi jelas alih-alih membuat template kosong berisi kolom palsu.
2. **Fix Live Data Preview 5 Baris (Susunan Vertikal, Anti-Terpotong & Auto-Expand):**
   - Menambahkan `flex-direction: column` pada `.excel-strip` dan merapikan header `.excel-strip-hdr` (tombol `▾`/`▸` di sisi kiri bersama judul & badge `Data · N rows · M cols`, tombol `Refresh` & `▶ Test Row #1` di kanan tanpa terpotong walau panel sempit).
   - Panel **Live Data Preview** kini otomatis terbuka menampilkan chip kolom `[COLUMN]` (siap drag/klik) beserta **tabel pratinjau 5 baris pertama** saat file data dimuat atau saat klik **Refresh**, serta tetap menghormati pilihan lipat/buka manual user.
3. **Fix Tumpang-Tindih Menu `⋯` / `[VAR] Chips` dengan Bulk Action Bar (`1 selected ...`):**
   - Menaikkan *stacking context* `.canvas-sticky-head` (`position: relative; z-index: 60`) dan `.dd-menu` (`z-index: 120`) serta menurunkan `.bulk-bar` ke `z-index: 15` — sehingga dropdown `⋯` (`Select All`, `Compact`, `Save as Snippet`) selalu mengambang bersih **di atas** bar seleksi kartu, bukan terhalang di belakangnya.
   - Bar seleksi kartu (`#bulk-action-bar`) dibuat ringkas 1 baris + ditambahkan tombol cepat **`All`** (`Select All`) langsung di sebelah `1 selected`, dan tombol **`[VAR] Chips`** kini menyorot aktif saat terbuka tanpa bertabrakan dengan kartu atau bulk bar.

---

## Pembaruan Utama v20.5 Final (Output-Only Excel di Mode `none` & `excel` Tanpa Source + Fix EHLLAPI `DLL 'C'`)

1. **Dukungan Penuh Output-Only Excel (Mode `none` + `output_path` ATAU Mode `excel` Tanpa `source_path`):**
   - Sekarang Anda bisa membuat file Excel hasil baru (berisi `save:`, `save_img:`, `read_subfile:`, dan sheet `Summary`) **tanpa harus punya file Excel sumber (`source_path`)**, baik dengan:
     - **`mode: none`** + isi **`Output Excel File (output_path)`** (tersedia di Designer **Settings** maupun di Tab **Run** saat `Use Data File` tidak dicentang), **ATAU**
     - **`mode: excel`** + biarkan `source_path` kosong + isi `output_path` (tidak lagi ditolak oleh Preflight Validator maupun Tab Run!).
   - Perintah `save:` dan `save_img:` di blok `[SETUP]` maupun `[END]` pada mode Output-Only otomatis menulis header rapi mulai dari **Kolom A** (Baris 1) dan isi nilai/gambar pada **Baris 2**, lalu menyimpannya ke `output_path` lengkap dengan log `[EXCEL]`.
   - Saat **Debug Multi-BP / Play** di Designer pada workflow Output-Only (tanpa `source_path`), `output_path` & `output_sheet` tetap dipertahankan sehingga hasil Excel langsung terbentuk saat uji coba!
2. **Fix Bug PowerShell `Unable to load DLL 'C'` pada EHLLAPI Color Plane (PCOMM & IBM ACS):**
   - Memperbaiki *single-element array unrolling* di `Find-EhllapiDllCandidates` (`return ,([string[]]$out.ToArray())` + pembungkus `@(...)` di seluruh pemanggil pada `rpa_engine_as400.py` & `rpa_studio.py`), sehingga ketika PC hanya memiliki 1 file `pcshll32.dll`, path lengkap DLL dikirim utuh (bukan huruf pertama `'C'`) dan capture `render_color` pada PCOMM membaca bidang warna 5250 asli tanpa error!

---

## Pembaruan Utama v20.4 Final (Dynamic Top-Right Play Status Bar + Opsi Sembunyikan Langkah Disabled / OFF)

1. **Status Bar Play Dipindah ke Ruang Kosong Kanan Baris 1 (Anti-Bertumpuk & 100% Dinamis):**
   - Bar status eksekusi Play (`#bottom-debug-bar`) yang sebelumnya sempit dan bertumpuk di bagian bawah kolom kartu kini dipindah ke **area kosong sisi kanan Baris 1 (`.des-file-bar`)** — ruang kartu langkah mendapat **100% tinggi vertikal**!
   - **100% Dinamis sesuai kondisi aktif:**
     - **Idle / di dalam Debug Workbench:** otomatis tersembunyi (Debug Workbench sudah punya toolbar, status, log, dan watch vars sendiri).
     - **Sedang berjalan (`RUNNING`):** hanya menampilkan `Pause`, `Stop`, `Log`, `Vars`, `✕`.
     - **Berhenti di Breakpoint (`BREAKPOINT PAUSED`):** otomatis memunculkan `Continue` & `Step Over`.
     - **Selesai (`DONE`):** tombol mati (`Continue`, `Step Over`, `Pause`, `Stop`) otomatis disembunyikan sehingga hanya tampil ringkas `[ DONE ] · pesan singkat · [ Log ] · [ Vars (N) ] · [ Reset Vars ] · [ ✕ ]` tanpa sedikit pun tumpang-tindih!
   - Panel **Log Play** (`#dbg-log-drawer`) kini terbuka rapi penuh selebar layar tepat di bawah Baris 1 dan langsung menampilkan log eksekusi Play (`dj.logs`) dengan pewarnaan status.
2. **Tombol Dinamis `Hide OFF (N)` untuk Menyembunyikan Langkah Nonaktif (Design & Debug):**
   - Di **Design Mode** (di sebelah `Filter steps...`) dan di **Debug Workbench** (di sisi kanan bar tab blok), tombol **`Hide OFF (N)`** muncul otomatis **hanya ketika blok aktif memiliki langkah yang dinonaktifkan (`OFF`)**.
   - 1 klik berubah menjadi **`OFF Hidden (N)`** (sorotan kuning amber) dan menyembunyikan seluruh kartu/baris yang berstatus `OFF` agar alur kerja bersih dan nyaman dilihat; klik lagi (atau tombol `Show Disabled Steps` bila semua langkah OFF) untuk menampilkannya kembali.

---

## Pembaruan Utama v20.3 Final (Fix Blok Merah Palsu 1-Kolom di Kiri Input Field pada Capture `snap:` IBM i ACS)

1. **Fix Permanen Blok Vertikal Merah Palsu di Kiri Setiap Input Field pada `snap:` (`render_color`) IBM i ACS:**
   - **Akar Masalah:** Di IBM i ACS EHLLAPI (`EAB`), sel **5250 Field Attribute Byte (FAB)** 1 kolom tepat sebelum tiap kotak input (yang seharusnya kosong transparan di layar 5250) memiliki bit-6 (`0x40`/`0x42`) aktif sebagai penanda *Start-of-Field*. Decoder CGA sebelumnya mengira `0x4x` adalah warna latar belakang **merah** (`palette[4]`), sehingga muncul garis/blok merah vertikal tepat di sebelah kiri setiap field input (mis. di samping `Menu`, `*LIBL`, `*YES`) dan tampak seolah-olah Red Mark (`mark:`) berantakan tidak sesuai pratinjau Picker!
   - **Perbaikan:** Baik [`render_screen_color_to_png`](rpa_engine_as400.py) maupun [`encode_screen_color_codes`](rpa_engine_as400.py) kini selalu membersihkan sel **Field Attribute Byte** (`pos0 - 1`, `pos0 + len`, serta byte atribut 5250 `0x21..0x3F` di sel spasi) menjadi latar belakang hitam bersih bahkan saat mode `EAB` aktif — sehingga hasil capture PNG `snap:` 100% bersih dan presisi persis seperti di **Screen Picker 5250**, sementara blok Reverse Image merah asli di dalam teks/error banner tetap tampil utuh!

---

## Pembaruan Utama v20.2 Final (Fix Bug Auth Profile Snippet + `+ Snippet` di Kiri + Filter Di Atas Kartu)

1. **Fix Permanen Bug `use_auth:` dari Snippet Tidak Berubah Saat Debug (`OPERATOR` vs Profil Asli `auth.enc`):**
   - **Akar Masalah:** Saat menyisipkan Snippet Login (yang berisi `use_auth: OPERATOR` di dalam blok `IF`), jika brankas `auth.enc` Anda hanya punya profil `LOGIN` (tanpa `OPERATOR`), browser menampilkan opsi pertama dropdown (`LOGIN`) padahal data langkah di memori masih menyimpan `OPERATOR` — sehingga saat masuk Debug / dijalankan tetap membaca `OPERATOR`.
   - **Perbaikan Ganda:**
     - `insertSnippetByIndex()` kini otomatis memuat daftar profil `auth.enc` dan secara rekursif menyesuaikan seluruh langkah `use_auth:` (termasuk yang bersarang di dalam `IF`/`WHILE`) ke profil aktif di `auth.enc` Anda (`reconcileUseAuthSteps`).
     - Kartu `use_auth:` tidak pernah lagi menampilkan profil yang berbeda dari nilai aslinya: jika brankas hanya punya 1 profil otomatis disinkronkan, dan jika ada beberapa profil namun alias tidak ditemukan akan ditandai jelas **`(Not in auth.enc)`** dengan garis merah.
2. **Tombol `+ Snippet` di Left Rail Bersama `+ Add Action`:**
   - Tombol **`+ Snippet`** kini berada di navigasi samping kiri tepat di bawah **`+ Add Action`** agar cepat dijangkau (otomatis pindah ke blok aktif bila sedang di Settings/Tables).
3. **`Filter steps...` Dipindah Tepat Di Atas Kartu Langkah (Bukan Di Atas Screen Picker):**
   - Kotak pencarian **`Filter steps...`**, tombol **`[VAR] Chips`**, dan menu **`⋯`** blok kini berada tepat di atas daftar kartu langkah di kolom kiri sehingga intuitif dan bar `[SETUP] [LOOP] [END]` makin bersih.

---

## Pembaruan Utama v20.1 Final (Kontrol Designer di Left Rail + Top Nav Fokus `[SETUP]/[LOOP]/[END]`)

1. **Panel Kontekstual Designer di Left Rail (Di Bawah Garis Pemisah):**
   - Ruang kosong di sisi kiri bawah navigasi utama (`Run`, `Designer`, `Monitor`, `Assets`) kini dimanfaatkan secara dinamis saat membuka tab **Designer**, dipisah oleh garis horizontal rapi:
     - **Switcher `Design | Debug`** (1 baris ringkas dengan badge jumlah breakpoint) — berpindah mode Designer ↔ Debug langsung dari sisi kiri.
     - **Tombol `+ Add Action`** utama yang mudah dijangkau (otomatis membuka seluruh 38 aksi RPA dan otomatis pindah ke blok aktif bila sedang di Settings/Tables).
     - **Bagian `CONFIG` (`Settings` & `Tables` dinamis)** serta daftar **`SUBFLOWS (+)`** langsung dapat diklik tanpa dropdown bertingkat.
   - Saat berpindah ke tab **Run / Monitor / Assets**, bagian ini otomatis sembunyi; saat masuk mode **Debug**, hanya switcher `Design | Debug` yang tampil agar sidebar tetap bersih.
2. **Top Nav Fokus Penuh ke Alur Eksekusi (`[SETUP]`, `[LOOP]`, `[END]`):**
   - Bar atas Designer kini benar-benar fokus ke `[SETUP]`, `[LOOP]` *(dinamis sesuai Data Mode)*, `[END]` *(+ indikator aktif bila sedang membuka Subflow)*, serta `Filter steps...` dan menu `⋯`.
3. **Fix Ikon Disable di Windows (Inline SVG):**
   - Ikon tombol Disable/Enable pada kartu langkah diganti dari karakter Unicode `⏻` menjadi **inline SVG** tajam sehingga tidak pernah tampil sebagai kotak kosong (`▯`) di Windows 10/11.

---

## Pembaruan Utama v20.0 Final (Clean Dynamic UI/UX, Left-Nav Sederhana, Debug Lega & Auto-Refresh Play)

1. **Navigasi Samping Kiri Sederhana (`Run`, `Designer`, `Monitor`, `Assets`):**
   - Bar navigasi utama pindah ke **Left Navigation Rail** (184px) yang tenang dan bersih, lengkap dengan tombol bawah `Quick Search (Ctrl+K)`, `Dark/Light`, dan `Exit`.
   - **Action bar kiri (38 aksi terbuka terus) dibuang sepenuhnya** sehingga kanvas Designer jauh lebih lega. Seluruh 38 aksi RPA tetap bisa diakses cepat dan dicari melalui tombol **`+ Add Step`**.
2. **Tampilan 100% Dinamis Mengikuti Pengaturan (Zero Clutter):**
   - **Tanpa File Data (`mode: none` / `Use Data File` off):** Panel **`Live Data Preview`**, tab **`[LOOP]`**, opsi **`Excel Template`**, opsi Debug **`Full (Row 1)`**, form file Excel di Settings & Run, tombol **`Test 1 Row`**, **`Retry Failed`**, **`Open Output`**, serta bar **Data Progress** otomatis **disembunyikan sepenuhnya** — hanya muncul saat workflow benar-benar menggunakan data!
   - **Tab `Tables` & `[ON_ERROR]`** hanya muncul di bar atas bila workflow memiliki tabel/langkah tersebut (tetap dapat diakses kapan saja dari menu **`Subflows ▾`**).
   - **Settings Dinamis & Lega:** Field `Source/Output Sheet`, `Auto-Backup Excel`, `Skip Completed Rows`, dan `Emulator Profile (.ws / .hod)` hanya tampil saat relevan; daftar folder log/capture/audit/email dirapikan ke dalam akordeon lipat.
3. **Header Designer Ringkas (`+ New` + `⋯` Advance Menu) & Kartu 4 Aksi Inti:**
   - Bar atas Designer hanya menampilkan pemilih file workflow + **`+ New`** + **`Save`** + **`⋯`** (menu lanjutan: Rename Workflow, Undo/Redo, Version History, Excel Template, Export/Import ZIP, Toggle 5250 Panel, Delete).
   - Setiap kartu langkah menonjolkan tepat **4 aksi inti**: **Select (`☐`)**, **Play (`▶`)**, **Disable/Enable (`⏻`)**, dan **Delete (`✕`)** — sementara `Duplicate Step`, `Inspect Match`, `Run From Here`, `Add Guard`, `Breakpoint`, `Copy`, `Move to #` rapi di popover `⋯`.
4. **Mode Debug Nyaman & Lega (Light & Dark Native):**
   - Sub-nav bar Designer otomatis sembunyi saat masuk **Debug Workbench**; toolbar atas memakai tombol besar & lega (**Start Debug**, **Continue F5**, **Step Over F10**, **Stop**, pemilih **Session [PCOMM/ACS]**, **Scope**, **Refresh**, dan menu **`⋯`** untuk Clear BP / Reset Vars / Zoom / Fit 24 Rows / Maximize).
   - Tombol `Pause` hanya muncul ketika debug sedang aktif berjalan; warna kartu langkah & tabel Watch Variables adaptif penuh di Light Mode maupun Dark Mode.
5. **Dukungan Penuh `.ws` (PCOMM) & `.hod` (IBM ACS) + Auto-Refresh Layar Picker Saat Play:**
   - Tombol **`Launch .ws/.hod`** di Screen Picker, pilihan **`AUTO (.ws / .hod)`**, serta dialog Browse menerima file **`.ws`** maupun **`.hod`**.
   - **Fix Auto-Refresh Screen Picker saat Play (`▶`):** Kini setiap klik Play pada kartu langkah di Designer (termasuk langkah cepat <0.5 detik) otomatis menyegarkan layar **Screen Picker 5250** (maupun layar Debug Workbench) persis seperti di mode Debug!

---

## Pembaruan Utama v19.6 Final (Fix Total Hang/Timeout `pcshll32.dll` IBM ACS + UI v19.0)

1. **Fix Permanen Timeout 25 Detik saat Play / Run / Scan di IBM i ACS:**
   - **Pembaca JSON Instan (`Popen` + Line Reader):** [`run_ps_json`](rpa_studio.py) tidak lagi memakai `subprocess.run()` yang menunggu proses PowerShell selesai membongkar `pcshll32.dll` (`DllMain` detach / child pipe EOF). Begitu 1 baris JSON diterima dari `stdout` (`[Console]::Out.Flush()`), hasil langsung dikembalikan dalam **<0.5 detik** dan proses dibersihkan di latar belakang.
   - **Zero DCOM Hang di PC Khusus ACS / PCOMM Tertutup:** Aktivasi `PCOMM.autECLConnMgr` kini hanya dijalankan bila proses PCOMM (`pcsws`/`pcscm`/`cwbemul`) benar-benar aktif — mencegah hang DCOM 30+ detik saat pengguna hanya membuka IBM ACS.
   - **Prioritas DLL ACS & Anti-Konflik `pcshll32.dll`:** Deteksi jendela IBM ACS kini juga mengenali judul standar ACS (`"A - PUB400"`, `"A - 10.x.x.x"`), folder EHLLAPI ACS selalu diprioritaskan untuk sesi ACS, dan pemindaian berhenti setelah DLL pertama menemukan sesi aktif (tidak pernah memuat 2 `pcshll32.dll` berbeda bersamaan).
   - **Auto-Release EHLLAPI Lock:** Live Terminal otomatis melepas koneksi EHLLAPI (Function 2 *Disconnect*) sebelum Play, Debug, Run, Scan Sessions, maupun Capture dijalankan.
2. **Desain 100% Versi 19.0 (Enterprise Minimalist) + Auto-Detect PCOMM & IBM i ACS:**
   - Antarmuka persis **v19.0** (Light Mode default bersih, 3-pane Designer dengan sidebar kiri & 38 aksi terbuka), ditambah pilihan **`Emulator`** (`Auto (PCOMM/ACS)`, `PCOMM`, `IBM ACS`), badge **`[PCOMM]` / `[ACS]`**, dan dukungan profil **`.ws` / `.hod`**.
3. **Prasyarat 1x Khusus Pengguna IBM i ACS:**
   - Pasang **IBM i ACS EHLLAPI Enablement Tool (`acshllapi.exe`)** → memasang `pcshll32.dll` di `C:\Program Files (x86)\IBM\EHLLAPI\`.
   - Aktifkan **`Auto-start HLLAPI`** di profil sesi ACS (*Communication → Configure → Preferences → Start Options → Auto-start HLLAPI*).

---

## Pembaruan Utama v19.3 Final (Konsep F — Full-Width Bento + Floating Dock + Modal-First)

1. **Full-Width 2-Card Bento Designer (Tanpa Sidebar Kiri):**
   - Sidebar struktur & daftar 38 aksi permanen di sisi kiri dihapus sepenuhnya sehingga **100% lebar layar** difokuskan ke **2 Kartu Bento Putih** berdampingan: **Workflow Steps** (kiri) dan **Screen Picker 5250 / Script (.txt)** (kanan), lengkap dengan pemisah tengah yang bisa digeser bebas.
   - **Header 1 Baris Ultra-Rapi:** Tab blok (`[SETUP]`, `[LOOP]`, `[END]`, dropdown `Subflows ▾`), `Filter...`, `Undo/Redo`, `Debug (0)`, dan menu `⋯` menyatu dalam 1 baris tipis; pemilih file workflow & tombol `Save` terintegrasi rapi di **Top Bar 52px** ala Vercel.
2. **Floating Bottom Pill Dock (7 Aksi Inti di Bawah Tengah):**
   - Bilah pil melayang modern (`backdrop-filter: blur`) menampung **`+ Add Step (38)`**, **`● Record`**, **`▦ Excel Data`**, **`⚙ Settings`**, **`⊞ Tables`**, **`⏱ History`**, dan **`▶ Test Row #1`** — 1 klik ke seluruh fitur tanpa memakan ruang sidebar.
3. **Arsitektur Modal-First & Floating Excel Data Sheet:**
   - **`+ Add Step (38)` Modal:** Seluruh 38 aksi RPA tetap terbuka tanpa pengelompokan tersembunyi, dapat dicari instan (3 kolom lebar + filter kategori + tekan `Enter`).
   - **`Workflow Settings` Modal & `Reference Tables ([TABLE])` Modal:** Form pengaturan umum, rename workflow, tabel referensi, dan Column Ruler dibuka di modal tengah yang lega (`Esc` untuk menutup).
   - **Non-Blocking Floating Excel Data Sheet:** Klik **`▦ Excel Data`** memunculkan pratinjau 5 baris Excel & chip `[KOLOM]` melayang tepat di atas dock tanpa memblokir layar, sehingga chip kolom tetap bisa langsung di-**drag & drop** ke field di layar 5250!
   - **Collapsible 5250 Picker Options (`⚙`):** Opsi lanjutan Screen Picker (`Launch .ws`, `Scan Fields`, `Zoom A-/A+`, `Field Dir`, `5250 Color`, `Fields/Marks`, `Expand`) terlipat rapi secara default agar terminal 5250 tampil jauh lebih luas.

---

## Pembaruan Utama v19.0 Final

1. **Perombakan Total UI/UX Enterprise Minimalist (Default Terang / Light Mode):**
   - **Zero Neon & Zero Rainbow Buttons:** 90% permukaan memakai palet netral bersih (`#ffffff` / `#f6f8fa` untuk Light, `#111317` / `#16191f` Matte Graphite untuk Dark), dengan hanya **1 warna aksen korporat** untuk tombol aksi utama (`Start`, `Save`, `+ Add Step`, `Capture Screen`). Seluruh tombol kartu langkah (`▶`, `⧉`, `✕`, `⋯`, `▸`) memakai gaya *ghost icon* kalem yang menyala lembut saat di-hover.
   - **Navigasi Underline Clean (Ala GitHub/VS Code):** Tab utama (`Run`, `Designer`, `Monitor`, `Assets`), sub-tab, dan tab aksi Screen Picker memakai garis bawah tipis tanpa kotak pil tebal bertumpuk.
   - **Ruang Kerja Lebih Lega (+45%):** Kartu langkah terlipat tampil benar-benar **1 baris bersih** (teks petunjuk panjang disembunyikan saat terlipat dan tampil tenang saat dibuka), bar chip `[VAR]` dilipat default (1-klik buka atau cukup ketik `[` untuk autocomplete instan), dan toolbar kanan Screen Picker diratakan bebas kotak berlapis.
   - **Ringkasan Kartu Lengkap:** Setiap kartu terlipat (termasuk `dump:` Multi-Page, `save:`, `var:`, `mark:`, `send_email:`, `log:`, `sleep:`) kini langsung menampilkan ringkasan parameternya di 1 baris.

---

## Pembaruan Utama v18.3 Final

1. **Multi-Page Full Dump (`dump:` Single / Multi-Page — Joblog & Spool File → 1 File `.txt`):**
   - Mendukung **2 mode** di kartu `dump:`: **`Single`** (1 layar aktif, 100% kompatibel dengan config lama) dan **`Multi-Page`** (otomatis gulir halaman sampai akhir menjadi 1 file `.txt` utuh).
   - Mendukung tombol gulir **`PAGEDOWN`**, **`PAGEUP`**, dan **`ENTER`**, pemotongan baris isi **`Rows`** (mis. `4-20`), **`Keep Header`** (tulis header layar 1x di awal file), **`Remove Overlap`** (otomatis hapus baris duplikat antar halaman), **`End Text`** multi-target (`Bottom|End of report`) + berhenti otomatis saat layar berhenti berubah, dan **`Filter`** opsional (mis. `CPF|MCH|ERROR`).
   - Output variabel: **`[LAST_DUMP_FILE]`** (otomatis masuk token **`@DUMPS`** untuk `zip_files:` & `send_email:`), **`[DUMP_PAGES]`**, **`[DUMP_LINES]`**, **`[DUMP_MATCH_COUNT]`**.
2. **Dropdown Ringkas & Simbol Operator `IF` (`==`, `!=`, `<`, `<=`, `>`, `>=`):**
   - Seluruh opsi dropdown panjang di Settings, Designer, IF/WHILE Builder, Multi-Job, Scheduler, dan Debug diringkas agar sempit & bersih, dengan penjelasan lengkap di **hover tooltip Bahasa Indonesia**.

---

## Pembaruan Utama v18.2 Final (Studio 2.0 UI + 100% Engine Stabil v18.2)

1. **Tampilan Modern Studio 2.0 UI di Atas Engine Stabil v18.2:**
   - Palet **Obsidian Dark** (`#0d1117` / `#131922` / Cobalt `#3b82f6` + Emerald `#10b981`) dan **Daylight Light** (`#f3f6fb` / `#ffffff`), topbar berlogo gradien `R2`, tab navigasi segmented pill, kartu langkah 1-baris yang rapi & ringkas, dan bingkai terminal 5250 modern.
   - 100% memakai backend & fungsi JS teruji v18.2 (`rpa_engine_as400.py`, `rpa_table_core.py`, `rpa_mail_owa.py`, `rpa_studio.py`) — semua tombol Play, Debug, Multi-Job, Scheduler, Screen Picker, Smart Recorder, Subfile Mapper, dan OWA Mail berjalan normal tanpa regresi.
2. **Seluruh 38 Aksi RPA Tetap Terbuka & Super Cepat Dicari (Tanpa Grouping Tersembunyi):**
   - **Always-Open Sidebar Action Toolbox:** Seluruh 38 aksi individu v18.2 (`fill:`, `fill_row:`, `read_near:`, `cursor_text:`, `if / else`, `while:`, `lookup:`, `var:`, `mark:`, `snap:`, `send_email:`, dll.) langsung terbuka di panel kiri Designer dengan kotak pencarian instan (`Enter` langsung tambah) dan filter opsional (`All` aktif default).
   - **Open 3-Column `+ Add Step` Palette:** Jendela palet 3 kolom lebar menampilkan semua 38 aksi secara terbuka dengan badge kategori berwarna & pencarian instan.
   - **Screen Picker `All` Open by Default:** Seluruh tombol aksi Screen Picker (`+ SMART FILL`, `+ FILL_AT`, `+ FILL_ROW`, `+ READ`, `+ SUBFILE`, `+ WAIT_TEXT`, `+ IF exists()`, `+ CURSOR_AT`, `+ MARK FIELD`, dll.) langsung tampil terbuka sekaligus.
3. **Multi-Key Row Match (`KEY1 && KEY2`) + Pinning (`+ Add Key` / `Ctrl+Drag`):**
   - Blok 2 atau lebih teks/kolom pada layar 5250 menggunakan tombol **`+ Add Key`** (atau tahan `Ctrl` saat blok) lalu klik **`+ FILL_ROW`** (`KEY1 && KEY2`) atau **`+ IF exists()`** (`exists("KEY1") and exists("KEY2")`).
4. **Live Data Preview Strip (5 Baris Excel/CSV + Drag Chip ke Field 5250):**
   - Panel lipat di bawah Designer menampilkan 5 baris pertama Excel/CSV + chip `[KOLOM]` yang dapat di-drag langsung ke kotak input layar 5250, plus tombol 1-klik **`▶ Test Row #1`**.

---

## Pembaruan Utama v17.0 – v18.1 Final

1. **Session `AUTO` (Launch New `.ws` + Snapshot Diff + Launch Lock):**
   - Mendukung `session: AUTO` di Single Run, Multi-Job Paralel, Scheduler, dan Settings.
   - Menggunakan *Snapshot Diff* (`before` vs `after`) untuk mendeteksi huruf sesi baru yang muncul setelah file `.ws` dibuka — aman untuk Multi-Job paralel (dilindungi *Server-Side Launch Lock*) dan tidak akan membajak sesi manual Anda.
   - Dilengkapi fallback otomatis ke `pcsws.exe` jika asosiasi `.ws` di laptop mengarah ke aplikasi lain (mis. ACS Portable).
2. **Standarisasi Bahasa UI Profesional (100% English Controls + Hint Bahasa Indonesia):**
   - Seluruh 63 dropdown, tombol (`Start`, `Validate`, `Scan Sessions`, `Use Data File`, `Update Source File`, `Skip Completed Rows`), tab, header, dan modal kini berbahasa Inggris profesional yang universal.
   - Keterangan fungsi (hint biru di bawah kartu, deskripsi palet langkah, dan buku panduan) tetap dalam Bahasa Indonesia yang mudah dipahami.
3. **Smart Button States & Session In-Use Guard Banner:**
   - Tombol seperti `Stop`, `Pause`, `Test 1 Row`, `Undo/Redo`, `Save`, `Apply to Visual`, `Clear BP`, `Stop All`, dan tombol aksi Screen Picker otomatis dinonaktifkan (*disabled*) saat belum waktunya diklik.
   - Jika sesi target sedang dipakai job lain, muncul banner peringatan kuning (`Session X is currently busy (...)`).
4. **Duration Picker Anti-Typo & Penyederhanaan Mode Monitor:**
   - Input durasi pada `while`/`do_while` Monitor, `wait_text`, `sleep`, dan `wait_ready` memakai `[Number] + [Unit Dropdown: ms/s/m/h/d/Unlimited]` beserta tombol preset klik cepat.
   - Mode `while`/`do_while` Monitor tidak lagi memakai `max_loop` di UI — cukup `Check Interval` dan `Max Wait Duration` (`Unlimited` didukung).
   - Dropdown `Occurrence` di `cursor_text` (`First (1)`, `Last (last)`, `Custom Index`).
5. **Ketangguhan Engine (Atomic Save & Graceful COM Retry):**
   - **Atomic Save:** Penyimpanan Excel/CSV/TXT menulis ke file `.tmp` terlebih dahulu sebelum `os.replace`, mencegah file rusak jika terjadi gangguan di tengah penyimpanan.
   - **Graceful COM Retry:** Percobaan ulang otomatis 3x (jeda 300ms + OIA reset) pada koneksi COM PCOMM untuk meredam error transien `External component has thrown an exception`.
6. **2 Mode Capture Screenshot (Aman saat PC5250 Minimized):**
   - `render_color` (Default) dan `render` (Klasik). Config lama `window` otomatis dinormalisasi ke `render_color`.
7. **Interactive Live 5250 Terminal di Screen Picker (`Control Mode` + `Pick Mode`):**
   - Kendalikan emulator PC5250 langsung dari browser Designer tanpa bolak-balik jendela: klik posisi kursor, ketik langsung pakai keyboard laptop, tekan bar tombol `ENTER`, `TAB`, `F1–F24`, `PgUp/PgDn`, `Field Exit`, `Reset`, toggle **5250 Color**, **Launch `.ws`**, dan tombol **Expand (Fullscreen)**.
   - Menggunakan *Persistent 32-bit COM Worker* (`InteractiveTerminalManager`) yang responsif (~100ms) dan otomatis melepas koneksi saat job berjalan agar COM tidak bentrok.
8. **Smart Action Recorder (`● Record`), Visual Subfile Mapper (`+ SUBFILE`), 1-Click Shortcuts & Variable Autocomplete (`[`):**
   - **Smart Action Recorder:** Saat `● Record` aktif di Control Mode, ketikan otomatis direkam menjadi `fill: "Label" = ...` (field password `PASS` otomatis disamarkan menjadi `[AUTH_PASS]`) dan tombol fungsi menjadi `press:`.
   - **Visual Subfile Mapper (`+ SUBFILE`):** Wizard interaktif drag-select baris & kolom tabel 5250 lengkap dengan pratinjau ekstraksi langsung sebelum menyisipkan `read_subfile:`.
   - **1-Click Shortcuts & Auto-Refresh:** Tombol `+ Wait Screen` (ambil judul layar baris 1–2), `+ Read Line 24` (deteksi kode pesan KSM/CPF/MCH baris 24), serta layar Picker otomatis me-refresh tiap selesai klik `▶` (Play langkah).
   - **Variable Autocomplete (`[`):** Ketik `[` di kotak input kartu mana pun untuk memunculkan menu dropdown otomatis berisi kolom Excel (dimuat otomatis di Designer), variabel skrip, `[TABLE]`, dan variabel sistem.


---

## Pembaruan Utama v16.4 Final

### 1. Perintah Marking Merah Terpisah (`mark:` — Khusus `snap:` & `snap_err:`)
Cukup pasang 1 atau banyak langkah **`mark:`** di atas `snap:` atau `snap_err:` — seluruh tanda blok/kotak/garis merah otomatis tergambar ke hasil PNG (`render_color` maupun `render` klasik), sementara perintah **`snap:`**, **`snap_err:`**, dan **`dump:`** tetap polos bersih seperti semula (**`dump:`** tidak diberi anotasi marking).

| Mode | Contoh DSL | Fungsi |
| :--- | :--- | :--- |
| **`field`** | `mark: field "Alamat 1" \| dir=right \| slot=1 \| label="ALAMAT"` | Mencari teks label lalu memblok merah **kotak field input** di dekatnya (gunakan `slot=all` untuk memblok seluruh slot input pada label tersebut). |
| **`text`** | `mark: text "[VKSM]" \| rows=4-20 \| occurrence=all \| style=box` | Mencari teks literal atau nilai variabel `[VAR]` lalu memblok merah posisi kemunculannya (`occurrence`: `1`, `last`, `all`). |
| **`coord`** | `mark: coord 4, 19, 10 \| style=underline \| label="CIF"` | Memblok merah koordinat `(Row, Col, Len)` secara langsung (mendukung multi-baris, mis. `coord 8-9, 19, 28`). |
| **`clear`** | `mark: clear` | Membersihkan semua antrean mark secara manual (selain otomatis bersih setelah `press:`/`type:` pasca-capture atau saat pindah baris `[LOOP]`). |

**Contoh Stacking Banyak Mark (Hanya Kena di `snap:` / `snap_err:`, `dump:` Tetap Polos):**
```text
mark: field "Alamat 1" | dir=right | slot=1 | style=fill | label="ALAMAT"
mark: text "[VKSM]" | style=box | label="KEY"
mark: coord 4, 19, 10 | style=underline | label="CIF"
snap:
dump: bukti_row_[ROW_INDEX].txt
save_img: BUKTI = [LAST_SNAP_IMG]
```

**Pratinjau Langsung di Screen Picker 5250:**
- Blok (drag) area di layar hijau Screen Picker, lalu klik tombol merah: **`+ MARK FIELD`**, **`+ MARK TEXT`**, atau **`+ MARK COORD`**.
- Aktifkan centang **`Red Marks`** di toolbar Screen Picker untuk langsung melihat pratinjau blok/kotak/garis merah secara *real-time*.

### 2. Penyembunyian Otomatis Karakter *Non-Display* (`DSPATR(ND)`)
- Seluruh karakter tersembunyi ber-atribut *Non-Display* (`0x27`, `0x2F`, `0x37`, `0x3F`, `disp=False`, termasuk metadata layar seperti `qQ T3;203;29` dan isi password) kini otomatis disaring menjadi spasi melalui `strip_hidden_5250_chars()` pada:
  - File teks **`dump:`** (`.txt`) & dump error otomatis **`snap_err:`**
  - Gambar mode **`render`** klasik
  - Layar **Debug Workbench** & **Interactive Screen Picker**
### 3. Koordinat Dinamis `[CURSOR_ROW]` / `[CURSOR_COL]` & Aritmetika Sederhana (Baru di v16.1)
Perintah berbasis koordinat **`read:`**, **`fill_at:`**, **`type_at:`**, **`cursor_at:`**, dan **`mark: coord`** kini mendukung variabel dinamis hasil pencarian `cursor_text:` (seperti `[CURSOR_ROW]`, `[CURSOR_COL]`) maupun offset aritmetika sederhana (`[CURSOR_ROW]+1`, `[CURSOR_COL]+4`), lengkap dengan proteksi aman bila pencarian tidak ditemukan (`CURSOR_ROW = 0` -> `READ_OK = False` tanpa crash).

```text
# Cari teks "A" di area baris 5-20 lalu ambil 1 baris penuh & pecah kolomnya
cursor_text: "A" | rows=5-20 | occurrence=1
if: [CURSOR_OK] == True {
    read: [VBARIS] = [CURSOR_ROW], 1, 80
    read: [VNAMA] = [CURSOR_ROW], [CURSOR_COL]+4, 25
    mark: coord [CURSOR_ROW], 1, 80 | style=fill | label="KETEMU"
    snap:
    save: DATA_BARIS = [VBARIS]
}
```
### 4. Perbaikan Ketat 1 Baris & 1 Arah — Anti-Bocor (Baru di v16.2)
Memperbaiki kebocoran pencarian field lintas baris maupun lintas arah pada **`fill_row:`**, **`fill:` / `fill_smart`**, **`focus:`**, dan **`mark: field`**:
- **`fill_row:`** berhenti tepat pada baris pertama yang cocok (mendukung filter 1 baris seperti `rows=11` atau `rows=[CURSOR_ROW]` maupun rentang `rows=8-18`), hanya mengambil field input di arah `left` atau `right` yang diminta pada baris tersebut tanpa fallback ke arah berlawanan, dan mengembalikan status `FIELD_NOT_FOUND_LEFT_IN_ROW` / `FIELD_NOT_FOUND_RIGHT_IN_ROW` bila kosong.
- **`fill_smart` & `focus_smart`:** Menambahkan filter arah ketat (`dir_filter`) pada `detect_label_candidate_fields()` agar `dir=left` tetap menemukan field kiri meski ada field di kanan, `dir=right` fokus 1 baris (tidak menyeret baris lanjutan kecuali `line > 1` diminta eksplisit), serta menghapus fallback `[tab]` yang melompat ke baris bawah (ditambah guard 1 baris pada `PS_PCOMM_WORKER`).
- **`mark: field` & Pratinjau Screen Picker:** Menghapus fallback ke arah/baris lain dan memastikan `slot=all` dengan `dir=right`/`dir=left` hanya menandai field pada baris label yang sama.
### 5. Normalisasi Karakter NULL (`\x00`) & Pencocokan Spasi Fleksibel Antar-Field (Baru di v16.3)
Menyelesaikan kegagalan pencarian saat memblok **2 field input sekaligus** (misalnya `"0001   123456"` atau gabungan variabel `"[CAB] [CIF]"`) untuk mengisi, memindahkan kursor, atau memberi mark merah pada **field ke-3**:
- **Sanitasi `\x00` -> Spasi:** Seluruh pembacaan layar 5250 (`PS_PCOMM_WORKER`, `PS_GRAB_SCREEN_SCRIPT`, `PcommBridge`, dan `normalize_5250_lines`) otomatis mengubah byte NULL (`\x00`) bawaan sisa kotak input 5250 menjadi spasi biasa tanpa menggeser kolom.
- **Pencocokan Spasi Fleksibel Baris Sama (`[ \t]+`):** `cursor_text:`, `fill_row:`, `fill:`/`fill_smart`, `focus:`, `mark: field`, `mark: text`, `wait_text:`, `exists()`, dan Live Preview **Screen Picker** otomatis mencocokkan teks multi-token meski jumlah spasi antar-field di layar 5250 berbeda-beda (sekaligus mengembalikan kolom akhir aktual hingga ujung Field 2 sehingga `dir=right` langsung mendarat tepat di Field 3).
- **Kursor Akhir Cocok pada `fill`/`focus` Worker:** Pada perintah `fill`/`focus` di `PS_PCOMM_WORKER`, kursor diletakkan di ujung akhir teks cocok sebelum `[tab]` sehingga pemblokiran 2 field input langsung melompat ke Field ke-3 (bukan berhenti di Field ke-2).
### 6. Hotfix Permanen Anti `[WinError 206]` saat Membuka Screen Picker / Engine PCOMM (Baru di v16.4)
Memperbaiki error Windows **`[WinError 206] The filename or extension is too long`** yang muncul ketika panjang argumen skrip `PS_PCOMM_WORKER` melampaui batas keras Windows `CreateProcessW` (32.767 karakter):
- **GZip + Base64 Chunked Environment Launcher (`build_ps_launch_args`):** Skrip `PS_PCOMM_WORKER` kini dikompres in-memory (`gzip` + Base64, ~9 KB) ke environment variable `_RPA_PS_GZ_0..N` dan dieksekusi lewat bootstrap `-EncodedCommand` singkat (~1.500 karakter).
- **100% AppLocker & ExecutionPolicy Safe:** Tidak menulis file `.ps1` sementara ke disk, tidak bentrok dengan `stdin` JSON RPC, dan diterapkan merata di `PcommBridge.start()` (`rpa_engine_as400.py`), `InteractiveTerminalManager._ensure_proc()`, serta `run_ps_json()` (`rpa_studio.py`).
### 7. Perbaikan Ketat 1 Baris Smart Fill, Boundary Guard Label Pendek & Hardening (Baru di v16.5)
Menuntaskan kebocoran lintas baris pada **Smart Fill** sekaligus memperbaiki beberapa bug halus hasil audit menyeluruh:
- **Ketat 1 Baris (`right`/`left`) di Picker, `Scan Form`, & Runtime:** Default `include_multiline=False` pada `detect_label_candidate_fields()`, penghapusan sapuan baris bawah dari `computeLocalCandidatesForSelection()` di `studio_ui.py`, serta guard `Number(cd.row) === info.r` di `+ SMART FILL` & `insertScannedGroups()` sehingga arah `right` maupun `left` **tidak pernah lagi mengambil field dari baris lain**.
- **Konsistensi Urutan Slot `left`:** Urutan slot arah kiri kini seragam di Screen Picker maupun Runtime (slot `#1` = field terdekat di sebelah kiri label).
- **Routing Single-Field `+ SMART FILL` dengan `spec`:** Langkah `fill:` tunggal hasil `+ SMART FILL` yang tersimpan di DSL dengan `spec=...` tetap dieksekusi melalui `fill_smart()` (Boundary Guard + 1-baris ketat + `field_exit` aman), tidak lagi jatuh ke `[tab]` mentah.
- **Boundary Guard Label Pendek 2 Huruf:** `_has_label_boundary()` (Python) dan `hasLabelBoundaryJS()` (UI JS) kini mengenali label pendek seperti `ID:`, `No:`, `CC:`, `RT:`, `RW:` sebagai batas label pada baris yang sama.
- **Hardening PowerShell, Keamanan & Stabilitas:** Sanitasi `\x00` pada `press` (`[LAST_LINE24]`) dan `PS_LIST_SESSIONS_SCRIPT`, pencocokan label 1 kata *case-insensitive* + guard baris sebelum `[fldext]` di `PS_PCOMM_WORKER`, masking `****` untuk field `PASS` di daftar *Semua Kotak Input Layar*, serta parsing aman `resolve_int_coord()` untuk `slot`/`line`/`len`/`max_pages`/`max_loop`.
### 8. Penyempurnaan UX/UI Modern, `rows=`/`occurrence=` Smart Fill & Retry Failed Rows (Baru di v17.0)
- **`rows=` & `occurrence=` pada `fill:`, `read_near:`, `focus:`, & `mark: field`:** Mengatasi layar AS/400 dengan label kembar pada baris berbeda (mis. `fill: "Date" = 15062026 | rows=12-16 | occurrence=2`) tanpa merusak kompatibilitas DSL lama.
- **`Retry Failed Rows Only` (`retry_failed_only: yes/no`):** Tombol 1-klik **`↻ Retry Failed`** & opsi centang di Tab `1. Run` untuk mengulang khusus baris Excel berstatus `GAGAL`/`ERROR`/`FAIL`.
- **Perombakan UX/UI Modern (100% Offline Vanilla HTML/CSS/JS):**
  - Toggle tema **Dark / Light Mode** 1-klik di Topbar (tersimpan otomatis di browser).
  - **Quick Command Palette (`Ctrl+K`)** untuk mencari/menambah langkah atau berpindah tab/section secara instan.
  - **Screen Picker 5250 Lebih Lega & Dinamis:** Pemilih arah langsung (`Field Dir: Auto | Right | Left | Below`) dengan highlight cyan *real-time*, *Floating Quick Action Bar* kontekstual setelah drag-select, serta 4 tab mini (`Input`, `Read & Flow`, `Cursor`, `Red Mark`) menggantikan dinding 19 tombol.
  - **Visual Designer Informatif:** Kartu berwarna per kategori + nomor pill `#1, #2...` + ringkasan dinamis + **Live Target Preview** di layar hijau saat hover kartu + counter jumlah langkah real-time di sidebar.
  - **Tab 1 Run Lebih Bersih:** Opsi lanjutan diringkas ke dalam accordion *Advanced Options*.
### 9. Mode Hapus Karakter Kanan (`Right Chars / Clear Mode` & `erase=no`) — Baru di v17.1
Mengganti opsi lama `Field Exit (yes/no)` dan centang `FE` yang rancu pada **semua** perintah isian (`fill:` tunggal, `fill:` multi-slot, `fill_at:`, dan `fill_row:`) menjadi dropdown 3 mode yang tegas:
- **`Clear Right (EraseEOF)`** (default ALPHA, DSL standar tanpa flag): menghapus isi lama ke kanan terlebih dahulu (`[eraseeof]`) lalu mengetik nilai baru.
- **`Clear + Field Exit (NUM/FER)`** (default NUM/SIGNED, DSL `field_exit=yes`): menghapus isi kanan + mengetik + menekan `[fldext]` agar field numerik/FER rata kanan dan valid.
- **`Overwrite Only (Keep Right)`** (DSL `erase=no`): **tidak** mengirim `[eraseeof]` dan **tidak** mengirim `[fldext]`; hanya menimpa karakter awal sesuai panjang input dan **mempertahankan seluruh karakter di sebelah kanan tetap utuh**.
### 10. Perombakan Kartu Designer, Multi-Select Blok, Reorder Nomor, 100% English Controls & Auto-History — Baru di v18.0
- **Header Kartu Bersih (3 Tombol + Popover Menu):** 8 ikon berjejal sebelumnya diringkas menjadi `▶` (Play), `⋯` (Menu Popover: `Inspect Match`, `Run From Here`, `Add Guard (IF)`, `Set Breakpoint`, `Disable Step`, `Copy Step`, `Duplicate`, `Move to #...`, `Delete`), dan `▾/▸` (Collapse), disertai judul Inggris jelas (`Fill by Label`, `Fill Table Row`, `Fill at Position`, dst.) dan chip DSL.
- **Multi-Select Blok + Sticky Bulk Action Bar + Copy/Paste Lintas Section:** Centang kotak pilih kartu (dukung `Shift+Click` untuk blok rentang kartu!) atau `Select All` untuk menjalankan `Run Selected`, `Copy` (`Ctrl+C`), `Paste` (`Ctrl+V`, lintas `[SETUP]`/`[LOOP]`/`[SUB]`/`[END]`), `Duplicate`, `Enable / Disable`, `Move to #`, dan `Delete` (`Delete`) sekaligus.
- **Ubah Urutan Tanpa Drag + Penanda Drop Tegas:** Klik langsung pil nomor `#1, #2...` pada kartu → ketik nomor tujuan → `Enter` untuk pindah urutan seketika; saat drag-and-drop, muncul garis hijau terang + badge `"Drop above #N"` / `"Drop below #N"`.
- **Standarisasi 100% English Controls + Hover Tooltip Bahasa Indonesia:** Seluruh label, tombol, dropdown, header tabel, dan modal kini 100% English general khas aplikasi (dikunci oleh Quality Gate `Test12`), sedangkan seluruh tooltip hover (`title`) dan hint tetap Bahasa Indonesia.
- **Quick `Inspect Match`, Config Auto-History (`configs\.history\`, maks. 15 versi + 1-klik `Restore`), Smart Typo/Table Pre-Flight Validator (`difflib`), & Forwarding Penuh `rows=`/`occurrence=` pada `read_near:` dan `focus:`.**
### 11. UX Kartu Seimbang, Sidebar Tanpa `[ON_ERROR]` Membingungkan & Upgrade Smart Recorder — Baru di v18.1
- **Tombol Cepat 1-Klik Langsung di Kartu (`Play` | `Duplicate` | `Delete` | `⋯` | `Collapse`):** Aksi harian langsung tampil 1-klik tanpa perlu membuka menu dulu, sementara aksi lanjutan tetap rapi di popover `⋯`.
- **Sidebar Designer Lebih Bersih:** `[ON_ERROR]` disembunyikan by default pada workflow baru agar alur cukup `Settings` → `Reference Tables` → `[SETUP]` → `[LOOP]` → `[END]` → `Subflows` (tetap 100% *backward-compatible*: otomatis tampil jika membuka config lama yang memiliki langkah di `[ON_ERROR]`).
- **Smart Action Recorder v18.1 (`● Record`):**
  - **1-Klik Langsung Rekam** dari Pick Mode (otomatis masuk Control Mode & auto-capture).
  - **Auto-Wait Otomatis:** Saat `ENTER`/`F1–F24`/`PgUp`/`PgDn` pindah ke layar baru, Recorder otomatis menyisipkan `wait_text:` judul layar baru agar bot stabil.
  - **Smart `Backspace` & Smart `Field Exit`:** `Backspace` langsung mengoreksi teks pada step terakhir (tanpa typo); `Field Exit` otomatis digabung ke `fill:` sebelumnya menjadi mode `Clear + Field Exit`.
  - **Live Recording HUD Strip:** Counter langkah live, **`Bind [VAR]...`** (1-klik ubah nilai demo ketikan terakhir menjadi kolom Excel `[KOLOM]`), **`+ Wait`**, **`+ Snap`**, **`+ Line 24`**, **`Undo Last`**, dan **`■ Stop`**.
---

## Struktur Paket (`RPAHEND/`)

| File | Fungsi |
| :--- | :--- |
| `rpa_table_core.py` | Parser/serializer DSL (termasuk `erase=no`, `rows`/`occurrence`, & `retry_failed_only`), evaluator ekspresi, mesin `[TABLE]`, Smart Field Matcher 5250, Universal Excel engine. |
| `rpa_engine_as400.py` | Engine RPA, worker COM 32-bit (`$doErase` guard untuk `[eraseeof]`/`[fldext]`, 3x graceful retry), forwarding penuh `rows`/`occurrence` (`fill`, `read_near`, `focus`, `mark`), Auto-Launch `AUTO` Snapshot Diff + `pcsws.exe` fallback, Atomic Save Excel/CSV/TXT, renderer `render_color` & `render` klasik, Subfile, Audit Pack. |
| `rpa_mail_owa.py` | Integrasi Outlook Web (M365 & Exchange On-Premise) multi-profil via Edge CDP headless/background tab, token dinamis, dan Auto-ZIP (`max_mb`). |
| `rpa_studio.py` | Entry point dual-mode (`--engine` & Web UI lokal), Smart Pre-Flight Typo/Table Validator (`difflib`), Config Auto-History & 1-Click Rollback (`configs\.history\`), Multi-Job Manager dengan *Server-Side Launch Lock*, Multi-Scheduler, DPAPI Vault. |
| `studio_ui.py` | Antarmuka Web Desktop v18.1 Final (100% English controls + Indonesian hover/hints, Quick 1-Click Play/Dup/Delete Cards + Popover, Sidebar bersih tanpa `[ON_ERROR]` membingungkan, Smart Recorder v18.1 + Auto-Wait + Live HUD + `Bind [VAR]`, Clickable `#N` Reorder, Crisp Drop Indicators, Multi-Select Bulk Action Bar + Cross-Section Copy/Paste, `Inspect Match`, `History` Rollback Modal, `Input Mode` 3-mode, Dark/Light Mode, `Ctrl+K` Palette). |
| `test_rpa_v18_1_suite.py` | Rangkaian unit test otomatis 23 suite / 45 test case (`python test_rpa_v18_1_suite.py`). |
| `HASIL_UNIT_TEST_v18_1.txt` | Laporan hasil verifikasi unit test v18.1 (**45/45 PASS**). |
| `CARA_COMPILE_1EXE.txt` | Panduan langkah demi langkah menjalankan unit test dan kompilasi 1-EXE di laptop kantor offline. |
| `README.md` | Dokumentasi teknis arsitektur & panduan kompilasi. |

---

## Menjalankan Unit Test & Build 1-EXE (PyInstaller)

Jalankan di PowerShell pada folder `RPAHEND` (lihat detail lengkap di `CARA_COMPILE_1EXE.txt`):

### 1. Jalankan Unit Test (Python Embedded Ready)
```powershell
python test_rpa_v18_1_suite.py
```

### 2. Compile Menjadi 1-EXE (`RPA_AS400_Studio.exe`)
```powershell
$PYI_EXE = "C:\Users\IT210301\Documents\PYTHON\python-3.14.10-embed-amd64\Scripts\pyinstaller.exe"

& $PYI_EXE --onefile --noconsole --clean --name RPA_AS400_Studio --paths . `
  --hidden-import=studio_ui `
  --hidden-import=rpa_table_core `
  --hidden-import=rpa_engine_as400 `
  --hidden-import=rpa_mail_owa `
  rpa_studio.py
```

Hasil executable berada di `dist\RPA_AS400_Studio.exe`.
