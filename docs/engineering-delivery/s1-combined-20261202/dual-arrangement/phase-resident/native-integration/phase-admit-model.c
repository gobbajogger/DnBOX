/* Test the narrow scheduling contract separately from real DSP integration. */
#define main leaf_math_main
#include "phase-leaf.c"
#undef main

static unsigned admit(unsigned left,unsigned kc,unsigned stable,unsigned lease)
{
    if (!stable || lease || kc<4 || left<4) return 1;
    const unsigned count=left<kc?left:kc;
    return count>7?7:count;
}
static void control_tick(s1c_voice *v,unsigned when)
{
    v->osc_dt[0]=(float)(34u+(when%127))*0x1p-15f;
    v->osc_dt[1]=(float)(41u+(when%181))*0x1p-14f;
    for(unsigned i=0;i<2;i++) v->osc_step[i]=ph_inc_bounded(v->osc_dt[i]);
    v->kbal=(float)(when%2048) * 0x1p-11f;
    v->kc=8;
}
/* All parameter, MIDI and ownership boundaries are outer spans. Fallback
 * within spans never observes advanced phase belonging to a different tile. */
int main(void)
{
    static s1c s;
    unsigned terms=0,tiled=0,tiles=0;
    for(unsigned trial=0;trial<25000;trial++){
        s1c_voice a={0},b={0};
        a.kc=(int)(roll()%8)+1;
        a.vamp=val();a.kbal=val();
        a.ph[0]=roll();a.ph[1]=roll();
        a.osc_dt[0]=val()*0.06f;a.osc_dt[1]=val()*0.06f;
        a.osc_step[0]=ph_inc_bounded(a.osc_dt[0]);a.osc_step[1]=ph_inc_bounded(a.osc_dt[1]);
        b=a;
        unsigned spans=1+roll()%17;
        for(unsigned span=0;span<spans;span++) {
            unsigned n=1+roll()%47,stable=roll()%4!=0,lease=roll()%5==0;
            const unsigned blep=roll()%2;
            s.c[s1c_smap[VOL1]]=val(); s.c[s1c_smap[VOL2]]=val();
            s.prepared_voice.osc_frac[0]=val();s.prepared_voice.osc_frac[1]=val();
            s.prepared_voice.osc_kind[0]=roll()%3;s.prepared_voice.osc_kind[1]=roll()%3;
            if ((roll()&7)==0) {
                a.ph[0]=b.ph[0]=roll(); a.ph[1]=b.ph[1]=roll();
                a.vamp=b.vamp=val();a.kc=b.kc=1;  /* note or modelled ARP restart */
            }
            float buf[7];
            unsigned at=0,len=0;
            for(unsigned f=0;f<n;f++){
                if(!stable) {
                    s.c[s1c_smap[VOL1]]=(float)(1+f)*0.019f;
                    s.prepared_voice.osc_frac[1]=(float)(trial & 31)*0.0125f + 0.0001f*f;
                }
                if(--a.kc==0) control_tick(&a,f+trial+span);
                if(--b.kc==0){assert(at==len);control_tick(&b,f+trial+span);}
                assert(a.kc==b.kc);
                float x=osc_pair(&s,&a,blep), y;
                if(at==len){
                    len=admit(n-f,(unsigned)b.kc,stable,lease);
                    at=0;
                    if(len==1) buf[0]=osc_pair(&s,&b,blep);
                    else {phase_tile_separate(&s,&b,blep,buf,len);tiles++;tiled+=len;}
                }
                y=buf[at++];
                assert(!memcmp(&x,&y,sizeof x));
                if(at==len) assert(!memcmp(&a,&b,sizeof a));
                terms++;
            }
            assert(at==len);
            assert(!memcmp(&a,&b,sizeof a));
         }
    }
    assert(terms>1000000 && tiled>1000000);
    printf("%u exact ordered terms, %u prefetched terms in %u tiles; modelled KR, controls, lease and ARP fallback\n",terms,tiled,tiles);
}
