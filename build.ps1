# Build Deskmate jadi aplikasi Windows (+ installer kalau Inno Setup terpasang).
# Jalankan:  powershell -ExecutionPolicy Bypass -File build.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

python -m pip install -r requirements.txt pyinstaller
if ($LASTEXITCODE -ne 0) { throw "pip install gagal" }

$version = python -c "import deskmate; print(deskmate.VERSION)"
Write-Host "Deskmate $version"

# 1. Buat ikon .ico dari sprite kucing
New-Item -ItemType Directory -Force build | Out-Null
python -c "from deskmate.sprites import icon_image; icon_image(256).save('build/icon.ico', sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])"
if ($LASTEXITCODE -ne 0) { throw "gagal membuat ikon" }

# 2. Build aplikasi (mode onedir: lebih jarang dicurigai antivirus).
#    Modul yang tidak dipakai dibuang supaya installer kecil.
$exclude = @("numpy", "yaml", "PIL.ImageQt", "PIL.ImageShow", "PIL.ImageGrab", "PIL.ImageCms",
             "PIL.SpiderImagePlugin", "tkinter.test", "unittest", "pydoc", "doctest",
             "lib2to3", "xmlrpc", "multiprocessing", "sqlite3", "distutils", "setuptools", "pip")
$excludeArgs = $exclude | ForEach-Object { "--exclude-module", $_ }
python -m PyInstaller --noconfirm --clean --onedir --windowed `
    --name Deskmate --icon build/icon.ico `
    --add-data "sprites;sprites" --add-data "sounds;sounds" `
    @excludeArgs deskmate.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller gagal" }

# 3. Buat installer kalau Inno Setup ada
$iscc = @(
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1

if ($iscc) {
    & $iscc "/DAppVersion=$version" installer.iss
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup gagal" }
    Write-Host "Installer: dist\Deskmate-Setup.exe"
} else {
    Write-Host "Inno Setup tidak ditemukan, installer dilewati. Aplikasi ada di dist\Deskmate\"
}
