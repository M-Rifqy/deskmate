"""Cek versi terbaru di GitHub Releases dan pasang otomatis.

Cek hanya dijalankan kalau pengguna memintanya (menu "Check for updates") atau menyalakan
cek otomatis di Settings. Update dipasang hanya setelah pengguna mengekliknya.
"""
import json
import os
import re
import subprocess
import urllib.request
from pathlib import Path

from . import REPO, VERSION

API = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_PAGE = f"https://github.com/{REPO}/releases/latest"
ASSET = "Deskmate-Setup.exe"
MIN_SIZE = 1_000_000            # installer asli ~16 MB; lebih kecil dari ini pasti bukan installer


def parse_version(text):
    nums = re.findall(r"\d+", text or "")
    return tuple(int(n) for n in nums[:3]) + (0,) * (3 - len(nums[:3]))


def is_newer(latest, current=VERSION):
    return parse_version(latest) > parse_version(current)


def _request(url, accept):
    return urllib.request.Request(url, headers={"User-Agent": f"Deskmate/{VERSION}", "Accept": accept})


def parse_release(data):
    """(tag, url halaman rilis, url download installer atau None) dari JSON GitHub."""
    asset = next((a.get("browser_download_url") for a in data.get("assets", [])
                  if a.get("name") == ASSET), None)
    return data["tag_name"], data.get("html_url") or RELEASES_PAGE, asset


def fetch_latest(timeout=8):
    """Return (tag versi, url halaman rilis, url installer). Melempar exception kalau gagal."""
    with urllib.request.urlopen(_request(API, "application/vnd.github+json"), timeout=timeout) as resp:
        return parse_release(json.loads(resp.read().decode("utf-8")))


def download(url, dest, timeout=30):
    """Unduh installer ke `dest` (lewat file .part dulu). Melempar exception kalau gagal / bukan exe."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    with urllib.request.urlopen(_request(url, "application/octet-stream"), timeout=timeout) as resp, \
            open(part, "wb") as f:
        while True:
            chunk = resp.read(1 << 16)
            if not chunk:
                break
            f.write(chunk)
    check_installer(part)
    os.replace(part, dest)
    return dest


def check_installer(path):
    path = Path(path)
    with open(path, "rb") as f:
        head = f.read(2)
    if head != b"MZ" or path.stat().st_size < MIN_SIZE:
        path.unlink(missing_ok=True)
        raise ValueError("downloaded file is not the Deskmate installer")


def installer_command(setup, pid):
    """Perintah tersembunyi: tunggu aplikasi ini tertutup, lalu pasang diam-diam dan buka lagi."""
    q = str(setup).replace("'", "''")
    script = (f"Wait-Process -Id {int(pid)} -Timeout 60 -ErrorAction SilentlyContinue; "
              f"Start-Process -FilePath '{q}' "
              "-ArgumentList '/SILENT','/SUPPRESSMSGBOXES','/NORESTART','/RELAUNCH=1'")
    return ["powershell.exe", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden",
            "-ExecutionPolicy", "Bypass", "-Command", script]


def launch_installer(setup, pid):
    # tanpa jendela konsol; jangan pakai DETACHED_PROCESS (PowerShell tidak jalan tanpa konsol)
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    subprocess.Popen(installer_command(setup, pid), creationflags=flags, close_fds=True)
