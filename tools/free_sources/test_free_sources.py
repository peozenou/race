"""Tests for the free-source drafts, on SYNTHETIC fixtures only; no network."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import atp_race_saved as race
import balldontlie_rankings as bdl
import make_te_shape
from names import Matcher, tokens

FIX = Path(__file__).parent / "fixtures"
EXPECTED = ["Alpha Player", "Auger Aliassime Felix", "Struff Jan-Lennard", "Etcheverry Tomas Martin", "Absent Somebody"]


class Names(unittest.TestCase):
    def test_slug_and_te_key_share_tokens(self):
        self.assertEqual(tokens("felix-auger-aliassime"), tokens("Auger Aliassime Felix"))
        self.assertEqual(tokens("Félix Auger-Aliassime"), tokens("Auger Aliassime Felix"))

    def test_clashing_expected_names_refused(self):
        with self.assertRaises(ValueError):
            Matcher(["Smith John", "John Smith"])


class AtpRaceSaved(unittest.TestCase):
    def setUp(self):
        self.pages = [FIX / "SYNTHETIC_atp_race_top.html", FIX / "SYNTHETIC_atp_race_next.html"]

    def test_parses_joins_and_reports_missing_not_zero(self):
        out = race.build(self.pages, "2026-12-28", EXPECTED)
        self.assertEqual(out["race"]["Alpha Player"], [1, 9350])
        self.assertEqual(out["race"]["Auger Aliassime Felix"], [2, 7950])
        self.assertEqual(out["race"]["Struff Jan-Lennard"], [3, 6100])  # tie "T3", points via cell class
        self.assertEqual(out["race"]["Etcheverry Tomas Martin"], [101, 410])
        self.assertEqual(out["missing"], ["Absent Somebody"])
        self.assertNotIn("Absent Somebody", out["race"])
        self.assertEqual(out["problems"], [])
        self.assertEqual(len(out["files"][0]["sha256"]), 64)

    def test_duplicate_page_is_a_problem(self):
        out = race.build(self.pages + [self.pages[0]], "2026-12-28", EXPECTED)
        self.assertTrue(any("duplicate" in p for p in out["problems"]))

    def test_missing_top_page_is_a_problem(self):
        out = race.build(self.pages[1:], "2026-12-28", EXPECTED)
        self.assertTrue(any("not 1" in p for p in out["problems"]))

    def test_cli_require_all_fails_on_missing(self):
        with tempfile.TemporaryDirectory() as d:
            exp = Path(d) / "expected.txt"
            exp.write_text("\n".join(EXPECTED))
            code = race.main([*map(str, self.pages), "--publication-date", "2026-12-28",
                              "--expected", str(exp), "--out", str(Path(d) / "r.json"), "--require-all"])
            self.assertEqual(code, 1)


class Balldontlie(unittest.TestCase):
    def test_from_raw(self):
        out = bdl.build([FIX / "SYNTHETIC_balldontlie_p1.json"], "2026-12-28", EXPECTED[:3])
        self.assertEqual(out["atp"]["Auger Aliassime Felix"], [2, 8000])
        self.assertEqual(out["ranking_date"], "2026-12-28")
        self.assertEqual(out["problems"], [])

    def test_wrong_date_is_a_problem(self):
        out = bdl.build([FIX / "SYNTHETIC_balldontlie_p1.json"], "2026-12-21")
        self.assertTrue(any("asked for" in p for p in out["problems"]))

    def test_fetch_pages_with_cursor_and_throttle(self):
        bodies = [json.dumps({"data": [], "meta": {"next_cursor": 7}}).encode(),
                  json.dumps({"data": [], "meta": {"next_cursor": None}}).encode()]
        calls, sleeps = [], []

        class Resp:
            def __init__(self, b): self.b = b
            def read(self): return self.b
            def __enter__(self): return self
            def __exit__(self, *a): return False

        def fake_open(req, timeout):
            calls.append((req.full_url, req.get_header("Authorization")))
            return Resp(bodies[len(calls) - 1])

        with tempfile.TemporaryDirectory() as d, patch.object(bdl.urllib.request, "urlopen", fake_open):
            saved = bdl.fetch("2026-12-28", 5, Path(d), "test-key", sleep=sleeps.append)
            self.assertEqual(len(saved), 2)
        self.assertIn("cursor=7", calls[1][0])
        self.assertEqual(calls[0][1], "test-key")
        self.assertEqual(sleeps, [bdl.FREE_TIER_GAP_SECONDS])


class Combine(unittest.TestCase):
    def test_combines_into_te_shape(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            r = race.build([FIX / "SYNTHETIC_atp_race_top.html"], "2026-12-28", EXPECTED[:3])
            a = bdl.build([FIX / "SYNTHETIC_balldontlie_p1.json"], "2026-12-28", EXPECTED[:3])
            (d / "r.json").write_text(json.dumps(r)); (d / "a.json").write_text(json.dumps(a))
            self.assertEqual(make_te_shape.main(["--race", str(d / "r.json"), "--atp", str(d / "a.json"),
                                                 "--out", str(d / "rankings.json")]), 0)
            te = json.loads((d / "rankings.json").read_text())
            self.assertEqual(te["race"]["Struff Jan-Lennard"][1], 6100)
            self.assertEqual(te["atp"]["Struff Jan-Lennard"][1], 6000)

    def test_refuses_when_a_source_has_problems(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            r = race.build([FIX / "SYNTHETIC_atp_race_next.html"], "2026-12-28")  # no rank 1
            a = bdl.build([FIX / "SYNTHETIC_balldontlie_p1.json"], "2026-12-28")
            (d / "r.json").write_text(json.dumps(r)); (d / "a.json").write_text(json.dumps(a))
            self.assertEqual(make_te_shape.main(["--race", str(d / "r.json"), "--atp", str(d / "a.json"),
                                                 "--out", str(d / "x.json")]), 1)


if __name__ == "__main__":
    unittest.main()
