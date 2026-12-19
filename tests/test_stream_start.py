"""Playback error 1001 at 0:00 on some videos.

Shaka's 1001 with a 403 is YouTube's video server turning a stream away. A 403 on the first byte was always taken
for an expired address: the video was looked up again with the same client, whose fresh addresses were refused the
same way, twice, and the player gave up after about 20 seconds. Only a cutoff part way switched to SABR.
Now a start refused for two lookups in a row (two different expire= values) switches the video to SABR and asks the
refused client last next time, while a single refusal still just looks the video up again.

Standard library only, like the rest of the tests.
"""
import importlib.util
import os
import pathlib
import tempfile
import time
import unittest

STATE = tempfile.mkdtemp(prefix="tubehaus-stream-test-")
os.environ.update(HT_STATE=STATE, HT_YT_PROXY="", HT_WARP_ROTATE="0")
spec = importlib.util.spec_from_file_location(
    "tubehaus_server_stream", pathlib.Path(__file__).resolve().parent.parent / "server" / "tubehaus_server.py")
ts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ts)

VID = "HarryPotter"


def addr(gid, expire, itag=137):
    return "https://rr1---sn-x.googlevideo.com/videoplayback?id=%s&itag=%d&expire=%d" % (gid, itag, expire)


class RefusedFromTheStart(unittest.TestCase):
    def setUp(self):
        for t in (ts._sabr_prefer, ts._gv_ids, ts._gv_start, ts._gv_refused):
            t.clear()
        self.sabr = ts.SABR
        ts.SABR = "1"
        self.later = int(time.time()) + 6 * 3600

    def tearDown(self):
        ts.SABR = self.sabr

    def lookup(self, expire, client="VISIONOS"):
        urls = [addr("o-hp", expire, 137), addr("o-hp", expire, 140)]
        ts.gv_remember(VID, client, [{"url": u} for u in urls])
        return urls

    def test_one_refused_start_only_looks_the_video_up_again(self):
        v, a = self.lookup(self.later)
        self.assertIsNone(ts.gv_cut_off(v, "bytes=0-1000"))
        self.assertIsNone(ts.gv_cut_off(a, "bytes=0-1000"))     # the audio of the same lookup: still one lookup
        self.assertFalse(ts.sabr_preferred(VID))
        self.assertEqual(ts.gv_refused_clients(VID), frozenset())

    def test_refused_again_after_a_fresh_lookup_switches_to_sabr(self):
        v, _ = self.lookup(self.later)
        self.assertIsNone(ts.gv_cut_off(v, "bytes=0-1000"))
        v2, _ = self.lookup(self.later + 60)                     # the fresh addresses of the next lookup
        self.assertEqual(ts.gv_cut_off(v2, "bytes=0-1000"), VID)
        self.assertTrue(ts.sabr_preferred(VID))
        self.assertEqual(ts.gv_refused_clients(VID), {"VISIONOS"})

    def test_no_range_counts_as_the_start(self):
        self.assertIsNone(ts.gv_cut_off(self.lookup(self.later)[0], None))
        self.assertEqual(ts.gv_cut_off(self.lookup(self.later + 1)[0], None), VID)

    def test_expired_addresses_never_count(self):
        past = int(time.time()) - 10
        self.assertIsNone(ts.gv_cut_off(self.lookup(past)[0], "bytes=0-"))
        self.assertIsNone(ts.gv_cut_off(self.lookup(past - 1)[0], "bytes=0-"))
        self.assertFalse(ts.sabr_preferred(VID))

    def test_with_sabr_off_the_other_client_is_still_asked_first(self):
        ts.SABR = "0"
        self.assertIsNone(ts.gv_cut_off(self.lookup(self.later)[0], "bytes=0-"))
        self.assertIsNone(ts.gv_cut_off(self.lookup(self.later + 1)[0], "bytes=0-"))
        self.assertFalse(ts.sabr_preferred(VID))
        self.assertEqual(ts.gv_refused_clients(VID), {"VISIONOS"})

    def test_the_refused_client_is_asked_last(self):
        ts._gv_refused[VID] = (frozenset({"VISIONOS"}), time.time() + 60)
        asked, it_call = [], ts.it_call

        def fake(kind, body, client, *a, **kw):
            asked.append(client["clientName"])
            return {"playabilityStatus": {"status": "OK"}, "videoDetails": {"videoId": VID},
                    "streamingData": {"adaptiveFormats": [{"url": addr("o-hp", self.later)}]}}
        ts.it_call = fake
        try:
            d, client = ts._eng_player(VID, 1)
        finally:
            ts.it_call = it_call
        self.assertEqual(client, "IOS_PRODUCER")
        self.assertEqual(asked, ["IOS_PRODUCER"])

    def test_a_refusal_wears_off(self):
        ts._gv_refused[VID] = (frozenset({"VISIONOS"}), time.time() - 1)
        self.assertEqual(ts.gv_refused_clients(VID), frozenset())

    def test_each_client_counts_on_its_own_and_both_end_up_last(self):
        ts.SABR = "0"
        self.assertIsNone(ts.gv_cut_off(self.lookup(self.later)[0], "bytes=0-"))
        self.assertIsNone(ts.gv_cut_off(self.lookup(self.later + 1)[0], "bytes=0-"))   # VISIONOS refused twice
        self.assertIsNone(ts.gv_cut_off(self.lookup(self.later + 2, "IOS_PRODUCER")[0], "bytes=0-"))
        self.assertEqual(ts.gv_refused_clients(VID), {"VISIONOS"})                 # IOS_PRODUCER: only once so far
        self.assertIsNone(ts.gv_cut_off(self.lookup(self.later + 3, "IOS_PRODUCER")[0], "bytes=0-"))
        self.assertEqual(ts.gv_refused_clients(VID), {"VISIONOS", "IOS_PRODUCER"})
        self.assertIsNone(ts.gv_cut_off(self.lookup(self.later + 4)[0], "bytes=0-"))   # counting starts over
        self.assertEqual(ts._gv_start[(VID, "VISIONOS")], {str(self.later + 4): ts._gv_start[(VID, "VISIONOS")][str(self.later + 4)]})


if __name__ == "__main__":
    unittest.main()
