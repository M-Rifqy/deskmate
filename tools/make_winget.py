"""
Tulis manifest winget untuk satu versi Deskmate.

Jalankan:  python tools/make_winget.py v2.0.0 dist/Deskmate-Setup.exe
Hasil:     packaging/winget/manifests/m/M-Rifqy/Deskmate/<versi>/*.yaml
Lalu kirim folder itu ke https://github.com/microsoft/winget-pkgs (pull request),
setelah installer-nya ada di GitHub Releases dan repo-nya public.
"""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ID = "M-Rifqy.Deskmate"
REPO_URL = "https://github.com/M-Rifqy/deskmate"


def main(tag, installer):
    version = tag.lstrip("v")
    sha = hashlib.sha256(Path(installer).read_bytes()).hexdigest().upper()
    url = f"{REPO_URL}/releases/download/{tag}/Deskmate-Setup.exe"
    out = ROOT / "packaging" / "winget" / "manifests" / "m" / "M-Rifqy" / "Deskmate" / version
    out.mkdir(parents=True, exist_ok=True)
    head = "# yaml-language-server: $schema=https://aka.ms/winget-manifest.{kind}.1.6.0.schema.json\n"
    files = {
        f"{ID}.yaml": head.format(kind="version") + f"""
PackageIdentifier: {ID}
PackageVersion: {version}
DefaultLocale: en-US
ManifestType: version
ManifestVersion: 1.6.0
""",
        f"{ID}.installer.yaml": head.format(kind="installer") + f"""
PackageIdentifier: {ID}
PackageVersion: {version}
InstallerType: inno
Scope: user
InstallModes:
  - interactive
  - silent
UpgradeBehavior: install
Installers:
  - Architecture: x64
    InstallerUrl: {url}
    InstallerSha256: {sha}
ManifestType: installer
ManifestVersion: 1.6.0
""",
        f"{ID}.locale.en-US.yaml": head.format(kind="defaultLocale") + f"""
PackageIdentifier: {ID}
PackageVersion: {version}
PackageLocale: en-US
Publisher: M-Rifqy
PublisherUrl: https://github.com/M-Rifqy
PackageName: Deskmate
PackageUrl: {REPO_URL}
License: MIT
LicenseUrl: {REPO_URL}/blob/main/LICENSE
ShortDescription: A pixel-art cat that lives on your Windows desktop.
Description: >-
  Deskmate is a cute pixel-art Ragdoll cat that walks along your taskbar, climbs on your windows,
  naps when you are away, plays with your cursor, and reminds you to take breaks and drink water.
Tags:
  - desktop-pet
  - cat
  - pixel-art
  - pomodoro
  - fun
ReleaseNotesUrl: {REPO_URL}/releases/tag/{tag}
ManifestType: defaultLocale
ManifestVersion: 1.6.0
""",
    }
    for name, text in files.items():
        (out / name).write_text(text.lstrip("\n").replace("\n\n", "\n", 1), encoding="utf-8")
    print(f"winget manifest: {out}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
