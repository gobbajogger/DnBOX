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
        signature=f'static inline __attribute__((always_inline)) float {label}_blep(float t, float dt)\n{{'
        assert s.count(signature)==1
        s=s.replace(signature,signature+f'\n    ++{label}_calls;')
        (p/f'{label}.inc').write_text(f'static unsigned {label}_calls;\n'+s)
    h=harness.read_text().replace('#define DNBOX_DIAG_S1_COLD_K0_LEAF 1','#define DNBOX_DIAG_S1_COLD_K0_LEAF 1\n#define DNBOX_DIAG_S1_COLD_K0_BOTH_QUIET 1')
    h=h.replace('#include "original.inc"','typedef union { float f; uint32_t u; } s1c_fb;\n#include "original.inc"')
    point='int main(void)\n{'
    h=h.replace(point,point+'''
    const float out_a=original_shape_morph(0,0.0231959f,0.375f,0.005f);
    const float out_b=cold_leaf_shape_morph(0,0.0231959f,0.375f,0.005f);
    assert(original_calls==2);
    assert(cold_leaf_calls==0 && "certified quiet K0 must bypass both BLEP bodies");
    assert(memcmp(&out_a,&out_b,sizeof(out_a))==0);
    unsigned skipped=0;
    for (unsigned j=1;j<257;j++) {
        float dt=(float)j/1028.0f;
        const float centers[]={0.0f,0.5f,1.0f};
        for (unsigned i=0;i<3;i++) for (int side=-1;side<=1;side+=2)
        for (int e=-160;e<=160;e++) {
            const float t=centers[i]+side*dt+(float)e*0x1p-25f;
            const float a=original_shape_morph(0,0.25f,t,dt);
            const unsigned before=cold_leaf_calls;
            const float b=cold_leaf_shape_morph(0,0.25f,t,dt);
            assert(memcmp(&a,&b,sizeof(a))==0);
            skipped+=(cold_leaf_calls==before);
        }
    }
    assert(skipped>10000);
    printf("493056 exact K0 edge-neighborhood outputs; %u bypasses\\n",skipped);
''')
    (p/'host-check.c').write_text(h)
    subprocess.run(['cc','-std=c11','-O2','-fno-fast-math','-ffp-contract=off','-fsanitize=undefined','host-check.c','-lm','-o','host-check'],cwd=p,check=True)
    subprocess.run([str(p/'host-check')],cwd=p,check=True)
