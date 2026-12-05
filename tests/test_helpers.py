"""Tests for helpers.py (no Discord needed):  python -m unittest discover -s tests"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from helpers import WarnStore, env_id, load_env, parse_duration, poll_options, ticket_channel_name  # noqa: E402


class HelperTests(unittest.TestCase):
    def test_parse_duration(self):
        self.assertEqual(parse_duration("90s"), 90)
        self.assertEqual(parse_duration("10m"), 600)
        self.assertEqual(parse_duration("1h30m"), 5400)
        self.assertEqual(parse_duration(" 2H "), 7200)
        for bad in ("", "abc", "10", "0m", "25h", "5d"):
            self.assertIsNone(parse_duration(bad), bad)

    def test_poll_options(self):
        self.assertEqual(poll_options("Pizza, Tacos | Burgers"), ["Pizza", "Tacos", "Burgers"])
        self.assertIsNone(poll_options("Only one"))
        self.assertIsNone(poll_options("a,b,c,d,e"))

    def test_ticket_channel_name(self):
        self.assertEqual(ticket_channel_name("Wyatt B!"), "ticket-wyatt-b")
        self.assertEqual(ticket_channel_name("___"), "ticket-___".replace("___", "user"))

    def test_warn_store_saves_and_reloads(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "w.json")
            s = WarnStore(path)
            self.assertEqual(s.add(1, 2, "spam", 9, now=100), 1)
            self.assertEqual(s.add(1, 2, "caps", 9, now=200), 2)
            again = WarnStore(path)
            self.assertEqual([w["reason"] for w in again.list(1, 2)], ["spam", "caps"])
            self.assertEqual(again.clear(1, 2), 2)
            self.assertEqual(WarnStore(path).list(1, 2), [])

    def test_env(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, ".env")
            with open(p, "w") as f:
                f.write("# comment\nDEMO_TEST_ID=123\nDEMO_TEST_BAD=abc\n")
            load_env(p)
            self.assertEqual(env_id("DEMO_TEST_ID"), 123)
            self.assertIsNone(env_id("DEMO_TEST_BAD"))
            self.assertIsNone(env_id("DEMO_TEST_MISSING"))


if __name__ == "__main__":
    unittest.main()
