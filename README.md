<div align="center">
  <h1>
  <picture>
    <img src="assets/git/banner.svg" alt="Point Of Sale" width="610">
  </picture>
  </h1>

[![LICENSE](https://img.shields.io/badge/LICENSE-GPL%20v3-red?style=flat&logo=gplv3&logoColor=%23BD0000&logoSize=auto&labelColor=white)](https://github.com/Adib-Bahaudin/Rebuild-Point_Of_Sale/blob/main/LICENSE)
[![PYTHON](https://img.shields.io/badge/PYTHON-3.12-informational?style=flat&logo=python&logoColor=%233776AB&logoSize=auto&labelColor=white)](https://www.python.org/downloads/latest/python3.12/)
[![DATABASE](https://img.shields.io/badge/DATABASE-SQLite-informational?style=flat&logo=sqlite&logoColor=%23003B57&logoSize=auto&labelColor=white&color=%23003B57)](https://www.sqlite.org/)
[![SECURITY](https://img.shields.io/badge/SECURITY-SQLCipher-informational?style=flat&logo=letsencrypt&logoColor=%23003A70&logoSize=auto&labelColor=white&color=%23003A70)](https://www.zetetic.net/sqlcipher/)
[![GUI](https://img.shields.io/badge/GUI-PYSide6-informational?style=flat&logo=pypi&logoColor=%233775A9&logoSize=auto&labelColor=white&color=%2341CD52)](https://pypi.org/project/PySide6/)
</div>

<p align="center">
  <em>Didedikasikan untuk UMKM dalam negeri, tidak untuk diperjualbelikan</em>
</p>

</br>

## Fitur Unggulan
- 🛂 Login cepat, hanya menggunakan satu form
- 🚧 Offline dan Enkripsi database dengan sangat kuat
- 📈 Dibangun untuk memenuhi kebutuhan kasir UMKM
- 🏷️ Menggunakan metode FIFO dalam mengelolaan stok barang
- 🌱 Tampilan GUI yang penuh warna

## Screenshot

<p align="center">
  <img src="assets/git/Jendela_Penjualan.png" width="48%" alt="Jendela Sales" />
  <img src="assets\git\Jendela_Belanja.png" width="48%" alt="Jendela Belanja" />
  <img src="assets\git\Jendela_laporan.png" width="48%" alt="Jendela Laporan" />
  <img src="assets\git\Jendela_stok.png" width="48%" alt="Jendela Stok" />
</p>
</br>

# Download
![Status Build](https://img.shields.io/badge/Windows_.exe-Release-orange?style=for-the-badge)

<p><!-- APP_VERSION_START -->Versi stabil - 2.4.2 - <a href="https://github.com/Adib-Bahaudin/Rebuild-PointOfSale/releases/tag/v2.4.2">Release</a><!-- APP_VERSION_END --></p>

> **Catatan Pengembangan:** Fitur auto update tidak dapat dimatikan. untuk memastikan pengguna selalu menggunakan versi terbaru.

<div align="center">
  <h3> 📬 Kontak Saran Pengembang </h3>
  <a href="https://discord.gg/MNmZXx7uq" target="_blank">
    <img src="https://img.shields.io/badge/Discord-Gabung%20Server-5865F2?style=for-the-badge&logo=discord&logoColor=white" alt="Discord" />
  </a>
  <a href="https://t.me/de_mover2" target="_blank">
    <img src="https://img.shields.io/badge/Telegram-Chat%20Langsung-26A5E4?style=for-the-badge&logo=telegram&logoColor=white" alt="Telegram" />
  </a>
  <a href="mailto:2342.jenius@gmail.com?subject=Saran%20dan%20Masukan">
    <img src="https://img.shields.io/badge/Email-Kirim%20Pesan-EA4335?style=for-the-badge&logo=gmail&logoColor=white" alt="Email" />
  </a>
</div>

</br>

# Build App Milikmu Sendiri
## 1. Prasyarat dan Instalasi Library

Pastikan Anda menggunakan **Python 3.12+** di dalam *virtual environment* proyek, lalu instal dependensi berikut:

```bash
pip install -r requirements.txt
```

**Khusus Pengguna Windows:**
Kompilasi Cython membutuhkan kompilator C/C++. Pasang **Build Tools for Visual Studio** dan centang beban kerja **Desktop development with C++** sebelum melanjutkan ke tahap kompilasi.


## 2. Setup Enkripsi Database (SQLCipher & Cython Vault)

Repositori ini menggunakan **SQLCipher (AES-256)** dengan kunci kombinasi (Random DEK + Windows DPAPI + Entropy db_vault) untuk mengenkripsi database SQLite lokal.

Ikuti tahap di bawah ini untuk membangun Entropy db_vault sebelum menjalankan aplikasi.

> [!TIP]
> ### A. Membangkitkan Bahan Kunci & Recovery Key
> Jalankan skrip utilitas berikut satu kali untuk menghasilkan byte kunci ter-XOR acak beserta *Recovery Key*:
> ```python
> python util/helper/database/init/generate_vault_bytes.py
>```
> Skrip akan mencetak:
> * `_MASK`
> * `_PART_A`
> * `_PART_B`
> * `_SALT_MASKED`
> * `RECOVERY_KEY_HEX` (64 karakter heksadesimal)
> **Penting:** Simpan `RECOVERY_KEY_HEX` secara luring di tempat yang aman (misalnya pengelola sandi atau catatan cetak). Kunci ini diperlukan jika suatu saat Anda harus membuka atau memulihkan file `.db` diluar aplikasi ([*DB Browser for SQLite*]()).
> ### B. Menyiapkan `util/helper/database/db_vault.pyx`
> 1. Salin file templat `database/db_vault.pyx.example` dan ubah namanya menjadi `database/db_vault.pyx`.
> 2. Buka `database/db_vault.pyx`, lalu ganti nilai `_MASK`, `_PART_A`, `_PART_B`, dan `_SALT_MASKED` dengan hasil dari Tahap A.
> ```bash
> # Contoh Ilustrasi
> cdef int _MASK = 0x3D
> cdef bytes _PART_A = bytes([0x35, 0x85, 0x87, 0x29, 0xF6, 0x70, 0xF2, 0x4D])
> cdef bytes _PART_B = bytes([0x44, 0xA9, 0x52, 0x34, 0xAD, 0x8F, 0x32, 0xC0])
> cdef bytes _SALT_MASKED = bytes([
>     0xEE, 0xA2, 0x11, 0xE6, 0xA7, 0xA8, 0x4A, 0x1E, 
>     0x03, 0xC8, 0xB7, 0x82, 0x9A, 0xB9, 0x64, 0x58
>     ])
> ```
> ### C. Kompilasi Modul Kunci ke Biner (`.pyd`)
> Jalankan perintah kompilasi Cython dari direktori akar proyek:
>```bash
>python setup_vault.py build_ext --inplace
>```
> ### D. Pembersihan Artefak Build: 
> Hapus file antara database/db_vault.c dan folder build/ setelah kompilasi selesai agar kode C hasil generasi Cython tidak tertinggal di direktori kerja.
> ```bash
> Remove-Item -Recurse -Force build -ErrorAction SilentlyContinue
> Remove-Item -Force database/db_vault.c -ErrorAction SilentlyContinue
> ```
> </br>

Jika semua langkah berhasil, file biner seperti `database/db_vault.cp312-win_amd64.pyd` akan muncul di dalam folder `database/`.

## 3. Model Keamanan Database

Aplikasi memakai pertahanan berlapis pada modul brankas terkompilasi:

- **Identitas host asli.** `db_vault` membaca executable host melalui `GetModuleFileNameW`, bukan `sys.executable` atau `sys.frozen`. Hanya `BarokahPOS.exe` (profil produksi) dan `python.exe`/`pythonw.exe` (profil pengembangan) yang dikenali.
- **Rantai pemanggilan.** Setiap pembukaan database harus berasal dari `main.py` atau dari worker `_BackupRestoreWorker` pada modul `util.core.user_helper`. `python -c`, `python -m`, `runpy`, `exec`, REPL, debugger, dan skrip yang mengimpor `database.db_connection` langsung akan ditolak.
- **Kebijakan pemanggil.** Factory koneksi, pembukaan koneksi, ekspor backup, dan probe brankas masing-masing memiliki daftar modul pemanggil yang diizinkan.
- **Pemisahan data pengembangan.** Eksekusi sumber hanya boleh memakai `barokah_database.db` di akar repositori dan `vault.dev.bin`. Menyalin `vault.bin` produksi ke repositori tidak membuatnya dapat dipakai oleh `python main.py`.
- **Integritas biner.** `bootstrap_integrity.py` memverifikasi manifest SHA-256 dan tanda tangan Ed25519 atas `database/db_vault*.pyd` sebelum modul aplikasi diimpor. Verifikasi Authenticode dapat diaktifkan lewat manifest.

### Migrasi vault pengembangan

Versi sebelumnya memakai `vault.bin` di akar repositori. Sekarang jalur pengembangan memakai `vault.dev.bin`:

```powershell
Rename-Item vault.bin vault.dev.bin
```

Jika Anda ingin mempertahankan `vault.bin` sebagai arsip, salin terlebih dahulu lalu ubah nama salinannya. Jangan menghapus vault lama sebelum memastikan database pengembangan dapat dibuka. Database pengembangan yang sudah ada memakai DEK yang sama, sehingga `vault.dev.bin` harus berasal dari vault lama, bukan vault acak baru.

### Seeder data pengujian

Seeder hanya dapat dijalankan melalui entry point aplikasi:

```powershell
python main.py --dev-seed
python main.py --dev-seed D:\path\barokah_database.db
BarokahPOS.exe --dev-seed
```

Seeder ditolak pada mode produksi dan menolak database di luar direktori proyek.

### Manifest dan tanda tangan rilis

1. Bangkitkan kunci Ed25519 sekali di luar repositori:

   ```powershell
   .\.venv\Scripts\python.exe tools\generate_signing_key.py --out D:\kunci\barokah_manifest.pem
   ```

2. Tempelkan kunci publik base64 yang dicetak ke `_ED25519_PUBLIC_KEY_B64` di `bootstrap_integrity.py`.
3. Saat build, set `BPS_MANIFEST_KEY` ke path kunci privat agar manifest ditandatangani. Tanpa variabel ini, build lokal menulis manifest tanpa tanda tangan.
4. Untuk Authenticode, set `BPS_SIGN_CERT` (thumbprint sertifikat) dan pastikan `signtool` tersedia. Set `BPS_REQUIRE_AUTHENTICODE=1` bila verifikasi Authenticode wajib.
5. `build_release.py` menolak pengemasan jika guard tidak ada di `db_vault.pyx`, manifest hilang, atau digest `.pyd` tidak cocok.

### Batasan yang tidak diklaim

Guard ini tidak melindungi dari DLL injection ke proses yang sedang berjalan, dump memori, patching biner oleh pengguna dengan hak yang sama, atau penyerang dengan hak Administrator/SYSTEM. Guard juga bergantung pada frame Python asli; build Nuitka wajib memakai `--python-frames` dan harus diuji pada build standalone.

## 4. App Siap
Konfigurasi Dasar yang harus kamu tau
* mengganti ikon taskbar buka `main.py` line ~102
* mengganti ikon & title titlebar buka `customwindowtitlebar.py` line ~365-367

lalu jalankan
```bash
python main.py
```
**Build sesuka hati dengan tetap menghormati [lisensi GPL.3-0](https://github.com/Adib-Bahaudin/Rebuild-POS#GPL-3.0-1-ov-file)**
