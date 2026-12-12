<p align="center">
  <img src="sprites/icon.png" width="120" alt="Deskmate">
</p>

<h1 align="center">Deskmate</h1>

<p align="center">
  <b>Teman kucing kecil yang tinggal di atas taskbar kamu.</b><br>
  Dia jalan-jalan, lari, duduk, ketiduran, dan senang kalau kamu elus.
</p>

<p align="center">
  <a href="https://github.com/M-Rifqy/deskmate/releases/latest/download/Deskmate-Setup.exe"><b>⬇️ Download untuk Windows</b></a>
  &nbsp;·&nbsp;
  <a href="#cara-pakai">Cara pakai</a>
  &nbsp;·&nbsp;
  <a href="#pertanyaan-umum">FAQ</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4?logo=windows&logoColor=white" alt="Windows 10 | 11">
  <img src="https://img.shields.io/github/v/release/M-Rifqy/deskmate?label=versi&color=a8876f" alt="Versi">
  <img src="https://img.shields.io/badge/gratis-tanpa%20iklan-7cb87c" alt="Gratis">
</p>

<p align="center">
  <img src="docs/demo.gif" alt="Kucing Deskmate berjalan di atas taskbar" width="720">
</p>

---

## Apa itu Deskmate?

Deskmate adalah **desktop pet**: kucing ragdoll bergaya pixel art yang hidup di layar komputermu.
Dia berjalan di atas taskbar sementara kamu bekerja, tanpa mengganggu jendela lain.
Kadang dia lari, kadang duduk melihat sekeliling, dan kalau sudah capek, dia rebahan lalu tidur.

Cocok untuk menemani kerja, belajar, atau sekadar membuat desktop terasa lebih hidup. 🐾

## Kenali tingkahnya

<p align="center">
  <img src="docs/poses.png" alt="Pose-pose kucing Deskmate" width="860">
</p>

| Kapan | Apa yang dia lakukan |
|---|---|
| 🐾 Sendirian | Jalan santai, sesekali lari, duduk, menoleh ke sekeliling, atau melompat |
| 😺 Lagi iseng | Garuk-garuk, terlihat senang, atau bingung sendiri |
| 😴 Mulai capek | Rebahan, lalu tidur dengan "zzz", dan bangun sendiri setelahnya |
| 💕 Kamu klik | Dia senang dan muncul hati |
| ❓ Kamu klik saat tidur | Dia terbangun kebingungan |
| ❗ Kamu angkat | Dia kaget. Kalau terlalu lama diangkat, dia jadi kesal 💢 |
| 🪂 Kamu lepas | Dia jatuh dan mendarat lagi di taskbar |

## Fitur

- **Selalu di atas, tidak menghalangi**: kucing kecil berada di atas jendela lain, tapi hanya sebesar tubuhnya.
- **Interaktif**: klik untuk mengelus, drag untuk memindahkan.
- **Ikon di tray**: semua pengaturan ada di menu, tidak perlu tahu trik khusus.
- **Atur kecepatan**: Pelan, Normal, atau Cepat.
- **Jalan otomatis saat Windows menyala**: bisa dinyalakan atau dimatikan kapan saja.
- **Ringan & offline**: tidak butuh internet, tidak mengumpulkan data apa pun.
- **Mudah dipasang dan dihapus**: installer biasa, tidak perlu hak admin.

## Install

