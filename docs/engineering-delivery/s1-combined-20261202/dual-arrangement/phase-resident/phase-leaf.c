/* Air-gapped leaf experiment: generic oscillator pair, phase-resident tile.
 * No sequencer, live external state, synth parameter, or scheduling change. */
#include "dsp/s1c/s1c.c"
typedef unsigned tile_n;
__attribute__((noinline)) void phase_tile_ref(const s1c *s, s1c_voice *v, int bl, float *out, tile_n n)
{
    for (tile_n i=0; i<n; ++i) out[i] = osc_pair(s, v, bl);
}
__attribute__((noinline)) void phase_tile_local(const s1c *s, s1c_voice *v, int bl, float *out, tile_n n)
{
    uint32_t p0=v->ph[0], p1=v->ph[1];
    const uint32_t step0=v->osc_step[0], step1=v->osc_step[1];
    const float dt0=v->osc_dt[0], dt1=v->osc_dt[1];
    const int k0=s->prepared_voice.osc_kind[0], k1=s->prepared_voice.osc_kind[1];
    const float f0=s->prepared_voice.osc_frac[0], f1=s->prepared_voice.osc_frac[1];
    const float a=v->vamp,l=P(VOL1),r=P(VOL2),bal=v->kbal,opp=1.0f - bal;
    for (tile_n i=0; i<n; ++i) {
        const float y0=morph_decoded(&p0,dt0,k0,f0,bl,step0)*a*l;
        const float y1=morph_decoded(&p1,dt1,k1,f1,bl,step1)*a*r;
        out[i]=fm_mac_add(opp*y0,bal,y1);
    }
    v->ph[0]=p0; v->ph[1]=p1;
}
/* Separate sides share the same native morpher, keeping just one phase,
 * one dt and one morph shape live in the hot loop. The two oscillator
 * histories are independent in a tick-free span. */
__attribute__((noinline)) static uint32_t phase_tile_side(uint32_t phase, uint32_t step,
    float dt, int shape, float fraction, int bl, float vamp, float vol, float *out, tile_n n)
{
    for (tile_n i=0; i<n; ++i)
        out[i]=morph_decoded(&phase,dt,shape,fraction,bl,step)*vamp*vol;
    return phase;
}
__attribute__((noinline)) void phase_tile_separate(const s1c *s, s1c_voice *v, int bl, float *out, tile_n n)
{
    if(n>7) {phase_tile_ref(s,v,bl,out,n);return;}
    float lhs[7];
    v->ph[0]=phase_tile_side(v->ph[0],v->osc_step[0],v->osc_dt[0],
      s->prepared_voice.osc_kind[0],s->prepared_voice.osc_frac[0],bl,v->vamp,P(VOL1),lhs,n);
    v->ph[1]=phase_tile_side(v->ph[1],v->osc_step[1],v->osc_dt[1],
      s->prepared_voice.osc_kind[1],s->prepared_voice.osc_frac[1],bl,v->vamp,P(VOL2),out,n);
    const float bal=v->kbal,opp=1.0f-bal;
    for (tile_n i=0;i<n;++i) out[i]=fm_mac_add(opp*lhs[i],bal,out[i]);
}
#ifdef X0X_HOST
#include <assert.h>
#include <stdio.h>
static uint32_t x=4297745u;
static uint32_t roll(void) {x^=x<<13; x^=x>>17; x^=x<<5; return x;}
static float val(void) { return (float)(roll()>>8)*0x1p-24f; }
int main(void)
{
    static s1c holder;
    s1c *s=&holder;
    unsigned cases=0, pairs=0;
    for(unsigned k=0; k<1000000; ++k) {
        s1c_voice a={0}, b, c;
        for(unsigned j=0; j<2; ++j){
            unsigned phase=roll();
            if(k&1) phase=(phase&0x1ffu)-256+(1u<<(29+((k+j)%3)));
            a.ph[j]=phase;
            a.osc_dt[j]=(k&4) ? val()*0.5f : val()*0.0625f;
            a.osc_step[j]=ph_inc_bounded(a.osc_dt[j]);
            s->prepared_voice.osc_kind[j]=roll()%3;
            s->prepared_voice.osc_frac[j]=(k&8) ? val() : (k&16) ? 0.f : 1.f;
        }
        a.vamp=val();a.kbal=val();
        s->c[s1c_smap[VOL1]]=val();s->c[s1c_smap[VOL2]]=val();
        memcpy(&b,&a,sizeof b); memcpy(&c,&a,sizeof c);
        const unsigned n=1+(roll()%7);
        const unsigned blep=(k&32)!=0;
        float t0[7],t1[7],t2[7];
        phase_tile_ref(s,&a,blep,t0,n);phase_tile_local(s,&b,blep,t1,n);
        phase_tile_separate(s,&c,blep,t2,n);
        assert(memcmp(t0,t2,n*sizeof(float))==0);
        assert(memcmp(&a,&c,sizeof a)==0);
        assert(memcmp(t0,t1,n*sizeof(float))==0);
        assert(memcmp(&a,&b,sizeof a)==0);
        pairs+=n; ++cases;
    }
    printf("%u exact phase tiles, %u stereo-oscillator terms and complete voice states\n",cases,pairs);
}
#endif
