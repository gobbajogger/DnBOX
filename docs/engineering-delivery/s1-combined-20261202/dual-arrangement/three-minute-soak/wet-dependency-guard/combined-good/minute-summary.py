from pathlib import Path
import json
d=Path(__file__).resolve().parent
modes=('base','osc','both')
r={k:json.loads((d/f'min-{k}.json').read_text()) for k in modes}
assert len({r[k]['artifacts']['tape.txt'] for k in modes})==1
assert len({r[k]['active_scored'] for k in modes})==1
p=[(d/f'minute/{k}-867-900.stage').read_text().split()[:6] for k in modes]
assert p[0]==p[1]==p[2]
assert all(r[k]['perf_ctl']=='337f4d00' for k in modes)
print(json.dumps(dict(profile='bc9cfa64671a543b8e415478762e175d4847b94f before inline Room',
   tape_sha256=r['base']['artifacts']['tape.txt'],
   rows=r,stock_to_stacked_peak_change_us=r['both']['peak_us']-r['base']['peak_us'],
   oscillator_to_stacked_peak_change_us=r['both']['peak_us']-r['osc']['peak_us'],
   stock_to_stacked_active_miss_change=r['both']['active_failed']-r['base']['active_failed']),indent=2))
