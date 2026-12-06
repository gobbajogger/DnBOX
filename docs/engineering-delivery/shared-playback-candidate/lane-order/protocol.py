#!/usr/bin/env python3
"""Executable scheduler contract model, not firmware or a CPU memory-model proof."""
import itertools
import random
import struct
import unittest

ORDER = ("909", "808", "A", "B", "BREAK")
READY = frozenset(("808", "A", "B"))

def f32(n):
    return struct.unpack("<f", struct.pack("<f", n))[0]

def sat32(n):
    return min((1 << 31) - 1, max(-(1 << 31), n))

def add(a, b):
    # Saturating and rounded arithmetic make a wrong mix order observable.
    return (sat32(a[0] + b[0]), f32(a[1] + b[1]),
            sat32(a[2] + b[2]), f32(a[3] + b[3]))

def serial(raw):
    acc = (0, 0.0, 0, 0.0)
    for job in ORDER:
        acc = add(acc, raw[job])
    return acc

class ProtocolError(Exception):
    pass

class Pilot:
    def __init__(self, peer, data):
        assert peer in ("A", "B")
        local = "B" if peer == "A" else "A"
        self.steps = {0: ("909", f"start:{local}", f"release:{local}"),
                      1: ("start:808", "release:808", f"start:{peer}", f"release:{peer}", "ack")}
        self.cursor = [0, 0]
        self.data = data
        self.running = {}
        self.ready = {}
        self.visits = {}
        self.mixed = []
        self.acc = (0, 0.0, 0, 0.0)
        self.acked = self.joined = self.failed = False

    def _need(self, ok):
        if not ok or self.failed:
            self.failed = True
            raise ProtocolError()

    def _once(self, job):
        self._need(job not in self.visits)
        self.visits[job] = 1
        return self.data[job]

    def _mix(self, job, raw):
        self._need(len(self.mixed) < len(ORDER) and job == ORDER[len(self.mixed)])
        self.mixed.append(job)
        self.acc = add(self.acc, raw)

    def event(self, core, event):
        seq = self.steps[core]
        self._need(not self.joined and self.cursor[core] < len(seq)
                   and event == seq[self.cursor[core]])
        self.cursor[core] += 1
        if event == "909":
            self._mix("909", self._once("909"))
        elif event == "ack":
            self.acked = True
        else:
            action, job = event.split(":")
            if action == "start":
                self.running[job] = self._once(job)
            else:  # Abstract release: publish the payload before the ready marker.
                self.ready[job] = self.running.pop(job)

    def join(self):
        # Abstract acquire follows ACK and checks the completely published slots.
        self._need(not self.joined and self.acked and not self.running
                   and self.ready.keys() == READY and self.mixed == ["909"]
                   and self.cursor[1] == len(self.steps[1]))
        self.joined = True

    def commit(self):
        self._need(self.joined and self.mixed == ["909"])
        for job in ORDER[1:-1]:
            self._mix(job, self.ready.pop(job))
        self._mix("BREAK", self._once("BREAK"))
        return self.acc

    def timeout(self):
        self._need(not self.joined)
        self.failed = True

def sequence(peer, data, positions):
    p = Pilot(peer, data)
    for i in range(8):
        core = 0 if i in positions else 1
        p.event(core, p.steps[core][p.cursor[core]])
    return p

def random_inputs(rng):
    vals = (-2147483648, -2147483647, -1, 0, 1, 2147483646, 2147483647)
    floats = (-1e20, -65536.0, -1.0, -1e-20, -0.0, 0.0, 1e-20, 1.0, 65536.0, 1e20)
    return {p: (rng.choice(vals), f32(rng.choice(floats)),
                rng.choice(vals), f32(rng.choice(floats))) for p in ORDER}

def bits(acc):
    return struct.pack("<ifif", *acc)

class Contract(unittest.TestCase):
    def assert_committed(self, p, data):
        p.join()
        self.assertEqual(bits(p.commit()), bits(serial(data)))
        self.assertEqual(p.mixed, list(ORDER))
        self.assertEqual(p.visits, dict.fromkeys(ORDER, 1))
        self.assertEqual(p.ready, {})
        return p.acc

    def test_all_legal_interleavings_both_assignments(self):
        rng = random.Random(500)
        inputs = random_inputs(rng)
        for peer, positions in itertools.product(("A", "B"), itertools.combinations(range(8), 3)):
            self.assert_committed(sequence(peer, inputs, positions), inputs)

    def test_random_pairs_with_identical_physical_lane_operands(self):
        rng = random.Random(0xD0B0)
        for _ in range(10000):
            data = random_inputs(rng)
            a = self.assert_committed(sequence("A", data, rng.sample(range(8), 3)), data)
            b = self.assert_committed(sequence("B", data, rng.sample(range(8), 3)), data)
            self.assertEqual(bits(a), bits(b))

    def test_mix_order_witness(self):
        # This data must fail if A/B mix order is reversed.
        d = {job: (0, 0.0, 0, 0.0) for job in ORDER}
        d["909"] = (2147483647, f32(1e20), 2147483647, f32(1e20))
        d["A"] = (2147483647, 1.0, 2147483647, 1.0)
        d["B"] = (-2147483647, f32(-1e20), -2147483647, f32(-1e20))
        wrong = (0, 0.0, 0, 0.0)
        for j in ("909", "808", "B", "A", "BREAK"):
            wrong = add(wrong, d[j])
        self.assertNotEqual(bits(serial(d)), bits(wrong))
        for peer in ("A", "B"):
            self.assert_committed(sequence(peer, d, {0, 1, 2}), d)

    def test_early_duplicate_out_of_order_never_replay(self):
        d = random_inputs(random.Random(7))
        for peer in ("A", "B"):
            for action in (lambda p: p.commit(), lambda p: p.join(),
                           lambda p: p.event(1, "ack"), lambda p: p.event(1, "release:808"),
                           lambda p: p.event(0, "start:" + peer)):
                p = Pilot(peer, d)
                with self.assertRaises(ProtocolError):
                    action(p)
                self.assertEqual(p.visits, {})
                self.assertTrue(p.failed)
            p = Pilot(peer, d)
            p.event(1, "start:808")
            with self.assertRaises(ProtocolError):
                p.event(1, "start:808")
            self.assertEqual(p.visits, {"808": 1})
            p = sequence(peer, d, {0, 1, 2})
            self.assert_committed(p, d)
            with self.assertRaises(ProtocolError):
                p.commit()
            self.assertEqual(p.visits, dict.fromkeys(ORDER, 1))

    def test_timeout_each_prefix_no_commit_or_replay(self):
        d = random_inputs(random.Random(19))
        for peer, positions, cutoff in itertools.product(("A", "B"), itertools.combinations(range(8), 3), range(8)):
            p = Pilot(peer, d)
            for i in range(cutoff):
                core = 0 if i in positions else 1
                p.event(core, p.steps[core][p.cursor[core]])
            visits, mixed = p.visits.copy(), p.mixed[:]
            p.timeout()
            with self.assertRaises(ProtocolError):
                p.join()
            with self.assertRaises(ProtocolError):
                p.commit()
            with self.assertRaises(ProtocolError):
                p.event(1, "start:808")
            self.assertEqual(p.visits, visits)
            self.assertEqual(p.mixed, mixed)
            self.assertNotIn("BREAK", p.visits)

if __name__ == "__main__":
    unittest.main(verbosity=2)
