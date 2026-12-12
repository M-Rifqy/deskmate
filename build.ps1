# Build Deskmate jadi aplikasi Windows (+ installer kalau Inno Setup terpasang).
# Jalankan:  powershell -ExecutionPolicy Bypass -File build.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

python -m pip install -r requirements.txt pyinstaller

# 1. Buat ikon .ico dari sprites/icon.png
New-Item -ItemType Directory -Force build | Out-Null
python -c "import desktop_pet as d; d.make_icon_image(256).save('build/icon.ico', sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])"

# 2. Build aplikasi (mode onedir: lebih jarang dicurigai antivirus)
python -m PyInstaller --noconfirm --clean --onedir --windowed `
    --name Deskmate --icon build/icon.ico --add-data "sprites;sprites" desktop_pet.py

# 3. Buat installer kalau Inno Setup ada
$iscc = @(
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1

if ($iscc) {
    & $iscc installer.iss
    Write-Host "Installer: dist\Deskmate-Setup.exe"
} else {
    Write-Host "Inno Setup tidak ditemukan, installer dilewati. Aplikasi ada di dist\Deskmate\"
}
