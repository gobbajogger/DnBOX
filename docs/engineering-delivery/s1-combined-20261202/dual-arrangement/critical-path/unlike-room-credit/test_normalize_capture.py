import unittest
from normalize_capture import normalize
from room_credit import half


def capture():
    def ev(pc, tick, core=0, **kw):
        return dict(pc=pc,tick=tick,core=core,offset=[-20,20] if core else [0,0],
                    **{**dict(half=4, job=11, done=11, bad=0, poll=0, park=0,
                        owner=0, left=0, right=0, first=0, count=0, address=0),**kw})
    return [
        ev("0200552e",1000),
        ev("01c00f9e",1100,1), ev("01c00f52",1200,1),
        ev("0200a240",2000,owner=99,left=0x01c75200,right=0x01c75600,count=8),
        ev("0200b8c8",2100,owner=99,left=0x01c75200,right=0x01c75600,count=8),
        ev("0200b8cc",2_002_100), ev("0200b98c",2_100_000),
        ev("02020162",2_200_000,address=0x01c75200),
        ev("0200a0fa",2_300_000,job=12), ev("02005870",3_000_000,half=5),
    ]


class Normalize(unittest.TestCase):
    def test_maps_complete_native_pairs(self):
        r, = normalize(capture(), 1000)
        self.assertTrue(r["markers_complete"])
        self.assertEqual(half(r),1_998_000)

    def test_rank_eligible_for_no_unknown_buffer(self):
        d=capture()
        d[4]["right"]=0x01c75e00
        r,=normalize(d,1000)
        self.assertFalse(r["markers_complete"])

    def test_detect_missing_last_tile_by_entry_count(self):
        d=capture()
        d[3]["count"]=16
        r,=normalize(d,1000)
        with self.assertRaises(ValueError):
            half(r)
