"""Run with: python -m unittest discover -s tests"""
import io
import sys
import tempfile
import unittest
import zipfile
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import fetch_github  # noqa: E402
import generate_activity  # noqa: E402
import generate_city  # noqa: E402
import generate_readme  # noqa: E402
import linkedin_snippet  # noqa: E402
import projects_model  # noqa: E402
import stats  # noqa: E402
from pixelkit import load  # noqa: E402

TODAY = date(2026, 12, 4)


def days(counts):
    """counts[-1] is today."""
    return [[(TODAY - timedelta(days=len(counts) - 1 - i)).isoformat(), n] for i, n in enumerate(counts)]


class Statistics(unittest.TestCase):
    def test_all_zero_year(self):
        s = stats.summary({"days": days([0] * 365)}, TODAY)
        self.assertEqual((s["year"], s["current_streak"], s["longest_streak"]), (0, 0, 0))
        self.assertIsNone(s["change"])

    def test_missing_data(self):
        self.assertIsNone(stats.summary(None, TODAY))
        values = [v for _, v, _, _ in generate_activity.stat_items(None, None, {})]
        self.assertEqual(set(values), {"n/a"})

    def test_quiet_today_keeps_streak(self):
        s = stats.summary({"days": days([1, 1, 1, 0])}, TODAY)
        self.assertEqual((s["current_streak"], s["longest_streak"]), (3, 3))

    def test_broken_streak(self):
        s = stats.summary({"days": days([1, 1, 1, 1, 0, 2, 0, 0])}, TODAY)
        self.assertEqual((s["current_streak"], s["longest_streak"]), (0, 4))

    def test_windows_and_change(self):
        s = stats.summary({"days": days([2] * 30 + [3] * 30)}, TODAY)
        self.assertEqual((s["previous30"], s["last30"], s["change"]), (60, 90, 50.0))

    def test_weeks_preserve_the_total(self):
        counts = [(i * 7) % 5 for i in range(371)]
        s = stats.summary({"days": days(counts)}, TODAY)
        self.assertEqual(sum(w["count"] for w in s["weeks"]), sum(counts))
        self.assertTrue(all(w["start"].weekday() == 6 for w in s["weeks"]))


class City(unittest.TestCase):
    def test_height_scale(self):
        self.assertEqual(generate_city.building_height(0, 10, 70), 0)
        self.assertEqual(generate_city.building_height(0, 0, 70), 0)
        self.assertEqual(generate_city.building_height(10, 10, 70), 70)
        self.assertEqual(generate_city.building_height(5, 10, 70), 35)

    def test_weather_is_never_invented(self):
        now = "2026-12-04T15:00:00+05:30"
        self.assertEqual(generate_city.environment(None, now)["text"], "weather unavailable")
        stale = {"fetched_at": "2026-12-01T15:00:00+05:30", "temperature_c": 30, "code": 0}
        self.assertEqual(generate_city.environment(stale, now)["kind"], "neutral")
        recent = {"fetched_at": "2026-12-04T09:00:00+05:30", "temperature_c": 30, "code": 0}
        self.assertIn("read 04 Dec 09:00", generate_city.environment(recent, now)["text"])


class Languages(unittest.TestCase):
    def test_exclusions_and_shares(self):
        repos = {
            "A/A": {"languages": {"HTML": 999}},
            "A/one": {"languages": {"Python": 300, "ASP.NET": 500}},
            "A/two": {"languages": {"Java": 100}},
            "A/fork": {"languages": {"Go": 100}, "fork": True},
            "A/old": {"languages": {"Go": 100}, "archived": True},
            "A/empty": {"languages": {}},
        }
        shares = stats.language_shares(repos, [], {"one": ["ASP.NET"]})
        self.assertEqual([(r["name"], r["percent"]) for r in shares["rows"]], [("Python", 75.0), ("Java", 25.0)])
        self.assertEqual(shares["unavailable"], ["empty"])
        self.assertEqual(stats.language_shares({}, [], {})["rows"], [])

    def test_archive_counting_skips_vendor_and_data(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as z:
            z.writestr("app/main.py", "x" * 10)
            z.writestr("app/node_modules/dep/index.js", "x" * 99)
            z.writestr("app/data.csv", "x" * 99)
            z.writestr("app/sketch.ino", "x" * 4)
        self.assertEqual(fetch_github.count_archive(buffer.getvalue()), {"Python": 10, "C++": 4})


class Projects(unittest.TestCase):
    config = {"settings": {"auto_include_new": True, "exclude": ["A/A"]}, "projects": [
        {"repository": "A/curated", "title": "Curated", "description": "My own words."},
        {"repository": "A/hidden", "visible": False},
        {"repository": "A/gone"},
    ]}
    repos = {
        "A/A": {"name": "A", "pushed_at": "2026-12-09T00:00:00Z"},
        "A/curated": {"name": "curated", "pushed_at": "2026-01-01T00:00:00Z", "description": "From GitHub"},
        "A/hidden": {"name": "hidden", "pushed_at": "2026-12-01T00:00:00Z"},
        "A/brand-new": {"name": "brand-new", "pushed_at": "2026-06-01T00:00:00Z",
                        "description": "Rocket \U0001F680 tool — fast"},
        "A/forked": {"name": "forked", "pushed_at": "2026-07-01T00:00:00Z", "fork": True},
    }

    def test_resolution(self):
        result = projects_model.resolve(self.config, self.repos)
        self.assertEqual([p["name"] for p in result], ["brand-new", "curated"])
        new, curated = result
        self.assertEqual(curated["description"], "My own words.")
        self.assertEqual(new["illustration"], "blueprint")
        self.assertEqual(new["description"], "Rocket tool , fast".replace(" ,", ","))


class Readme(unittest.TestCase):
    def test_manual_text_survives(self):
        document = "my intro\n<!-- PD:about:start -->\nold\n<!-- PD:about:end -->\nmy footer\n"
        out = generate_readme.fill(document, {"about": "new"})
        self.assertEqual(out, "my intro\n<!-- PD:about:start -->\nnew\n<!-- PD:about:end -->\nmy footer\n")
        self.assertEqual(generate_readme.fill(out, {"about": "new"}), out)

    def test_testing_section_stays_hidden(self):
        self.assertEqual(generate_readme.testing(load("testing")), "")
        self.assertEqual(generate_readme.testing({"enabled": True, "items": []}), "")
        self.assertEqual(generate_readme.testing({"enabled": False, "items": [{"title": "a", "url": "b"}]}), "")
        self.assertIn("[a](b)", generate_readme.testing({"enabled": True, "items": [{"title": "a", "url": "b"}]}))

    def test_linkedin_addresses(self):
        self.assertTrue(linkedin_snippet.valid_post("https://www.linkedin.com/posts/abc"))
        for bad in (None, "", "http://linkedin.com/x", "https://linkedin.com.evil.test/x"):
            self.assertFalse(linkedin_snippet.valid_post(bad))


if __name__ == "__main__":
    unittest.main()
