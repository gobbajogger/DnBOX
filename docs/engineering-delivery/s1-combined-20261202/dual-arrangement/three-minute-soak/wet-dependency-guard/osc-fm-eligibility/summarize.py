#!/usr/bin/env python3
"""Check oscillator observation counters before drawing eligibility conclusions."""
import argparse, json
from pathlib import Path
KEYS='voices same_osc_raw equal_render_phase mute0 mute1 edge0 edge1 both_edge fm fm_mod fm_same_phase fm_same_index fm_same_sub fm_repeat_inputs fm_repeat_pitch_control'.split()
KEYS += ['wave%d_%s_k%d'%(j, mode, k) for j in range(2) for mode in ('plain','ble') for k in range(3)]
def report(path):
    rows={}
    for line in Path(path).read_text().splitlines():
        if not line.startswith('osc-meter '): continue
        p,*values=map(int,line.split()[1:])
        assert len(values)==len(KEYS) and p not in rows
        row=dict(zip(KEYS,values))
        assert all(0<=v<=row['voices'] for v in values)
        assert row['fm_repeat_inputs']<=row['fm_repeat_pitch_control']<=row['fm_mod']<=row['fm']<=row['voices']
        assert row['same_osc_raw']<=row['equal_render_phase']<=row['voices']
        assert row['both_edge']<=min(row['edge0'],row['edge1'])
        for j in range(2):
            assert row['voices']==sum(row[k] for k in KEYS if k.startswith('wave%d_'%j))
        rows[p]=row
    assert rows
    return rows
def make(catalog, held):
    a=report(catalog); b=report(held)
    assert sorted(a)==list(range(1,907))
    assert set(b)=={867,900,657,656,627,827}
    sums=lambda rows:{k:sum(r[k] for r in rows.values()) for k in KEYS}
    return {'edited_catalog_total':sums(a),'held_unedited_total':sums(b),'held_unedited':b,
            'catalog_heavy_profiles':{p:a[p] for p in b}}
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('catalog');p.add_argument('held')
    a=p.parse_args()
    print(json.dumps(make(a.catalog,a.held),indent=2))
