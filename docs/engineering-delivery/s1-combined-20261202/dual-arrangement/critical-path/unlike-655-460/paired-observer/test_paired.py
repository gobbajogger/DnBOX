import unittest
from paired import assess, paired


def el(lo,hi=None):
    return [lo,lo if hi is None else hi]


def row():
    return dict(logical=4096,n=256,steps=[1,2,3,4,5],
                voices=[[48,1,52,1],[48,1,52,1]],
                clean_progress=True,anchor_complete=True,xruns_during=0,
                a=dict(core=0,ready=el(100),end=el(140)),
                b=dict(core=1,ready=el(104),end=el(144)),
                stages=[0,10,80,141,150],ack=el(149))


class Paired(unittest.TestCase):
    def test_parallel_max_not_sum(self):
        r=assess(row())
        self.assertEqual(r["workload_by_core"],[[40,40],[40,40]])
        self.assertEqual(r["parallel_synth_work"],[40,40])
        self.assertEqual(r["simultaneous_synth"],[36,36])

    def test_drop_changes_logical_partition(self):
        a,b=row(),row()
        b["logical"]+=256
        self.assertEqual(paired([a],[b]),[])

    def test_reject_different_voices(self):
        a,b=row(),row()
        b["voices"][0][1]=2
        self.assertEqual(paired([a],[b]),[])

    def test_reject_unproven_progress_even_if_same_edge(self):
        a,b=row(),row()
        b["clean_progress"]=False
        self.assertEqual(paired([a],[b]),[])

    def test_reject_duplicate_logical_span(self):
        a,b=row(),row()
        with self.assertRaises(ValueError):
            paired([a,a],[b])

    def test_no_c1_clock_inference(self):
        r=row(); r["b"]["end"]=None
        with self.assertRaises(ValueError):
            assess(r)

    def test_allow_measured_target_failure_not_prior_progress_jump(self):
        a,b=row(),row()
        b["xruns_during"]=1
        self.assertEqual(len(paired([a],[b])),1)

class RawNegative(unittest.TestCase):
    def test_missing_snapshot_schema_rejected(self):
        from raw_to_rows import collect
        with self.assertRaises(ValueError):
            collect(["dnbox-stage 12672000001 1c7c0e8 0 [1,300]\n"])

    def test_c1_unknown_engine_stage_is_bracket_not_point(self):
        r=row()
        r["stages"] = [[0,0],[5,30],[60,100],[141,141],[144,156]]
        self.assertEqual(assess(r)["post808_to_mixB"],[44,96])
