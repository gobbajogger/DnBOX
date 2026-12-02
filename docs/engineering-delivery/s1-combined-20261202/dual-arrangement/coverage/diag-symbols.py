"""Format stock native publication signals (known ELF symbols only)."""
import sys
needed={'eng_job_arg':4,'eng_stage':4,'eng_c1_mask':1,'eng_c1_next':1,'eng_808_body':1,
        'eng_fx_done':4,'eng_fx_n':4,'audio_xruns':4}
needed["eng_808_diag_phase"]=4
symbols={}
for l in sys.stdin:
    row=l.split()
    if len(row)!=4: continue
    a, n, _, k=row
    a=int(a,16); n=int(n,16)
    if k in needed:
        assert n==needed[k],(k,n)
        symbols[k]=(a,n)
    elif k=='x0x_dbg':
        assert n==52
        symbols['completed_halves']=(a+4,4); symbols['last_us']=(a+32,4)
    elif k=='bass_render_ok':
        assert n==2
        symbols['bass_A']=(a,1); symbols['bass_B']=(a+1,1)
if len(symbols)!=len(needed)+4:
    raise SystemExit(f'incomplete native layout: {symbols}')
for k,(a,n) in symbols.items():
    print(f'{a:x} {n} {k}')
