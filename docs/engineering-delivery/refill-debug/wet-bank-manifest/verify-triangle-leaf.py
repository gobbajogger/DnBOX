from pathlib import Path
from tempfile import TemporaryDirectory
import re,subprocess,sys
def fragment(path,label):
 s=Path(path).read_text()
 s=s[s.index('static inline __attribute__((always_inline)) float blep('):s.index('static inline __attribute__((always_inline)) float morph_body(')]
 for n in ('shape','shape_morph','shape_morph_plain','morph_decode','morph_decoded','blep','intedge_quiet','s1c_intedge_ticks'):
  s=re.sub(r'\b'+n+r'\b',label+'_'+n,s)
 sig='float '+label+'_shape_morph(int k, float f, float t, float dt)\n#endif\n{'
 assert s.count(sig)==1
 return f'static unsigned {label}_calls;\n'+s.replace(sig,sig+f'\n    ++{label}_calls;')
pre=r"""
#include <stdint.h>
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#define Q32 4294967296.0f
#define X0X_COLD
#define X0X_HOST 1
#define S1_GENERIC_CODE(x)
#define FM1_XIP_ENTRY(x) (x)
#define DNBOX_DIAG_S1_INTEDGE 1
#define DNBOX_DIAG_S1_K2_ANALYTICAL_NEAREST 1
#define DNBOX_DIAG_S1_PURE_TRIANGLE_INLINE 1
"""
main=r"""
int main(void) {
    uint32_t a=UINT32_C(0x30000000),b=a;
    float x=original_morph_decoded(&a,0.005f,0,0.0f,1,21474836u);
    float y=candidate_morph_decoded(&b,0.005f,0,0.0f,1,21474836u);
    assert(x==-0.25f && x==y && a==b && original_calls==1);
    assert(candidate_calls==0 && "band-limited pure triangle must not enter the cold waveform helper");
    uint32_t z=1u; unsigned attempts=0;
    const float fractions[]={0.0f,-0.0f,-1.0f,NAN,0x1p-26f,0.25f,1.0f};
    for (unsigned i=0;i<500000u;i++){
        z=z*1664525u+1013904223u;
        uint32_t phase=z;
        if (i%3==0) phase=(i%2 ? UINT32_C(0x80000000) : 0u)+(i%193u)-96u;
        z=z*1664525u+1013904223u;
        uint32_t step=z>>4;
        float dt=(float)step/Q32;
        for(int k=0;k<3;k++) for(unsigned j=0;j<sizeof(fractions)/sizeof(fractions[0]);j++)
        for(int bl=0;bl<2;bl++){
            a=phase;b=phase;
            const unsigned cold=candidate_calls;
            x=original_morph_decoded(&a,dt,k,fractions[j],bl,step);
            y=candidate_morph_decoded(&b,dt,k,fractions[j],bl,step);
            assert(memcmp(&x,&y,sizeof(x))==0 && a==b && a==phase+step);
            if(k==0&&!(fractions[j]>0)&&bl) assert(candidate_calls==cold);
            attempts++;
        }
    }
    printf("%u bit-identical oscillator outputs and phase updates\n",attempts);
}
"""
with TemporaryDirectory() as d:
 p=Path(d)
 c=p/'main.c';c.write_text(pre+fragment(sys.argv[1],'original')+fragment(sys.argv[2],'candidate')+main)
 subprocess.run(['cc','-O2','-std=c11','-fno-fast-math','-ffp-contract=off','-fsanitize=undefined',str(c),'-lm','-o',str(p/'case')],check=True)
 r=subprocess.run([str(p/'case')]);sys.exit(99 if r.returncode<0 else r.returncode)
