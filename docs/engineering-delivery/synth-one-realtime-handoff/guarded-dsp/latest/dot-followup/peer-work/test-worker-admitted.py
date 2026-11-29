import importlib.util
from pathlib import Path
file=Path(__file__).with_name("check-worker-admitted.py")
spec=importlib.util.spec_from_file_location("check_worker",file)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
check=module.check
tile=8
header=[(1,0,'audio',1),(2,0,'work_len',24),(3,0,'work_ready',0),(4,0,'work_released',0),(5,0,'mb_fn',0xAA),(6,0,'mb_job',101)]
done=[(15,1,'mb_done',101),(16,0,'audio',0)]
pub=[(7,1,'work_ready',8),(8,1,'work_ready',16),(9,0,'work_released',8),
     (10,1,'work_ready',24),(11,0,'work_released',16)]
def replay(rows): return check(rows,{0xAA},8,256)
base=replay(header+pub+done)
assert base['totals']=={'minimum_accepted_timeline_frames':16,'maximum_accepted_timeline_frames':24}
assert base['acknowledged_jobs']==1 and base['fully_produced_jobs']==1
fallback=replay(header+pub[:3]+[(10,0,'work_released',0xffffffff),(16,0,'audio',0)])
assert fallback['jobs'][0]['cancelled'] and fallback['totals']['minimum_accepted_timeline_frames']==8
assert fallback['totals']['maximum_accepted_timeline_frames']==16
assert replay(header+done)['jobs_proven_zero_consumed']==1
assert replay(header+pub)['launch_count']==0 # unclosed callback
try: replay(header+[(7,0,'work_released',8)]+done)
except ValueError: pass
else: raise AssertionError('accepted unsealed release')
try: replay(header+[(7,1,'work_ready',24)]+done)
except ValueError: pass
else: raise AssertionError('accepted skipped publication')
print('PASS: consumed prefix, final ambiguity, abort, unclosed shot, ACK without work, malformed seal/release')
