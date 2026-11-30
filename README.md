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
- 🏷️ Menggunakan metode FIFO dalam mengelolaan item
- 🌱 Tersedia ringkasan penjualan

## Screenshot

<p align="center">
  <img src="assets\git\jendela_sales.png" width="48%" alt="Jendela Sales" />
  <img src="assets\git\Jendela_Belanja.png" width="48%" alt="Jendela Belanja" />
  <img src="assets\git\Jendela_laporan.png" width="48%" alt="Jendela Laporan" />
  <img src="assets\git\Jendela_stok.png" width="48%" alt="Jendela Stok" />
</p>

## Informasi
![Status Build](https://img.shields.io/badge/Windows_.exe-Belum_Tersedia_(WIP)-orange?style=for-the-badge)
> **Catatan Pengembangan:** Paket instalasi `.exe` saat ini belum tersedia karena aplikasi masih dalam tahap pengembangan aktif. Sementara waktu, aplikasi hanya dapat dijalankan langsung dari *source code*.

# Build App Milikmu Sendiri
## 1. Prasyarat dan Instalasi Library

> **Tutorial ini sudah tidak valid**: App telah mengupgrade keamanan menggunakan system Random DEK + Windows DPAPI + Entropy app. masih terdapat rencana pengembangan lanjutan sehingga belum terdapat tutorial yang tepat.

Pastikan Anda menggunakan **Python 3.12+** di dalam *virtual environment* proyek, lalu instal dependensi berikut:

```bash
pip install -r requirements.txt
```

**Khusus Pengguna Windows:**
Kompilasi Cython membutuhkan kompilator C/C++. Pasang **Build Tools for Visual Studio** dan centang beban kerja **Desktop development with C++** sebelum melanjutkan ke tahap kompilasi.


## 2. Setup Enkripsi Database (SQLCipher & Cython Vault)

Repositori ini menggunakan **SQLCipher (AES-256)** untuk mengenkripsi database SQLite lokal. Demi keamanan, file kunci asli (`database/db_vault.pyx`) dan hasil kompilasi binernya (`.pyd`) tidak disertakan di dalam repositori Git.

Ikuti tahap di bawah ini untuk membangun modul kunci secara lokal sebelum menjalankan aplikasi.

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
> 1. Salin file templat `database/db_vault.example.py` dan ubah namanya menjadi `database/db_vault.pyx`.
> 2. Buka `database/db_vault.pyx`, lalu ganti nilai `_MASK`, `_PART_A`, `_PART_B`, dan `_SALT_MASKED` dengan hasil dari Tahap A.
> ```bash
> # Contoh Ilustrasi
> _MASK = 0x3D
> _PART_A = bytes([0x35, 0x85, 0x87, 0x29, 0xF6, 0x70, 0xF2, 0x4D])
> _PART_B = bytes([0x44, 0xA9, 0x52, 0x34, 0xAD, 0x8F, 0x32, 0xC0])
> _SALT_MASKED = bytes([
>     0xEE, 0xA2, 0x11, 0xE6, 0xA7, 0xA8, 0x4A, 0x1E, 
>     0x03, 0xC8, 0xB7, 0x82, 0x9A, 0xB9, 0x64, 0x58
>     ])
> ```
> 3. Ubah definisi fungsi perakit kunci agar menjadi fungsi internal C (`cdef`) sehingga tidak dapat dipanggil dari luar modul Python:
> ```bash
> cdef str _assemble_raw_hex_key():
>    cdef bytes seed = bytes(byte ^ _MASK for byte in (_PART_A + _PART_B))
>    cdef bytes salt = bytes(byte ^ _MASK for byte in _SALT_MASKED)
>    cdef bytes raw_key = hashlib.pbkdf2_hmac(
>        hash_name="sha512",
>        password=seed,
>        salt=salt,
>        iterations=256000,
>        dklen=32,
>    )
>    return raw_key.hex()
> ```
> 4. Pada fungsi `open_secure_connection`, pastikan variabel kunci juga bertipe `cdef str`:
> ```bash
> cdef str hex_key = _assemble_raw_hex_key()
> ```
> 5. hasil akhir tampak seperti berikut:
> ```bash
> # cara cepat: cukup copy dan paste kode ini untuk ke-2 fungsi
> cdef str _assemble_raw_hex_key():
>     """Merakit bahan kunci ter-XOR dan menurunkannya menjadi kunci AES-256.
> 
>     Returns:
>         String heksadesimal 64 karakter untuk PRAGMA key SQLCipher.
>     """
>     cdef bytes seed = bytes(byte ^ _MASK for byte in (_PART_A + _PART_B))
>     cdef bytes salt = bytes(byte ^ _MASK for byte in _SALT_MASKED)
>     cdef bytes raw_key = hashlib.pbkdf2_hmac(
>         hash_name="sha512",
>         password=seed,
>         salt=salt,
>         iterations=256000,
>         dklen=32,
>     )
>     return raw_key.hex()
>
>
> def open_secure_connection(db_path: Path) -> Any:
>     """Membuka koneksi SQLCipher terverifikasi tanpa mengembalikan nilai kunci.
> 
>     Args:
>         db_path: Lokasi file database SQLCipher.
> 
>     Returns:
>         Objek koneksi database SQLCipher yang aktif.
> 
>     Raises:
>         RuntimeError: Jika dekripsi database gagal saat verifikasi skema.
>     """
>     cdef str hex_key = _assemble_raw_hex_key()
>     conn = sqlcipher.connect(str(db_path))
>     try:
>         conn.execute(f"PRAGMA key = \"x'{hex_key}'\";")
>         conn.execute("PRAGMA cipher_compatibility = 4;")
>         conn.execute("SELECT count(*) FROM sqlite_master;").fetchone()
>     except sqlcipher.DatabaseError as exc:
>         conn.close()
>         raise RuntimeError("Gagal membuka koneksi database terenkripsi.") from exc
>     return conn
> ```
> ### C. Kompilasi Modul Kunci ke Biner (`.pyd`)
> Jalankan perintah kompilasi Cython dari direktori akar proyek:
>```bash
>python setup_vault.py build_ext --inplace
>```

Jika semua langkah berhasil, file biner seperti `database/db_vault.cp312-win_amd64.pyd` (atau `.so` pada Linux/macOS) akan muncul di dalam folder `database/`.

**Pembersihan Artefak Build:**
Hapus file antara `database/db_vault.c` dan folder `build/` setelah kompilasi selesai agar kode C hasil generasi Cython tidak tertinggal di direktori kerja.

```bash
Remove-Item -Recurse -Force build -ErrorAction SilentlyContinue
Remove-Item -Force util/helper/database/db_vault.c -ErrorAction SilentlyContinue
```

## 3. App Siap
Konfigurasi Dasar yang harus kamu tau
* mengganti ikon taskbar buka `main.py` line 102
* mengganti ikon & title titlebar buka `customwindowtitlebar.py` line 365-367

lalu jalankan
```bash
python main.py
```
**Build sesuka hati dengan tetap menghormati [lisensi GPL.3-0](https://github.com/Adib-Bahaudin/Rebuild-POS#GPL-3.0-1-ov-file)**
