from pathlib import Path
p=Path('firmware/src/app/main_fm1.c');s=p.read_text()
anchor='} x0x_dbg __attribute__((section(".noinit")));'
s=s.replace(anchor,anchor+'\nvolatile uint32_t comp_probe[6][5];\nvolatile unsigned comp_probe_slot=6;',1)
a='    x0x_dbg.in_audio = 1;'
assert a in s
s=s.replace(a,a+'\n    comp_probe_slot=x0x_dbg.halves-302u;',1);p.write_text(s)
p=Path('firmware/src/dsp/s1c/s1u.c');s=p.read_text()
a='float s1u_comp(float *st, float x, const s1u_cc *k, int upd)'
s=s.replace(a,'extern volatile unsigned comp_probe_slot;\nextern volatile unsigned comp_probe[6][5];\n'+a,1)
a='    if (upd) {\n        float over = st[0] > 0.0f'
assert a in s
s=s.replace(a,'''    if (upd) {
        unsigned probe=comp_probe_slot;
        if (probe<6u) {
            comp_probe[probe][0]++;
            if (st[0]>0.0f) {
                comp_probe[probe][1]++;
                if (k->thr>=-12.04119982f && k->thr <= 0.0f) {
                    comp_probe[probe][2]++;
                    if (st[0]<=0.25f) comp_probe[probe][3]++;
                }
            }
            if (st[1]!=0.0f) comp_probe[probe][4]++;
        }
        float over = st[0] > 0.0f''',1)
p.write_text(s)
