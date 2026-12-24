"""Data checks that run in GitHub Actions. Plain Python 3, no packages: python -m unittest discover tests"""
import csv, json, os, re, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rows(*p):
    with open(os.path.join(ROOT, *p), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


class Green(unittest.TestCase):
    def setUp(self):
        self.g = rows("data", "green_by_year.csv")

    def test_years(self):
        ys = [int(r["year"]) for r in self.g]
        self.assertEqual(ys, sorted(ys))
        self.assertEqual(ys[0], 1984)
        self.assertNotIn(1985, ys)  # no clear scene that year
        self.assertEqual(set(range(1984, ys[-1] + 1)) - set(ys), {1985})

    def test_parts_add_up(self):
        for r in self.g:
            self.assertAlmostEqual(float(r["green_in_city_km2"]) + float(r["green_outside_city_km2"]),
                                   float(r["green_km2"]), delta=0.05, msg=r["year"])

    def test_plausible(self):
        for r in self.g:
            v = float(r["green_km2"])
            self.assertGreater(v, 5); self.assertLess(v, 600)
            self.assertLess(float(r["green_share_of_land_pct"]), 20)
            self.assertGreater(float(r["land_km2"]), 3500); self.assertLess(float(r["land_km2"]), 4200)
            self.assertGreaterEqual(int(r["dates"]), 3)

    def test_grid_matches_totals(self):
        grid = rows("data", "grid", "green_ha_by_year.csv")
        for r in self.g:
            tot = sum(float(c[r["year"]]) for c in grid) / 100
            self.assertAlmostEqual(tot, float(r["green_km2"]), delta=0.5, msg=r["year"])

    def test_threshold_monotone(self):
        for r in rows("data", "threshold_sensitivity.csv"):
            v = [float(r[k]) for k in r if k.startswith("ndvi_gt_")]
            self.assertEqual(v, sorted(v, reverse=True), r["year"])


class Headline(unittest.TestCase):
    """The figures quoted in the texts are rounded once, from the yearly table, not from an already rounded mean."""

    def mean(self, column, first, last, table="green_by_year.csv"):
        v = [float(r[column]) for r in rows("data", table) if first <= int(r["year"]) <= last]
        self.assertEqual(len(v), last - first + 1)
        return "%.0f" % (sum(v) / len(v))

    def test_three_year_means_in_the_texts(self):
        old, new = self.mean("green_km2", 1987, 1989), self.mean("green_km2", 2021, 2023)
        strict = self.mean("ndvi_gt_0.30_km2", 2021, 2023, "threshold_sensitivity.csv")  # quoted beside it in the README
        card = os.path.join(".github", "editions", "dubai-from-space", "card.md")
        for name in ("README.md", "llms.txt", "FACTS.md", card):
            with open(os.path.join(ROOT, name), encoding="utf-8") as f:
                text = re.sub(r"\s+", " ", f.read())
            quoted = set(re.findall(r"(\d+) km² (?:a year )?(?:in |\()2021[–-]23", text))
            self.assertIn(new, quoted, name)
            self.assertLessEqual(quoted, {new, strict}, name)
            self.assertIn("%s km²" % old, text, name)

    def test_city_and_outside_in_the_readme(self):
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
            text = re.sub(r"\s+", " ", f.read())
        for column in ("green_in_city_km2", "green_outside_city_km2"):
            self.assertIn("from %s km² to %s km²" % (self.mean(column, 1987, 1989), self.mean(column, 2021, 2023)), text)


class Built(unittest.TestCase):
    def test_epochs_and_kinds(self):
        b = rows("data", "built_by_epoch.csv")
        self.assertEqual([int(r["epoch"]) for r in b], list(range(1975, 2031, 5)))
        kinds = {int(r["epoch"]): r["kind"] for r in b}
        self.assertEqual({e for e, k in kinds.items() if k == "observed"}, {1975, 1990, 2000})
        self.assertEqual({e for e, k in kinds.items() if k == "projected"}, {2025, 2030})
        v = [float(r["built_km2"]) for r in b]
        self.assertEqual(v, sorted(v))

    def test_grid_matches_totals(self):
        grid = rows("data", "grid", "built_ha_by_epoch.csv")
        for r in rows("data", "built_by_epoch.csv"):
            tot = sum(float(c[r["epoch"]]) for c in grid) / 100
            self.assertAlmostEqual(tot, float(r["built_km2"]), delta=0.5, msg=r["epoch"])


class Grid(unittest.TestCase):
    def test_cells(self):
        cells = rows("data", "grid", "cells.csv")
        ids = [c["cell"] for c in cells]
        self.assertEqual(len(ids), len(set(ids)))
        for c in cells:
            self.assertRegex(c["cell"], r"^E\d{3}N\d{4}$")
            self.assertTrue(54.7 < float(c["lon"]) < 55.9 and 24.5 < float(c["lat"]) < 25.5)
            self.assertTrue(0 < float(c["region_ha"]) <= 104.05)  # 33 or 34 pixels of 30 m a side
        for name in ("green_ha_by_year.csv", "built_ha_by_epoch.csv"):
            self.assertEqual([r["cell"] for r in rows("data", "grid", name)], ids)


class Scenes(unittest.TestCase):
    def test_scene_ids(self):
        s = rows("scenes.csv")
        g = {r["year"]: int(r["dates"]) for r in rows("data", "green_by_year.csv")}
        for r in s:
            self.assertRegex(r["scene_id"], r"^L[CET]0[4-9]_L2SP_16004[23]_\d{8}_02_T[12]$")
            self.assertEqual(r["scene_id"][17:21], r["year"])
            if int(r["year"]) >= 2013:
                self.assertIn(r["platform"], ("landsat-8", "landsat-9"))
        for y, n in g.items():
            self.assertEqual(len({r["date"] for r in s if r["year"] == y}), n, y)


class Files(unittest.TestCase):
    def test_no_big_files(self):
        for d, _, fs in os.walk(ROOT):
            if "/.git" in d:
                continue
            for f in fs:
                self.assertLess(os.path.getsize(os.path.join(d, f)), 12_000_000, f)

    def test_citation_and_zenodo(self):
        z = json.load(open(os.path.join(ROOT, ".zenodo.json")))
        self.assertEqual(z["creators"][0]["name"], "Taza")
        self.assertIn("Taza", open(os.path.join(ROOT, "CITATION.cff"), encoding="utf-8").read())


if __name__ == "__main__":
    unittest.main()
