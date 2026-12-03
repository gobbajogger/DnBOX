import unittest
from select_window import ROOTS,choose
ACTIVE=tuple(x for _ in range(2) for p in ROOTS for x in (p,1))
def row(marker,tick,half,**kw):
 d=dict(marker=marker,tick=tick,half=half,xruns=0,guard=0)
 return d|kw
def callback(start,end,h,xrun=False,voices=ACTIVE):
    return [row('open',start,h),row('stage0',start+1,h,n=256,logical=0,voices=voices),
            row('stage0',start+4,h,n=256,logical=256,voices=voices),
            row('close',end,h+1)]+([row('xrun',end+1,h+1,xruns=1)] if xrun else [])
DMA=[(21,1000,1004),(22,1200,1201),(23,1400,1402)]
class Windows(unittest.TestCase):
 def test_match_next_physical_not_callback_ordinal(self):
  x=choose(callback(1010,1205,299,True)+callback(1210,1290,300),DMA,{22},max_open_ticks=40)
  self.assertEqual(22,x['failed']['deadline_edge'])
  self.assertEqual(23,x['healthy']['deadline_edge'])
 def test_reject_voice_less_span_or_wrong_geometry(self):
  for extra in ('missing','dirty','moved','no-xrun'):
   a=callback(1010,1205,299,extra!='no-xrun')
   if extra=='missing':a.pop(1)
   elif extra=='dirty':a[1]['voices']=ACTIVE[:-2]
   elif extra=='moved':a.insert(2,row('voice-write',1012,299))
   with self.assertRaisesRegex(ValueError,"no comparable"):choose(a,DMA,{22},max_open_ticks=40)
if __name__=='__main__':unittest.main()
