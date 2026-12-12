# Deskmate

Kucing ragdoll kecil yang jalan-jalan, diam, dan tidur di atas taskbar Windows.

## Install (untuk pengguna)

1. Download `Deskmate-Setup.exe` dari halaman [Releases](https://github.com/M-Rifqy/deskmate/releases).
2. Jalankan installer. Tidak perlu hak admin.
3. Kalau muncul **"Windows protected your PC"**, klik **More info → Run anyway**.
   Ini muncul karena aplikasinya belum di-sign, bukan karena berbahaya.

## Cara pakai

- **Klik kiri + drag** kucing: angkat, lepas untuk menjatuhkan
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

## Sprite sendiri (opsional)

Taruh PNG transparan yang menghadap ke kanan di folder `sprites/`, di sebelah `desktop_pet.py` atau `Deskmate.exe`:

- `walk_0.png`, `walk_1.png`, ...
- `idle_0.png`, `idle_1.png`, ...

Kalau folder tidak ada, kucing digambar otomatis.
