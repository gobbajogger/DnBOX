import unittest
from strict_witness import strict_geometry, PERIOD

def minimum():
    arm=10
    start={"event":"dma_epoch","reason":"arm","tick":arm}
    edges=[{"event":"dma_edge","seq":i,"scheduled_tick":arm+i*PERIOD} for i in (1,2)]
    done={"event":"dma_end","tick":arm+2*PERIOD+1,"next_scheduled_tick":arm+3*PERIOD}
    hdr={"event":"dma_witness","schema":1,"hz":2880000000,"cycle_ticks":8,"bank_bytes":4096}
    return [hdr,start,*edges,done]

class DirectGeometry(unittest.TestCase):
    def test_good(self):
        self.assertEqual(2,strict_geometry(minimum(),2048*2,20))
    def test_bad(self):
        d=minimum()
        cases=[(d,4097,20),(d,4096,100),([*d[:2],d[1],*d[2:]],4096,20),
               ([*d[:2],dict(d[2],scheduled_tick=d[2]["scheduled_tick"]+1),*d[3:]],4096,20),
               ([*d[:2],dict(d[2],seq=2),*d[3:]],4096,20), (d[:-1],4096,20),
               ([*d[:-1],dict(d[-1],next_scheduled_tick=30_000_000_000)],4096,20),
               ([*d[:-1],dict(d[-1],tick=24_480_000_001,
                    next_scheduled_tick=30_000_000_000)],4096,8500),
               ([*d[:-1],dict(d[-1],tick=d[-1]["next_scheduled_tick"])],4096,20)]
        for rows,n,ms in cases:
            with self.subTest(rows=rows,n=n,ms=ms):
                with self.assertRaises(ValueError):
                    strict_geometry(rows,n,ms)

if __name__ == "__main__":
    unittest.main()
