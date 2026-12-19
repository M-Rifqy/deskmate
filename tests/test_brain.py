"""Tes tingkah laku kucing (tanpa jendela). Jalankan: python -m unittest -v"""
import random
import unittest

from deskmate.brain import (ANIMS, AFK_SECONDS, FPS, SLEEPY, Cat, Opts, resolve)
from deskmate.world import World

W, H = 137, 126
MON = ((0, 0, 1920, 1080), (0, 0, 1920, 1040))           # taskbar 40 px di bawah
FLOOR = 1040
COUNTS = {name: 3 for name, *_ in ANIMS.values()}
COUNTS.update({n: 1 for n in ("happy", "scratch", "confused", "surprised", "angry")})
for missing in ("wave_hello", "wave_bye", "hang", "laptop_focus", "pillow_sleep"):
    COUNTS.pop(missing, None)


class FixedRng(random.Random):
    """random() selalu mengembalikan nilai tetap (choices/randint tetap acak tapi ber-seed)."""

    def __init__(self, value, seed=1):
        super().__init__(seed)
        self.value = value

    def random(self):
        return self.value


def make_cat(world, cx=600, rng=None, opts=None):
    cat = Cat(COUNTS, W, H, cx - W / 2, 0, rng=rng or random.Random(3), opts=opts or Opts(chase=False))
    cat.set_feet(world.nearest_floor(cx).y)
    cat.update(world)
    return cat


def run(cat, world, ticks, until=None):
    for _ in range(ticks):
        cat.update(world)
        if until and until(cat):
            return True
    return False


