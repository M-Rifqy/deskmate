# Deskmate

Kucing ragdoll pixel art yang jalan, lari, duduk, menoleh, lompat, dan tidur di atas taskbar Windows.

## Install (untuk pengguna)

1. Download `Deskmate-Setup.exe` dari halaman [Releases](https://github.com/M-Rifqy/deskmate/releases).
2. Jalankan installer. Tidak perlu hak admin.
3. Kalau muncul **"Windows protected your PC"**, klik **More info → Run anyway**.
   Ini muncul karena aplikasinya belum di-sign, bukan karena berbahaya.

## Cara pakai

- **Klik** kucing: dia senang (muncul hati). Kalau sedang tidur, dia terbangun bingung.
- **Klik kiri + drag** kucing: angkat (dia kaget, lama-lama kesal), lepas untuk menjatuhkan
- **Klik kanan** kucing, atau klik kanan **ikon kucing di tray** (pojok kanan bawah):
  - Sembunyikan / Tampilkan
  - Kecepatan: Pelan / Normal / Cepat
  - Jalan otomatis saat Windows menyala
  - Keluar
- Klik ikon tray untuk menampilkan atau menyembunyikan kucing dengan cepat.

Pengaturan disimpan di `%APPDATA%\Deskmate\config.json`.

## Menjalankan dari kode

Butuh Python 3.

```powershell
pip install -r requirements.txt
pythonw desktop_pet.py
```

## Build installer

Butuh [Inno Setup 6](https://jrsoftware.org/isinfo.php) untuk membuat installer.

```powershell
powershell -ExecutionPolicy Bypass -File build.ps1
```

Hasilnya:
- `dist\Deskmate\Deskmate.exe`: aplikasinya
- `dist\Deskmate-Setup.exe`: installer (kalau Inno Setup terpasang)

## Sprite

Gambar kucing ada di `sprites/`, dipotong dari `assets/spritesheet.webp`:

```powershell
python tools/slice_sprites.py --debug
```

Script ini mendeteksi tiap kucing di sheet, membuang label teks, membalik gambar supaya
menghadap ke kanan, dan menyamakan ukuran kanvasnya. Dengan `--debug`, kotak hasil
deteksi disimpan di `build/slice_debug.png` untuk dicek.

Nama file yang dipakai aplikasi: `idle_*`, `walk_*`, `run_*`, `sit_*`, `look_*`, `lie_*`,
`jump_*` (0 ancang-ancang, 1 naik, 2 turun, 3 mendarat), `sleep_0`, `love_0`, `happy_0`,
`scratch_0`, `confused_0`, `surprised_0`, `angry_0`, dan `icon.png` untuk ikon.
