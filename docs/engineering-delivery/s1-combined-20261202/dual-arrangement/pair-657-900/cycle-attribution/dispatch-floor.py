#!/usr/bin/env python3
"""Compute a whitelist of already charged DSP operations, not elapsed timing."""
from pathlib import Path
import json,sys
prefix=("voice_run_generic","s1c_render","s1u_","d9_","d8_","shape_kind0",
        "finish_room_span","phaser_ch","render_sub","fm_sin_pi","lfo01_code","lfo10_code",
        "master_process_st","breaks_render","tom_tick_mode","tom_body_run","sd_tick",
        "bd_tick","cy_body","cy_combine","cy_sustain","lane_mix","lane_meter",
        "kit_mono_direct","hat_split_gate","hat_run_split","hat_split_shell",
        "fx_reverb","fx_delay","dl_tap","bank_block","bank_quiet_four","cb_run",
        "foam_drive","s1_wave_morph")
for fname in sys.argv[1:]:
 j=json.loads(Path(fname).read_text())
 selected=[]
 for f in j['functions']:
    selected.append({k:v for k,v in f.items() if k.startswith(prefix)})
 eighth=[sum(x['eighth_cycles'] for x in f.values()) for f in selected]
 total=sum(eighth)
 print(j['case'], 'selected DSP core ms', *[round(v/2880000,4) for v in eighth],
       'ideal concurrent floor ms', round(total/5760000,4),
       'buckets', *[len(f) for f in selected])