class BrainTests(unittest.TestCase):
    def setUp(self):
        self.world = World(monitors=[MON])

    def test_fallback_sprites(self):
        self.assertEqual(resolve("wave_hello", COUNTS), "meow")
        self.assertEqual(resolve("laptop_focus", COUNTS), "sleep")
        self.assertEqual(resolve("nope", COUNTS), "idle")
        self.assertEqual(resolve("walk", COUNTS), "walk")

    def test_edge_turns_around(self):
        cat = make_cat(self.world, cx=1800)
        cat.dir = 1
        cat.start("walk")
        self.assertTrue(run(cat, self.world, 300, lambda c: c.state == "turn"))
        self.assertTrue(run(cat, self.world, 100, lambda c: c.state != "turn"))
        self.assertEqual(cat.dir, -1)
        self.assertLessEqual(cat.center, 1920)

    def test_nap_chain(self):
        cat = make_cat(self.world)
        cat.start("nap")
        seen = []
        for _ in range(3000):
            cat.update(self.world)
            if not seen or seen[-1] != cat.state:
                seen.append(cat.state)
            if cat.state == "stretch":
                break
        self.assertEqual(seen[:5], ["yawn", "lie", "sleep", "wake", "stretch"])

    def test_three_clicks_belly_then_knead(self):
        cat = make_cat(self.world)
        for _ in range(3):
            cat.click()
            cat.update(self.world)
        self.assertEqual(cat.state, "belly")
        self.assertTrue(run(cat, self.world, 300, lambda c: c.state == "knead"))

    def test_drag_angry_and_fall(self):
        cat = make_cat(self.world)
        self.world.now = 100.0
        cat.begin_drag(100.0)
        cat.drag_to(500, 300)
        self.world.now = 101.0
        cat.update(self.world)
        self.assertEqual(cat.state, "held")
        self.world.now = 103.5
        cat.update(self.world)
        self.assertEqual(cat.state, "angry")
        self.assertEqual(cat.frame()[0], "held")                  # tanpa held_angry: tetap pose diangkat
        cat.counts = dict(COUNTS, held_angry=6)
        seen = set()
        for _ in range(30):
            cat.update(self.world)
            seen.add(cat.frame())
        self.assertEqual({name for name, i in seen}, {"held_angry"})
        self.assertGreater(len(seen), 3)                           # meronta, bukan gambar diam
        cat.end_drag()
        self.assertEqual(cat.state, "air")
        self.assertTrue(run(cat, self.world, 200, lambda c: c.state == "land"))
        self.assertEqual(cat.feet, FLOOR)

    def test_drop_onto_window_roof(self):
        self.world.update(windows=[(1, (300, 500, 1100, 900))])
        cat = make_cat(self.world)
        cat.begin_drag(0)
        cat.drag_to(600 - W / 2, 300)                     # di atas jendela
        cat.end_drag()
        run(cat, self.world, 100, lambda c: c.state == "land")
        self.assertEqual(cat.feet, 500)
        self.assertTrue(cat.on_roof)

    def put_on_roof(self, rect, cx):
        self.world.update(windows=[(7, rect)])
        cat = make_cat(self.world, cx=cx)
        cat.begin_drag(0)
        cat.drag_to(cx - W / 2, rect[1] - H - 20)
        cat.end_drag()
        run(cat, self.world, 100, lambda c: c.on_roof and c.state != "air")
        cat.set_state("sit", 10_000)
        return cat

    def test_rides_moving_window(self):
        cat = self.put_on_roof((300, 500, 1100, 900), 700)
        x0 = cat.x
        self.world.update(windows=[(7, (350, 480, 1150, 880))])
        cat.update(self.world)
        self.assertAlmostEqual(cat.x, x0 + 50)
        self.assertEqual(cat.feet, 480)

    def test_falls_when_window_closes(self):
        cat = self.put_on_roof((300, 500, 1100, 900), 700)
        self.world.update(windows=[])
        cat.update(self.world)
        self.assertEqual(cat.state, "air")
        run(cat, self.world, 200, lambda c: c.state == "land")
        self.assertEqual(cat.feet, FLOOR)

    def test_hop_down_from_roof(self):
        cat = self.put_on_roof((300, 500, 1100, 900), 1000)
        cat.edge_plan = "hop"
        cat.dir = 1
        cat.start("walk")
        self.assertTrue(run(cat, self.world, 400, lambda c: c.state == "land" and c.feet == FLOOR))

    def test_hangs_from_roof_edge(self):
        cat = self.put_on_roof((300, 500, 1100, 900), 1000)
        cat.edge_plan = "hang"
        cat.dir = 1
        cat.start("walk")
        self.assertTrue(run(cat, self.world, 400, lambda c: c.state == "hang"))
        self.assertGreater(cat.center, 1100)                       # di luar sisi kanan jendela
        self.assertLess(cat.y, 500)                                # kepala di atas tepi atap
        self.assertGreater(cat.feet, 500)                          # badan menjuntai ke bawah
        x0 = cat.x                                                 # jendela digeser: ikut terbawa
        self.world.update(windows=[(7, (340, 450, 1140, 850))])
        cat.update(self.world)
        self.assertAlmostEqual(cat.x, x0 + 40)
        self.assertTrue(run(cat, self.world, 600, lambda c: c.state == "land" and c.feet == FLOOR))

    def test_follows_cursor_and_waits(self):
        cat = make_cat(self.world, cx=600, opts=Opts(chase=False, follow=True))
        cat.set_state("sit", 10_000)
        self.world.cursor = (1500, 300)                            # jauh: lari ke sana
        cat.update(self.world)
        self.assertTrue(cat.following)
        self.assertEqual((cat.state, cat.dir), ("run", 1))
        self.assertTrue(run(cat, self.world, 600, lambda c: not c.following))
        self.assertEqual(cat.state, "sit")
        self.assertLess(abs(cat.center - 1500), 30)
        x = cat.center                                             # dekat: tidak jalan-jalan sendiri
        run(cat, self.world, 900)
        self.assertLess(abs(cat.center - x), 1)
        cat.set_state("sit", 10_000)                               # sedang santai (bukan stretch / tidur)
        self.world.cursor = (1350, 900)                            # sedikit ke kiri: jalan pelan
        cat.update(self.world)
        self.assertEqual((cat.state, cat.dir), ("walk", -1))

    def test_follow_stops_at_screen_edge(self):
        cat = make_cat(self.world, cx=600, opts=Opts(chase=False, follow=True))
        self.world.cursor = (5000, 300)                            # di luar layar
        self.assertTrue(run(cat, self.world, 900, lambda c: c.following))
        self.assertTrue(run(cat, self.world, 900, lambda c: not c.following))
        self.assertEqual(cat.state, "sit")
        self.assertLess(cat.center, 1920)

    def test_follow_off_ignores_cursor(self):
        cat = make_cat(self.world, cx=600, opts=Opts(chase=False, follow=False))
        self.world.cursor = (1500, 300)
        run(cat, self.world, 300)
        self.assertFalse(cat.following)

    def test_crosses_to_second_monitor(self):
        mon2 = ((1920, 0, 3840, 1200), (1920, 0, 3840, 1160))        # lantai monitor kanan lebih rendah
        world = World(monitors=[MON, mon2])
        cat = make_cat(world, cx=1700)
        cat.dir = 1
        cat.start("walk")
        cat.duration = -1
        self.assertTrue(run(cat, world, 600, lambda c: c.state == "land"))
        self.assertGreater(cat.center, 1920)
        self.assertEqual(cat.feet, 1160)

    def test_turns_at_much_higher_monitor(self):
        mon2 = ((1920, 0, 3840, 900), (1920, 0, 3840, 860))          # lantai kanan 180 px lebih tinggi
        world = World(monitors=[MON, mon2])
        cat = make_cat(world, cx=1700)
        cat.dir = 1
        cat.start("walk")
        self.assertTrue(run(cat, world, 300, lambda c: c.state == "turn"))
        self.assertLess(cat.center, 1920)

    def test_climbs_window(self):
        self.world.update(windows=[(9, (900, 600, 1500, 1000))])
        cat = make_cat(self.world, cx=700, rng=FixedRng(0.0), opts=Opts(chase=False, climb=True))
        cat.dir = 1
        cat.start("walk")
        cat.duration = 10_000
        self.assertTrue(run(cat, self.world, 300, lambda c: c.state == "climb"))
        self.assertTrue(run(cat, self.world, 400, lambda c: c.on_roof))
        self.assertEqual(cat.feet, 600)

    def test_visits_window_on_purpose(self):
        self.world.update(windows=[(9, (300, 600, 800, 1000))])   # jendela di kiri, kucing menghadap kanan
        cat = make_cat(self.world, cx=1400, rng=FixedRng(0.99), opts=Opts(chase=False, climb=True))
        cat.dir = 1
        cat.rng.choices = lambda pop, weights=None, k=1: ["visit"]
        cat.pick_next()
        self.assertEqual(cat.climb_goal, 9)
        self.assertEqual(cat.state, "turn")                       # balik badan, lalu jalan ke sana
        self.assertTrue(run(cat, self.world, 900, lambda c: c.state == "climb"))
        self.assertTrue(run(cat, self.world, 600, lambda c: c.on_roof))
        self.assertEqual(cat.feet, 600)                            # random() 0.99: tetap naik karena disengaja

    def test_visit_without_window_just_walks(self):
        cat = make_cat(self.world, cx=1000, opts=Opts(chase=False, climb=True))
        cat.rng.choices = lambda pop, weights=None, k=1: ["visit"]
        cat.pick_next()
        self.assertIsNone(cat.climb_goal)
        self.assertIn(cat.state, ("walk", "turn"))

    def test_jumps_up_to_higher_window(self):
        self.world.update(windows=[(9, (900, 300, 1500, 700))])   # bawah jendela 340 px di atas lantai
        cat = make_cat(self.world, cx=700, rng=FixedRng(0.0), opts=Opts(chase=False, climb=True))
        cat.dir = 1
        cat.start("walk")
        cat.duration = 10_000
        self.assertTrue(run(cat, self.world, 300, lambda c: c.state == "air"))
        self.assertTrue(run(cat, self.world, 300, lambda c: c.state == "climb"))
        self.assertTrue(run(cat, self.world, 600, lambda c: c.on_roof))
        self.assertEqual(cat.feet, 300)

    def test_no_climb_when_disabled(self):
        self.world.update(windows=[(9, (900, 600, 1500, 1000))])
        cat = make_cat(self.world, cx=700, rng=FixedRng(0.0), opts=Opts(chase=False, climb=False))
        cat.dir = 1
        cat.start("walk")
        cat.duration = 10_000
        self.assertFalse(run(cat, self.world, 200, lambda c: c.state == "climb"))

    def test_afk_sleep_and_wake(self):
        cat = make_cat(self.world)
        self.world.idle = AFK_SECONDS + 1
        self.assertTrue(run(cat, self.world, 500, lambda c: c.state in ("sleep", "pillow")))
        run(cat, self.world, 2000)
        self.assertIn(cat.state, ("sleep", "pillow"))      # tetap tidur selama ditinggal
        self.world.idle = 0
        cat.update(self.world)
        self.assertEqual(cat.state, "wake")
        self.assertTrue(run(cat, self.world, 300, lambda c: c.state == "stretch"))

    def test_swats_cursor_above_head(self):
        cat = make_cat(self.world, opts=Opts(chase=True))
        cat.set_state("idle", 1000)
        self.world.cursor = (cat.center + 5, FLOOR - 80)
        cat.update(self.world)
        self.assertEqual(cat.state, "swat")

    def test_pounces_at_moving_cursor(self):
        cat = make_cat(self.world, rng=FixedRng(0.0), opts=Opts(chase=True))
        cat.set_state("idle", 1000)
        self.world.cursor = (cat.center + 180, FLOOR - 10)
        self.world.cursor_moving = True
        cat.update(self.world)
        self.assertEqual(cat.state, "pounce_ready")
        self.assertEqual(cat.dir, 1)
        self.world.cursor = None
        self.assertTrue(run(cat, self.world, 200, lambda c: c.state == "pounce"))
        self.assertTrue(run(cat, self.world, 100, lambda c: c.state != "pounce"))
        self.assertLessEqual(abs(cat.center - (cat.pounce_to or cat.center)), 20)

    def test_goto_then_eat(self):
        cat = make_cat(self.world, cx=500)
        cat.command("goto", target=900, then="eat", face=1)
        self.assertTrue(run(cat, self.world, 800, lambda c: c.state == "eat"))
        self.assertAlmostEqual(cat.center, 900)
        self.assertEqual(cat.dir, 1)
        cat.events.clear()
        self.assertTrue(run(cat, self.world, 400, lambda c: c.state != "eat"))
        self.assertIn(("done", "eat"), cat.events)

    def test_goto_from_roof_jumps_down(self):
        cat = self.put_on_roof((300, 500, 1100, 900), 700)
        cat.command("goto", target=1500, then="yarn", face=1)
        self.assertTrue(run(cat, self.world, 1500, lambda c: c.state == "yarn"))
        self.assertEqual(cat.feet, FLOOR)

    def test_sign_dismissed_by_click(self):
        cat = make_cat(self.world)
        cat.command("do", state="sign", duration=20 * FPS)
        cat.update(self.world)
        cat.click()
        self.assertIn(("dismissed", None), cat.events)
        self.assertEqual(cat.state, "happy")

    def test_drag_cancels_task(self):
        cat = make_cat(self.world)
        cat.command("goto", target=1500, then="eat", face=1)
        cat.begin_drag(0)
        self.assertIn(("cancel", None), cat.events)
        self.assertIsNone(cat.target)

    def test_click_wakes_sleeping_cat_confused(self):
        cat = make_cat(self.world)
        cat.start("sleep")
        cat.click()
        self.assertEqual(cat.state, "confused")

    def test_fuzz_stays_on_screen(self):
        """Simulasi panjang dengan klik, drag, dan jendela berubah: tidak error & tetap di layar."""
        rng = random.Random(42)
        mon2 = ((1920, 0, 3200, 1024), (1920, 0, 3200, 984))
        world = World(monitors=[MON, mon2])
        cats = [make_cat(world, cx=c, rng=random.Random(i), opts=Opts(chase=True, climb=True))
                for i, c in enumerate((400, 1500, 2500))]
        for tick in range(30_000):
            world.now = tick / FPS
            if tick % 300 == 0:
                wins = []
                for h in range(rng.randint(0, 4)):
                    l, t = rng.randint(0, 2800), rng.randint(100, 800)
                    wins.append((h, (l, t, l + rng.randint(200, 900), t + rng.randint(150, 600))))
                world.update(windows=wins)
            world.cursor = (rng.randint(0, 3200), rng.randint(0, 1080))
            world.cursor_moving = rng.random() < 0.5
            world.idle = 0 if tick % 9000 < 7000 else AFK_SECONDS + 10
            for cat in cats:
                r = rng.random()
                if r < 0.002:
                    cat.click()
                elif r < 0.003 and not cat.dragging:
                    cat.begin_drag(world.now)
                    cat.drag_to(rng.randint(0, 3000), rng.randint(0, 900))
                elif cat.dragging and r < 0.05:
                    cat.end_drag()
                elif r < 0.004:
                    cat.command("goto", target=rng.randint(0, 3000), then="eat", face=1)
                cat.update(world)
                name, i = cat.frame()
                self.assertLess(i, COUNTS[resolve(name, COUNTS)], (cat.state, name))
                self.assertGreaterEqual(i, 0)
                lo, hi = world.bounds()
                self.assertTrue(lo - W <= cat.x <= hi, (tick, cat.state, cat.x))
                if not cat.dragging:
                    self.assertLessEqual(cat.feet, world.nearest_floor(cat.center).y + 300 + 40,
                                         (tick, cat.state))
                cat.events.clear()
        for cat in cats:
            run(cat, world, 400, lambda c: c.state not in ("air", "climb"))
            self.assertIsNotNone(cat.support)


if __name__ == "__main__":
    unittest.main()
