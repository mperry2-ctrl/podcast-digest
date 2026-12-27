"""Quick checks that need no internet, no Whisper and no Claude. Run: python -m unittest discover tests"""
import json
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock
from zoneinfo import ZoneInfo

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import common
import digest
import feeds
import jobs
import run
import send_email
import transcribe

LINES = ["Welcome to the show.", "This show is brought to you by Acme Socks.", "Nvidia had a great year.",
         "I would buy Nvidia for next year.", "Kodak fell again.", "Goodbye everyone."]
ADS = {"sections": [{"kind": "paid_ad", "advertiser": "Acme Socks", "first_line": 1, "last_line": 1,
                     "confidence": "high", "evidence": "brought to you by"}]}
SUMMARY = {"gist": "Nvidia still a favourite", "bullets": [{"lead": "Nvidia", "text": "Hosts would buy.", "lines": [3]}]}


def mention(company, ticker, line, **more):
    return {"company": company, "heard_as": company, "ticker": ticker, "listing": "us_listed", "role": "discussed",
            "horizon": "", "call": "none", "tone": "bad", "stance": "neutral", "reason": "It was <discussed>",
            "quote": LINES[line], "quote_line": line, "disclosure": False, "note": "", **more}


STOCKS = {"mentions": [mention("Nvidia", "NVDA", 3, call="buy", role="pick"), mention("Kodak", "WRONG", 4)]}


class Pipeline(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data = Path(folder.name)
        for module in (common, digest, jobs, run):
            patch = mock.patch.object(module, "DATA", self.data)
            patch.start()
            self.addCleanup(patch.stop)
        common.write("transcripts", "x-1", {"duration": 60, "segments": [
            {"id": i, "start": i * 10.0, "end": i * 10.0 + 9, "text": t} for i, t in enumerate(LINES)]})

    def answer(self, kind, value):
        path = self.data / "answers" / f"x-1.{kind}.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(value if isinstance(value, str) else json.dumps(value))
        return jobs.advance("x-1")

    def test_full_run(self):
        todo, _ = jobs.advance("x-1")
        self.assertEqual([Path(t["input"]).name for t in todo], ["x-1.ads.txt"])
        todo, _ = self.answer("ads", ADS)
        self.assertEqual(len(todo), 2)
        self.assertNotIn("Acme", Path(todo[0]["input"]).read_text() + Path(todo[1]["input"]).read_text())
        self.answer("summaries", SUMMARY)
        todo, _ = self.answer("stocks", STOCKS)
        self.assertEqual(Path(todo[0]["input"]).name, "x-1.matches.txt")
        self.assertIn("KODK", Path(todo[0]["input"]).read_text())
        self.assertEqual(self.answer("matches", {"matches": [{"id": 1, "ticker": "KODK"}]}), ([], None))
        text = digest.build({"x-1": {"show": "Show", "color": "#000", "published": "2026-12-18T10:00:00+00:00"}})
        self.assertIn("BUY Nvidia NVDA", text)
        self.assertIn("Kodak KODK", text)
        self.assertIn("&lt;discussed&gt;", (self.data / "digest.html").read_text())

    def test_unlisted_ticker_is_dropped(self):
        self.answer("ads", ADS)
        self.answer("summaries", SUMMARY)
        self.answer("stocks", STOCKS)
        self.answer("matches", {"matches": [{"id": 1, "ticker": ""}]})
        self.assertEqual([m["ticker"] for m in jobs.final_mentions("x-1")], ["NVDA", ""])

    def test_bad_answers_are_rejected_then_the_episode_fails(self):
        jobs.advance("x-1")
        todo, error = self.answer("ads", "not json")
        self.assertIn("fix_from_last_try", todo[0])
        overlap = {"sections": ADS["sections"] * 2}
        self.assertIsNone(self.answer("ads", overlap)[1])
        self.assertIn("ads", self.answer("ads", {"sections": [{"kind": "other"}]})[1])

    def test_bullet_may_not_cite_an_ad(self):
        self.answer("ads", ADS)
        bad = {**SUMMARY, "bullets": [{"lead": "a", "text": "b", "lines": [1]}]}
        todo, _ = self.answer("summaries", bad)
        self.assertTrue(any("not in the input" in t.get("fix_from_last_try", "") for t in todo))

    def test_match_must_be_one_of_the_choices(self):
        self.answer("ads", ADS)
        self.answer("stocks", STOCKS)
        todo, _ = self.answer("matches", {"matches": [{"id": 1, "ticker": "TSLA"}]})
        self.assertTrue(any("not one of the choices" in t.get("fix_from_last_try", "") for t in todo))


class Settings(unittest.TestCase):
    def test_config_is_usable(self):
        ZoneInfo(common.CONFIG["timezone"])
        self.assertIn(common.CONFIG["run_hour"], range(24))
        self.assertIn(common.CONFIG["email"]["method"], ("none", "resend", "gmail"))
        self.assertEqual(common.CONFIG["email"]["to"], "", "keep the address out of this file: use DIGEST_TO")
        for key, show in common.CONFIG["shows"].items():
            self.assertRegex(key, r"^[a-z0-9]+$")
            self.assertTrue(show["name"] and show["feed"].startswith("https://"))
            self.assertRegex(show["color"], r"^#[0-9a-fA-F]{6}$")


class Window(unittest.TestCase):
    def test_days_join_up_with_no_gap_or_repeat(self):
        zone = ZoneInfo("America/Chicago")
        first = feeds.window(now=datetime(2026, 12, 18, 7, 7, tzinfo=zone))
        late = feeds.window(now=datetime(2026, 12, 18, 23, 0, tzinfo=zone))
        second = feeds.window(now=datetime(2026, 12, 19, 7, 7, tzinfo=zone))
        self.assertEqual(first, late)
        self.assertEqual(first[1], second[0])
        self.assertEqual(first, feeds.window("2026-12-18"))


class Pieces(unittest.TestCase):
    def test_cut_in_the_quiet_part_and_cover_everything(self):
        rate = transcribe.RATE
        audio = np.ones(700 * rate, dtype=np.float32)
        audio[290 * rate:291 * rate] = 0  # a pause
        edges = transcribe.cuts(audio)
        self.assertTrue(290 * rate < edges[1] < 291 * rate)
        self.assertEqual((edges[0], edges[-1]), (0, len(audio)))
        self.assertTrue(all(b - a <= (transcribe.PIECE + transcribe.SEARCH) * rate for a, b in zip(edges, edges[1:])))


class Email(unittest.TestCase):
    def test_resend_request(self):
        settings = {"email": {"method": "resend", "to": "me@example.com", "from": "Digest <d@example.com>"}}
        with mock.patch.object(send_email, "CONFIG", settings), mock.patch.dict("os.environ", {}, clear=True), \
                mock.patch("urllib.request.urlopen") as opened:
            self.assertEqual(send_email.send("Hi", "text", "<b>html</b>"), "Email sent")
        request = opened.call_args[0][0]
        self.assertEqual(json.loads(request.data)["to"], ["me@example.com"])
        self.assertFalse(request.has_header("Authorization"))  # the cloud adds the key

    def test_off_by_default(self):
        self.assertEqual(send_email.send("Hi", "t", "h"), "Email is off")


if __name__ == "__main__":
    unittest.main()
