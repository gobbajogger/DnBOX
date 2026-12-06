import copy
import unittest
from room_credit import HZ, PIN, THRESHOLD, score


def event(kind, tick, core, pc, **kw):
    return dict(edge=19, kind=kind, tick=tick, core=core, pc=pc,
                **({"offset": [-100, 100]} if core else {}), **kw)


def capture():
    state = dict(job=11, done=11, bad=0, park=0, poll=0)
    return dict(elf_sha256=PIN, hz=HZ, callback_inventory_complete=True,
                parity=dict(dma=True, pcm=True, nor=True, ram=True), callbacks=[dict(
        edge=19, start=0, end=5_000_000, markers_complete=True,
        critical_core=0, span_lengths={"1": 8}, tiles=[dict(
            span=1, first=0, count=8, handoff_upper_ticks=1_000,
            ready=event("ready", 200_000, 0, "0200b8c8"),
            end=event("end", 2_200_000, 0, "0200b8cc"),
            **{"return": event("return", 3_000_000, 0, "0200b98c")},
            consumer=event("consumer", 4_200_000, 0, "02020162"))],
        peer_windows=[dict(ack=event("ack", 100_000, 1, "01c00f9e", **state),
            idle=event("idle", 101_000, 1, "01c00f52", **state),
            submit=event("submit", 3_100_000, 0, "0200a0fa", job=12))])])


class Credit(unittest.TestCase):
    def test_credit(self):
        self.assertGreaterEqual(score(capture(), 0)["callbacks"][0]["credit_ticks"], THRESHOLD)

    def test_no_c1_offset(self):
        d = capture()
        del d["callbacks"][0]["peer_windows"][0]["ack"]["offset"]
        with self.assertRaises(KeyError):
            score(d, 0)

    def test_uncertainty_consumes_slack(self):
        d = capture()
        d["callbacks"][0]["peer_windows"][0]["idle"]["offset"] = [0, 1_500_000]
        self.assertFalse(score(d, 0)["qualifies_for_probe"])

    def test_no_proven_idle(self):
        d = capture()
        d["callbacks"][0]["peer_windows"][0]["idle"]["poll"] = 1
        with self.assertRaises(ValueError):
            score(d, 0)

    def test_duplicate_windows(self):
        d = capture()
        w = d["callbacks"][0]["peer_windows"]
        w.append(copy.deepcopy(w[0]))
        with self.assertRaises(ValueError):
            score(d, 0)

    def test_wrong_return_pc(self):
        d = capture()
        d["callbacks"][0]["tiles"][0]["return"]["pc"] = "0201e368"
        with self.assertRaises(ValueError):
            score(d, 0)

    def test_not_enough_neighbors(self):
        with self.assertRaises(ValueError):
            score(capture(), 1)

    def test_original_work_cannot_overlap(self):
        d = capture()
        r = d["callbacks"][0]
        t = copy.deepcopy(r["tiles"][0])
        t["first"] = 8
        r["tiles"].append(t)
        r["span_lengths"]["1"] = 16
        with self.assertRaises(ValueError):
            score(d, 0)

    def test_incomplete_span_rejected(self):
        d = capture()
        d["callbacks"][0]["span_lengths"]["1"] = 16
        with self.assertRaises(ValueError):
            score(d, 0)

    def test_past_original_join_cannot_count(self):
        d = capture()
        cb = d["callbacks"][0]
        cb["tiles"][0]["return"]["tick"] = 2_201_000
        cb["peer_windows"][0]["idle"]["tick"] = 300_000
        self.assertEqual(score(d, 0)["callbacks"][0]["credit_ticks"], 0)

    def test_core0_wait(self):
        d = capture()
        cb = d["callbacks"][0]
        cb["critical_core"] = 1
        for k in ("ready", "end", "return"):
            cb["tiles"][0][k].update(core=1, offset=[-100, 100])
        cb["peer_windows"] = [dict(
            ack=event("ack", 3_000_000, 1, "01c00f9e", job=5, done=5, bad=0),
            wait_start=event("wait_start", 100_000, 0, "0200a07c", job=5),
            wait_success=event("wait_success", 3_100_000, 0, "0200a0c6", job=5))]
        self.assertTrue(score(d, 0)["qualifies_for_probe"])
