import unittest
from check import verify

class LoadTest(unittest.TestCase):
    def test_both_lane_orders_and_negative_samples(self):
        a=dict(program=627,roots=[48,52,55,59,62,65],arp_on=0,delay_on=1.0,
               room_on=1.0,room_mix=.775,delay_mix=.755,pool_bytes=2152)
        b=dict(a,program=827,room_mix=.131122,delay_mix=.0551219)
        proto=dict(load_verified=True,loops=5,triggered_909_808=[11,11])
        self.assertTrue(verify(dict(proto,lanes=[a,b]),[627,827])["load_verified"])
        self.assertTrue(verify(dict(proto,lanes=[b,a]),[827,627])["load_verified"])
        for fixture in (dict(proto,loops=4,lanes=[a,b]),
                        dict(proto,lanes=[dict(a,delay_on=0),b]),
                        dict(proto,lanes=[dict(a,roots=[48,52,55]),b]),
                        dict(proto,lanes=[a,dict(b,delay_mix=float("nan"))])):
            with self.assertRaises(ValueError):verify(fixture,[627,827])
if __name__=="__main__":unittest.main()
