#include "phase-leaf.c"
#include "probe.h"
typedef void (*tile_fn)(const s1c *,s1c_voice *,int,float *,tile_n);
static s1c s;
static s1c_voice voice;
static float out[7];
__attribute__((noinline)) void probe_boundary(void){ __asm__ volatile("" ::: "memory"); }
static void p_tile(tile_fn run, unsigned kind)
{
    uint32_t digest=0x9e3779b9u;
    probe_boundary();
    for (unsigned j=0;j<256;++j) {
        unsigned note=j%6;
        voice.ph[0]=j*0x0456789u+note*0x2789acdu;
        voice.ph[1]=j*0x088b47bu+note*0x21abdfu;
        voice.osc_dt[0]=0.003f + (float)note*0.0007f;
        voice.osc_dt[1]=0.006f + (float)note*0.0017f;
        voice.osc_step[0]=ph_inc_bounded(voice.osc_dt[0]);
        voice.osc_step[1]=ph_inc_bounded(voice.osc_dt[1]);
        run(&s,&voice,1,out,7);
        for(unsigned i=0;i<7;++i){union {float f;uint32_t u;} v={.f=out[i]}; digest=(digest ^ v.u)*0x1000193u;}
        digest=(digest ^ voice.ph[0])*0x1000193u;
        digest=(digest ^ voice.ph[1])*0x1000193u;
    }
    probe_boundary();
    RESULTS[51+kind]=digest;
}
int main(void)
{
    s.c[s1c_smap[VOL1]]=0.875f;
    s.c[s1c_smap[VOL2]]=0.365f;
    voice.vamp=0.74f;voice.kbal=0.38f;
    /* The #867-style two kind-0 morphs, then #900-style kind-0/kind-1 blend. */
    for (unsigned layout=0;layout<2;++layout){
        s.prepared_voice.osc_kind[0]=0;
        s.prepared_voice.osc_kind[1]=layout;
        s.prepared_voice.osc_frac[0]=layout ? 0.5979f : 0.2185f;
        s.prepared_voice.osc_frac[1]=layout ? 0.3693f : 0.9571f;
        p_tile(phase_tile_ref,3*layout);
        p_tile(phase_tile_local,3*layout+1);
        p_tile(phase_tile_separate,3*layout+2);
        p_check(RESULTS[51+3*layout], RESULTS[52+3*layout]);
        p_check(RESULTS[51+3*layout], RESULTS[53+3*layout]);
    }
    p_done();
    return 0;
}
