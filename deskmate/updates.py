"""Cek versi terbaru di GitHub Releases. Hanya dijalankan kalau pengguna memintanya
(menu "Check for updates") atau menyalakan cek otomatis di Settings."""
import json
import re
import urllib.request

from . import REPO, VERSION

API = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_PAGE = f"https://github.com/{REPO}/releases/latest"


def parse_version(text):
    nums = re.findall(r"\d+", text or "")
    return tuple(int(n) for n in nums[:3]) + (0,) * (3 - len(nums[:3]))


def is_newer(latest, current=VERSION):
    return parse_version(latest) > parse_version(current)


def fetch_latest(timeout=8):
    """Return (tag versi, url halaman rilis). Melempar exception kalau gagal."""
    req = urllib.request.Request(API, headers={"User-Agent": f"Deskmate/{VERSION}",
                                               "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["tag_name"], data.get("html_url") or RELEASES_PAGE
