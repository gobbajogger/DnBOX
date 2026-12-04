from collections import namedtuple
from unittest import TestCase, main
from replay_space import SpaceError, check

Usage = namedtuple("Usage","total used free")
MiB = 1024 * 1024
class TestReplaySpace(TestCase):
    def test_blocks_oversubscribed_batch(self):
        with self.assertRaisesRegex(SpaceError,"short by"):
            check(".", 128*MiB, 4, 128*MiB, usage=lambda _: Usage(1000,0,600*MiB))
    def test_reserve_uses_concurrent_peak_not_total_run_count(self):
        r = check(".", 128*MiB, 2, 128*MiB, usage=lambda _: Usage(1000,0,600*MiB))
        self.assertEqual(r["minimum_free_bytes"],384*MiB)
        self.assertEqual(r["headroom_bytes"],216*MiB)
    def test_zero_and_boolean_limits_do_not_disable_guard(self):
        for passes in (0, True, -1):
            with self.assertRaises(SpaceError):
                check(".", 128*MiB, passes, 128*MiB)
if __name__=="__main__":
    main()
