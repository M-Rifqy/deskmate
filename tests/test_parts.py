"""Tes pengaturan, teks, lingkungan, pengingat, sprite, dan cek pembaruan."""
import json
import tempfile
import unittest
from pathlib import Path

from deskmate import updates
from deskmate.brain import ANIMS
from deskmate.config import DEFAULTS, Config
from deskmate.i18n import STRINGS, tr
from deskmate.reminders import Reminders
from deskmate.sprites import PROP_PREFIX, available_skins, cat_box, load_frames
from deskmate.winapi import covers
from deskmate.world import World

MON = ((0, 0, 1920, 1080), (0, 0, 1920, 1040))


class ConfigTests(unittest.TestCase):
    def test_defaults_and_migration(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "config.json"
            path.write_text(json.dumps({"speed": "Pelan", "cats": 9, "size": "Huge",
                                        "sound": "yes", "welcomed": True, "junk": 1}))
            cfg = Config.load(path)
            self.assertEqual(cfg["speed"], "Slow")          # nama lama v1.x
            self.assertEqual(cfg["cats"], DEFAULTS["cats"])  # di luar batas -> default
            self.assertEqual(cfg["size"], "Medium")
            self.assertFalse(cfg["sound"])
            self.assertTrue(cfg["welcomed"])
            self.assertNotIn("junk", cfg)
            self.assertTrue(cfg.set("cats", 2))
            self.assertFalse(cfg.set("cats", 0))
            self.assertEqual(Config.load(path)["cats"], 2)

    def test_broken_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "config.json"
            path.write_text("{not json")
            self.assertEqual(dict(Config.load(path)), DEFAULTS)


class TextTests(unittest.TestCase):
    def test_languages_have_same_keys(self):
        self.assertEqual(set(STRINGS["en"]), set(STRINGS["id"]))

    def test_format(self):
        self.assertEqual(tr("id", "focus_start", min=25), "Waktunya fokus! 25 menit")
        self.assertEqual(tr("xx", "quit"), "Quit")


class WorldTests(unittest.TestCase):
    def test_floor_support(self):
        w = World(monitors=[MON])
        self.assertEqual(w.support(500, 1040).y, 1040)
        self.assertIsNone(w.support(500, 1100))

    def test_taskbar_left_and_top(self):
        left = World(monitors=[((0, 0, 1920, 1080), (60, 0, 1920, 1080))])
        self.assertEqual((left.floors[0].left, left.floors[0].y), (60, 1080))
        top = World(monitors=[((0, 0, 1920, 1080), (0, 40, 1920, 1080))])
        self.assertEqual(top.floors[0].y, 1080)

    def test_roofs_hidden_parts_and_filters(self):
        wins = [(2, (500, 300, 900, 700)),               # di depan, menutupi sebagian atap jendela 1
                (1, (200, 400, 800, 900)),
                (3, (0, 0, 1920, 1040)),                 # maximize: diabaikan
                (4, (100, 200, 200, 260))]               # terlalu kecil
        w = World(monitors=[MON], windows=wins)
        roofs = {(s.key, s.left, s.right) for s in w.roofs}
        self.assertEqual(roofs, {(2, 500, 900), (1, 200, 500)})
        self.assertEqual(w.support(300, 0).y, 400)
        self.assertEqual(w.support(600, 0).y, 300)
        self.assertEqual(w.support(600, 350).y, 1040)    # di bawah atap: lantai

    def test_fullscreen_cover(self):
        self.assertTrue(covers((-8, -8, 1928, 1088), (0, 0, 1920, 1080)))
        self.assertFalse(covers((0, 0, 1920, 1040), (0, 0, 1920, 1080)))


class ReminderTests(unittest.TestCase):
    def cfg(self, **kw):
        c = dict(DEFAULTS)
        c.update(kw)
        return c

    def test_break_only_counts_active_time(self):
        r, cfg = Reminders(), self.cfg(break_every=1)
        self.assertEqual(r.tick(50, 0, cfg), [])
        self.assertEqual(r.tick(30, 120, cfg), [])        # tidak aktif: tidak dihitung
        self.assertEqual(r.tick(11, 0, cfg), [("break",)])

    def test_break_resets_after_away(self):
        r, cfg = Reminders(), self.cfg(break_every=1)
        r.tick(50, 0, cfg)
        r.tick(1, 400, cfg)                               # ditinggal 6+ menit = sudah istirahat
        self.assertEqual(r.tick(50, 0, cfg), [])

    def test_off_by_default(self):
        r = Reminders()
        self.assertEqual(r.tick(10_000, 0, self.cfg()), [])

    def test_pomodoro_cycle(self):
        r, cfg = Reminders(), self.cfg(pomodoro_focus=25, pomodoro_break=5)
        r.start_pomodoro(cfg)
        self.assertEqual(r.time_left(), "25:00")
        self.assertEqual(r.tick(25 * 60, 0, cfg), [("pomodoro", "break")])
        self.assertEqual(r.tick(5 * 60, 0, cfg), [("pomodoro", "focus")])
        r.stop_pomodoro()
        self.assertEqual(r.tick(10_000, 0, cfg), [])


class SpriteTests(unittest.TestCase):
    def test_ragdoll_has_every_animation(self):
        self.assertEqual(available_skins()[0], "ragdoll")
        frames = load_frames("ragdoll")
        for name, *_ in ANIMS.values():                 # Ragdoll punya semua, tanpa pengganti
            self.assertIn(name, frames, name)
        self.assertEqual(len(frames["held_angry"]), 2 * len(frames["held"]))
        for prop in ("food", "water", "yarn", "box"):
            self.assertIn(PROP_PREFIX + prop, frames)

    def test_sizes(self):
        w1, h1 = cat_box(load_frames("ragdoll", 1.0))
        w2, h2 = cat_box(load_frames("ragdoll", 0.75))
        self.assertLess(abs(w2 - w1 * 0.75), 3)
        self.assertLess(h1, 200)                          # properti tidak ikut menghitung ukuran

    def test_hard_alpha(self):
        img = load_frames("ragdoll", 1.35)["walk"][0]
        hist = img.getchannel("A").histogram()
        self.assertEqual([v for v in range(256) if hist[v] and v not in (0, 255)], [])


class UpdateTests(unittest.TestCase):
    def test_versions(self):
        self.assertEqual(updates.parse_version("v1.10.2"), (1, 10, 2))
        self.assertTrue(updates.is_newer("v2.1.0", "2.0.0"))
        self.assertFalse(updates.is_newer("v2.0.0", "2.0.0"))
        self.assertFalse(updates.is_newer("v1.9", "2.0.0"))

    def test_parse_release_finds_installer(self):
        data = {"tag_name": "v2.2.0", "html_url": "https://example/rel",
                "assets": [{"name": "notes.txt", "browser_download_url": "https://example/n"},
                           {"name": "Deskmate-Setup.exe", "browser_download_url": "https://example/s.exe"}]}
        self.assertEqual(updates.parse_release(data), ("v2.2.0", "https://example/rel", "https://example/s.exe"))
        self.assertIsNone(updates.parse_release({"tag_name": "v2.2.0", "assets": []})[2])

    def test_download_checks_installer(self):
        with tempfile.TemporaryDirectory() as d:
            good = Path(d, "src.exe")
            good.write_bytes(b"MZ" + b"\0" * updates.MIN_SIZE)
            dest = Path(d, "out", "Deskmate-Setup-v9.exe")
            updates.download(good.as_uri(), dest)
            self.assertTrue(dest.exists())
            self.assertFalse(Path(str(dest) + ".part").exists())
            bad = Path(d, "page.html")                             # mis. halaman error, bukan installer
            bad.write_bytes(b"<html>not found</html>")
            with self.assertRaises(ValueError):
                updates.download(bad.as_uri(), Path(d, "bad.exe"))
            self.assertFalse(Path(d, "bad.exe").exists())
            self.assertFalse(Path(d, "bad.exe.part").exists())

    def test_installer_command_waits_then_installs_silently(self):
        cmd = updates.installer_command(r"C:\Users\it's me\Setup.exe", 1234)
        self.assertEqual(cmd[0], "powershell.exe")
        script = cmd[-1]
        self.assertTrue(script.startswith("Wait-Process -Id 1234"))
        self.assertIn("'C:\\Users\\it''s me\\Setup.exe'", script)       # tanda kutip di-escape
        for arg in ("/SILENT", "/SUPPRESSMSGBOXES", "/RELAUNCH=1"):
            self.assertIn(arg, script)


if __name__ == "__main__":
    unittest.main()