1. **[Download `Deskmate-Setup.exe`](https://github.com/M-Rifqy/deskmate/releases/latest/download/Deskmate-Setup.exe)**
2. Buka file tersebut, lalu ikuti langkah instalasinya.
3. Selesai! Kucingmu akan muncul di atas taskbar.

> [!NOTE]
> Windows mungkin menampilkan **"Windows protected your PC"**. Klik **More info → Run anyway**.
> Peringatan ini muncul karena Deskmate belum memiliki sertifikat *code signing* (berbayar), bukan karena berbahaya.
> Kode sumbernya terbuka di repo ini dan bisa diperiksa siapa saja.

## Cara pakai

| Aksi | Hasil |
|---|---|
| **Klik** kucing | Elus dia 💕 |
| **Klik + drag** kucing | Angkat dan pindahkan |
| **Klik kanan** kucing | Buka menu |
| **Klik** ikon kucing di tray | Tampilkan / sembunyikan kucing |
| **Klik kanan** ikon di tray | Buka menu |

**Isi menu:**

- **Sembunyikan / Tampilkan**: istirahatkan kucing sebentar
- **Kecepatan**: Pelan · Normal · Cepat
- **Jalan otomatis saat Windows menyala**
- **Keluar**

> [!TIP]
> Ikon tray kadang tersembunyi di balik tanda **^** di pojok kanan bawah.
> Drag ikon kucing ke taskbar supaya selalu terlihat.

## Pertanyaan umum

<details>
<summary><b>Apakah Deskmate aman?</b></summary>

Ya. Deskmate tidak memakai internet, tidak mengumpulkan data, dan tidak butuh hak admin.
Satu-satunya yang dia simpan adalah pengaturanmu di `%APPDATA%\Deskmate\config.json`.
Seluruh kode sumbernya ada di repo ini.
</details>

<details>
<summary><b>Antivirus saya menandai Deskmate sebagai virus.</b></summary>

Ini *false positive* yang cukup umum terjadi pada aplikasi Python yang dibundel jadi `.exe`.
Kamu bisa menambahkan Deskmate ke daftar pengecualian antivirus, atau menjalankannya langsung dari kode sumber
(lihat [Untuk developer](#untuk-developer)).
</details>

<details>
<summary><b>Bagaimana cara menutup Deskmate?</b></summary>

Klik kanan kucing atau ikon tray, lalu pilih **Keluar**.
</details>

<details>
<summary><b>Bagaimana cara menghapus (uninstall)?</b></summary>

Buka **Settings → Apps**, cari **Deskmate**, lalu klik **Uninstall**.
Pengaturan "jalan otomatis" juga ikut dibersihkan.
</details>

<details>
<summary><b>Kenapa kucingnya tidak muncul di monitor kedua?</b></summary>

Untuk saat ini Deskmate hanya berjalan di taskbar monitor utama.
</details>

<details>
<summary><b>Apakah bisa di Mac atau Linux?</b></summary>

Belum. Saat ini Deskmate hanya tersedia untuk Windows 10 dan 11.
</details>

---

## Untuk developer

<details>
<summary><b>Menjalankan dari kode sumber</b></summary>

Butuh Python 3.10+.

```powershell
pip install -r requirements.txt
pythonw desktop_pet.py
```
</details>

<details>
<summary><b>Build aplikasi & installer</b></summary>

Butuh [Inno Setup 6](https://jrsoftware.org/isinfo.php) untuk membuat installer.

```powershell
powershell -ExecutionPolicy Bypass -File build.ps1
```

Hasilnya:
- `dist\Deskmate\Deskmate.exe`: aplikasinya
- `dist\Deskmate-Setup.exe`: installer
</details>

<details>
<summary><b>Mengganti atau memperbarui sprite</b></summary>

Gambar kucing di `sprites/` dipotong otomatis dari `assets/spritesheet.webp`:

```powershell
python tools/slice_sprites.py --debug
```

Script ini mendeteksi tiap kucing di sheet, membuang label teks, membalik gambar supaya menghadap ke kanan,
dan menyamakan ukuran kanvasnya. Dengan `--debug`, kotak hasil deteksi disimpan di `build/slice_debug.png`.

Nama file yang dipakai aplikasi:

| File | Kegunaan |
|---|---|
| `idle_*`, `walk_*`, `run_*`, `sit_*`, `look_*` | Animasi berulang |
| `lie_*` | Rebahan (juga diputar terbalik saat bangun) |
| `jump_0` … `jump_3` | Ancang-ancang, naik, turun, mendarat |
| `sleep_0`, `love_0`, `happy_0`, `scratch_0`, `confused_0`, `surprised_0`, `angry_0` | Pose tunggal |
| `icon.png` | Ikon tray & aplikasi |

Setelah mengganti sprite, perbarui gambar README dengan:

```powershell
python tools/make_readme_media.py
```
</details>

<details>
<summary><b>Struktur proyek</b></summary>

```
desktop_pet.py            aplikasi utama
sprites/                  frame animasi kucing (hasil potongan)
assets/spritesheet.webp   sprite sheet asli
tools/slice_sprites.py    pemotong sprite sheet
tools/make_readme_media.py  pembuat gambar README
docs/                     gambar untuk README
build.ps1                 build exe + installer
installer.iss             script installer (Inno Setup)
```
</details>

---

<p align="center">Dibuat dengan 🤍 oleh <a href="https://github.com/M-Rifqy">M-Rifqy</a></p>
