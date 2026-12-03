import json
import math
from pathlib import Path
import unittest
from model import Key, Span, State, Rejected

MASK=2**32-1

def step(h, x):
    # Intentionally order-sensitive surrogate (not the Room DSP).
    l,r,wet=x
    h=((h<<5) ^ (l*3+r*7+wet*11) ^ (h>>3)) & MASK
    return h,(h^l,h^r)

def data(n):
    return tuple((i+101,(i*i+773)&MASK,i%19) for i in range(n))

def ordered(items):
    h=335
    y=[]
    for x in items:
        h,s=step(h,x)
        y.append(s)
    return tuple(y),h

def span(n=13,tile=4,depth=2,deadline=1000,age=100,cycles=100):
    return Span(Key(1764,0x01c63368,n),335,step,tile=tile,depth=depth,
                deadline=deadline,pending_limit=age,cycle_limit=cycles)

class Model(unittest.TestCase):
    def test_early_fallback_once(self):
        m=span(); k=m.key
        with self.assertRaises(Rejected): m.mix(k)
        with self.assertRaises(Rejected): m.fallback(Key(1763,k.owner,k.frames))
        m.fallback(k)
        self.assertEqual(m.source_fallback_render(k,data(k.frames),1,1),ordered(data(k.frames)))
        with self.assertRaises(Rejected): m.source_fallback_render(k,data(k.frames),3,1)
        with self.assertRaises(Rejected): m.publish(k,0,data(4),3)

    def test_no_publish_replay_holes_or_overflow(self):
        m=span();k=m.key; d=data(k.frames)
        with self.assertRaises(Rejected):m.publish(k,4,d[4:8],1)
        m.publish(k,0,d[:4],1)
        with self.assertRaises(Rejected):m.fallback(k)
        with self.assertRaises(Rejected):m.publish(k,0,d[:4],2)
        m.publish(k,4,d[4:8],2)
        with self.assertRaises(Rejected):m.publish(k,8,d[8:12],3)
        self.assertEqual((m.published,m.highwater,m.committed,m.history),(8,2,0,335))
        with self.assertRaises(Rejected):m.consume(k,3,1,actor='source')
        m.consume(k,3,1)
        m.publish(k,8,d[8:12],5)
        m.consume(k,5,1)
        m.publish(k,12,d[12:],6)
        m.dry_ack(k,6)
        with self.assertRaises(Rejected):m.room_ack(k,6)
        with self.assertRaises(Rejected):m.mix(k)
        m.consume(k,6,1);m.consume(k,7,1)
        self.assertEqual(m.room_ack(k,8),ordered(d))
        self.assertEqual(m.mix(k),ordered(d)[0])
        with self.assertRaises(Rejected):m.dry_ack(k,8)

    def test_payload_snapshot_and_single_writer(self):
        m=span(n=4);k=m.key; d=[list(x) for x in data(k.frames)]
        with self.assertRaises(Rejected): m.publish(k,0,d,1,actor='peer')
        with self.assertRaises(Rejected): m.publish(k,0,[(1,2)]*4,1)
        m.publish(k,0,d,1)
        d[0][0]=0
        m.consume(k,2,1);m.dry_ack(k,3)
        self.assertEqual(m.room_ack(k,3),ordered(data(k.frames)))

    def test_postcommit_fault_never_replays(self):
        for action in (lambda m,k:m.consume(k,2,101),
                       lambda m,k:m.consume(k,200,1),
                       lambda m,k:m.timeout(k,1001)):
            m=span();k=m.key;m.publish(k,0,data(4),1)
            with self.assertRaises(Rejected):action(m,k)
            self.assertEqual(m.state,State.FAILED)
            with self.assertRaises(Rejected):m.fallback(k)
            with self.assertRaises(Rejected):m.mix(k)

    def test_age_and_timeout_before_first_emit_no_mix(self):
        m=span(age=2)
        m.publish(m.key,0,data(4),1)
        with self.assertRaises(Rejected):m.publish(m.key,4,data(4),4)
        self.assertEqual(m.state,State.FAILED)
        m=span()
        with self.assertRaises(Rejected):m.timeout(m.key,1001)
        self.assertTrue(m.fallback_used)
        self.assertEqual(m.state,State.FAILED)

    def test_verified_native_brackets_as_availability_only(self):
        # One arbitrary model service tick, not a measured or imputed cost.
        receipt=Path(__file__).parents[1]/'timed-on-v1/intervals.json'
        obs=json.loads(receipt.read_text())
        self.assertEqual((obs['edge'],obs['guest_half']),(484,400))
        self.assertEqual([j['definitely_ready_prefix_before_wait'] for j in obs['bounds']],[18,210,229])
        for j in obs['bounds']:
            d=data(j['frames'])
            m=span(j['frames'],tile=8,deadline=2_000_000,age=2_000_000,cycles=32)
            # Offset lower than wait is clipped to t=0; publish only when the
            # supplied *upper* readiness endpoint admits the whole tile.
            now=0
            for chunk in j['checkpoints']:
                i=chunk['frames']
                if i==1:continue
                now=max(now,math.ceil(chunk['ready_rel_wait_hi_us']*2880))
                m.publish(m.key,m.published,d[m.published:i],now)
                m.consume(m.key,now,1)
                now+=1
            m.dry_ack(m.key,now)
            self.assertEqual(m.room_ack(m.key,now),ordered(d))
            self.assertEqual(m.highwater,1)

if __name__=='__main__': unittest.main()
