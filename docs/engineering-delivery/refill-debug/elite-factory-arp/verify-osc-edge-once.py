from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess,sys,re
base,candidate,harness=map(Path,sys.argv[1:])
with TemporaryDirectory() as d:
    p=Path(d)
    for label,path in [('original',base),('cold_leaf',candidate)]:
        s=path.read_text()
        s=s[s.index('static inline __attribute__((always_inline)) float blep('):s.index('static inline __attribute__((always_inline)) float morph_body(')]
        for n in ('shape','shape_morph','shape_morph_plain','morph_decode','morph_decoded','blep','intedge_quiet','s1c_intedge_ticks'):
            s=re.sub(r'\b'+n+r'\b',label+'_'+n,s)
        signature=f'static inline __attribute__((always_inline)) int {label}_intedge_quiet(uint32_t phase, uint32_t step, int k, float f)\n{{'
        assert s.count(signature)==1
        s=s.replace(signature,signature+f'\n    ++{label}_calls;')
        (p/f'{label}.inc').write_text(f'static unsigned {label}_calls;\n'+s)
    h=harness.read_text()
    h=h.replace('#define DNBOX_DIAG_S1_COLD_K0_LEAF 1','#define DNBOX_DIAG_S1_EDGE_ONCE 1')
    point='int main(void)\n{'
    h=h.replace(point,point+'''
    uint32_t original_phase=0,candidate_phase=0;
    const uint32_t edge_step=1u<<20;
    const float dt0=(float)edge_step*(1.0f/Q32);
    const float base=original_morph_decoded(&original_phase,dt0,1,0.5f,1,edge_step);
    const float candidate=cold_leaf_morph_decoded(&candidate_phase,dt0,1,0.5f,1,edge_step);
    assert(original_calls==2);
    assert(cold_leaf_calls==1 && "K1 BLEP fallback must not rerun the edge check");
    assert(original_phase==candidate_phase && memcmp(&base,&candidate,sizeof(base))==0);
''')
    (p/'host-check.c').write_text(h)
    subprocess.run(['cc','-std=c11','-O2','-fno-fast-math','-ffp-contract=off','-fsanitize=undefined','host-check.c','-lm','-o','host-check'],cwd=p,check=True)
    subprocess.run([str(p/'host-check')],cwd=p,check=True)
