"""After an import, the titles of videos that came as bare IDs are looked up a few at a time, each with a short
timeout, with YouTube's oEmbed first and the built-in engine after it. A run whose first lookups all fail stops
early instead of trying hundreds more, a run where nothing answers at all stops too, and progress is logged.

Standard library only, like the rest of the tests. No request leaves this machine.
"""
import importlib.util
import os
import pathlib
import tempfile
import threading
import time
import unittest
import urllib.error

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATE = tempfile.mkdtemp(prefix="tubehaus-fill-test-")
os.environ.update(HT_STATE=STATE, HT_YT_PROXY="", HT_WARP_ROTATE="0")
spec = importlib.util.spec_from_file_location("tubehaus_server_fill", ROOT / "server" / "tubehaus_server.py")
ts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ts)


def vid(i):
    return "v%010d" % i


class Fill(unittest.TestCase):
    def setUp(self):
        self.saved = {k: getattr(ts, k) for k in ("_yt_oembed", "_inv", "log", "ACCOUNTS",
                                                  "IMPORT_FILL_PAR", "IMPORT_FILL_GIVEUP", "IMPORT_FILL_STALL")}
        ts.ACCOUNTS = False
        self.lines = []
        ts.log = lambda tag, msg, *a, **kw: self.lines.append("[%s] %s" % (tag, msg))
        self.calls, self.lk = [], threading.Lock()
        self.ids = [vid(i) for i in range(60)]
        with ts.yt_lock:
            d = ts._yt_load(None)
            d["hist"] = [{"id": v, "title": "", "author": "", "at": 1000 - i} for i, v in enumerate(self.ids)]
            ts.jsave(ts._ytlib_file(None), d)

    def tearDown(self):
        for k, v in self.saved.items():
            setattr(ts, k, v)

    def titles(self):
        with ts.yt_lock:
            return {h["id"]: h for h in ts._yt_load(None)["hist"]}

    def note(self, what, v):
        with self.lk:
            self.calls.append((what, v))

    def test_a_few_at_a_time_and_saved(self):
        live, peak = [0], [0]

        def oembed(v, timeout):
            self.assertLessEqual(timeout, 15)
            with self.lk:
                live[0] += 1
                peak[0] = max(peak[0], live[0])
            time.sleep(0.05)
            with self.lk:
                live[0] -= 1
            return {"title": "Title " + v, "author_name": "Chan " + v}
        ts._yt_oembed = oembed
        ts._inv = lambda *a, **kw: self.fail("the engine was asked though oEmbed answered")
        t0 = time.time()
        ts._yt_import_fill(False, self.ids, None)
        self.assertLess(time.time() - t0, 60 * 0.05 / 2, "one at a time")
        self.assertGreater(peak[0], 1)
        self.assertLessEqual(peak[0], ts.IMPORT_FILL_PAR)
        got = self.titles()
        self.assertEqual(got[vid(7)]["title"], "Title " + vid(7))
        self.assertEqual(got[vid(7)]["author"], "Chan " + vid(7))
        self.assertTrue(any("60/60" in line for line in self.lines), self.lines)

    def test_engine_when_oembed_fails_and_not_for_a_gone_video(self):
        def oembed(v, timeout):
            self.note("oembed", v)
            if v == vid(1):
                raise urllib.error.HTTPError("u", 404, "Not Found", {}, None)     # deleted or private: no title anywhere
            if v == vid(2):
                raise urllib.error.HTTPError("u", 401, "Unauthorized", {}, None)  # not embeddable, but there
            raise urllib.error.URLError("timed out")

        def inv(path, timeout=60):
            v = path.split("/")[-1].split("?")[0]
            self.note("engine", v)
            return ('{"title": "Engine %s", "author": "A", "authorId": "UC%s", "lengthSeconds": 61}' % (v, "x" * 22)).encode()
        ts._yt_oembed, ts._inv = oembed, inv
        ts._yt_import_fill(False, [vid(0), vid(1), vid(2)], None)
        engine = {v for w, v in self.calls if w == "engine"}
        self.assertEqual(engine, {vid(0), vid(2)})
        got = self.titles()
        self.assertEqual(got[vid(0)]["title"], "Engine " + vid(0))
        self.assertEqual(got[vid(0)]["len"], 61)
        self.assertEqual(got[vid(1)]["title"], "")

    def test_gives_up_when_the_first_lookups_all_fail(self):
        ts.IMPORT_FILL_PAR, ts.IMPORT_FILL_GIVEUP = 4, 10

        def broken(*a, **kw):
            if len(a[0]) == 11:
                self.note("try", a[0])
            raise urllib.error.URLError("timed out")
        ts._yt_oembed, ts._inv = broken, broken
        t0 = time.time()
        ts._yt_import_fill(False, self.ids, None)
        self.assertLess(time.time() - t0, 5)
        tried = {v for w, v in self.calls if w == "try"}
        self.assertLessEqual(len(tried), 10 + 4)
        self.assertTrue(any("giving up" in line for line in self.lines), self.lines)

    def test_does_not_give_up_after_some_answered(self):
        ts.IMPORT_FILL_PAR, ts.IMPORT_FILL_GIVEUP = 1, 10
        first = set(self.ids[:3])

        def oembed(v, timeout):
            if v in first:
                return {"title": "T", "author_name": "A"}
            raise urllib.error.HTTPError("u", 404, "Not Found", {}, None)
        ts._yt_oembed = oembed
        ts._inv = lambda *a, **kw: self.fail("the engine was asked for a gone video")
        ts._yt_import_fill(False, self.ids, None)
        self.assertFalse(any("giving up" in line for line in self.lines), self.lines)
        self.assertTrue(any("3/60" in line for line in self.lines), self.lines)

    def test_stops_when_nothing_answers(self):
        ts.IMPORT_FILL_PAR, ts.IMPORT_FILL_STALL = 3, 0.5
        never = threading.Event()

        def hang(v, timeout):
            never.wait(30)
            return {"title": "late", "author_name": "A"}
        ts._yt_oembed = hang
        t0 = time.time()
        ts._yt_import_fill(False, self.ids, None)
        never.set()
        self.assertLess(time.time() - t0, 5)
        self.assertTrue(any("giving up" in line for line in self.lines), self.lines)


if __name__ == "__main__":
    unittest.main()
