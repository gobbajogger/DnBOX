/* SPDX-License-Identifier: GPL-3.0-only */
/* Host stimulus, not a native timing result. Use the audited runtime setter. */
#include <assert.h>
#include <float.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "dsp/s1c/s1c_config.h"
#include "dsp/s1c/s1c.c"
#include "dsp/s1c/s1c_front.h"
#include "app/s1c_part.h"

int plat_cpu2_run(void (*fn)(uint32_t), uint32_t arg) {(void)fn;(void)arg;return 0;}
int plat_cpu2_wait(void) {return 0;}
int plat_cpu2_busy(void) {return 0;}
void plat_cpu2_sync(void) {}
uint32_t plat_ticks24(void) {return 0;}

enum { PARAMS=150, RATE=44100, BLOCK=256, SWEEP=36, DENSE=56, DUR=60 };
static s1_dry_part part;
static _Alignas(8) uint8_t arena[S1C_ARENA_BYTES];
static uint16_t spare[S1C_DLY_WORDS];
static uint8_t pack[100000];
static unsigned varying[PARAMS], touched[PARAMS], targets_changed[PARAMS];
static const int key[6]={48,52,55,59,62,65};

static void set_checked(unsigned id, float v)
{
    assert(s1c_front_set(&part.e,id,v));
    ++touched[id];
}
static void six(int on)
{
    for (unsigned i=0;i<6;++i)
        if (on) s1c_start(&part.e,key[i],87+(int)i);
        else s1c_stop(&part.e,key[i]);
}
static unsigned rendered_voices(void)
{
    unsigned n=0;
    for (unsigned i=0;i<S1C_VOICES;++i) n+=part.e.v[i].stage!=0;
    return n;
}
static void sweep(unsigned block)
{
    /* Distribute edits over render blocks. Every mutable editor target
     * visits both endpoints plus 15 interior values. The retired ID
     * stores a derived pitch factor and is deliberately not written. */
    unsigned slot=block%10u, step=(block/10u)%32u;
    if (step>16u) step=32u-step;
    for (unsigned id=slot;id<PARAMS;id+=10u) {
        if (!varying[id]) continue;
        const float lo=s1c_front_clamp(id,-FLT_MAX), hi=s1c_front_clamp(id,FLT_MAX);
        const float before=part.e.t[id];
        const float value=step==16u?hi:lo+(hi-lo)*(float)step/16.0f;
        set_checked(id,value);
        targets_changed[id]+=before!=part.e.t[id];
    }
}
static unsigned setup_dense(unsigned variant)
{
    /* Pairwise stress anchors, not a claim that value=max implies CPU=max.
     * Sustain six voices while wet/noise/FM/widen/phaser and all filter /
     * BLE combinations coexist. Switch at each two-second plateau. */
    set_checked(MONO,0); set_checked(ARPON,0); set_checked(TSYNC,0);
    set_checked(MVOL,0.55f); set_checked(VOL1,0.6f); set_checked(VOL2,0.6f);
    set_checked(BAL,0.5f); set_checked(AA,0.005f); set_checked(AS,0.8f);
    set_checked(AR,1.8f); set_checked(FA,0.01f); set_checked(FS,0.8f);
    set_checked(CUT,6000); set_checked(RES,0.7f); set_checked(KTRK,0.7f);
    set_checked(FMIX,0.55f); set_checked(FMV,0.6f); set_checked(FMA,0.6f);
    set_checked(NOISEV,0.25f); set_checked(SUBV,0.55f);
    set_checked(RVON,1); set_checked(RVMIX,0.65f); set_checked(LRVMIX,variant%4u);
    set_checked(DLON,1); set_checked(DLMIX,0.45f); set_checked(DLFB,0.65f);
    set_checked(DLT,(variant&1u)?0.375f:0.75f);
    set_checked(PHMIX,0.45f); set_checked(PHRATE,0.9f);
    set_checked(WIDEN,0.4f); set_checked(PANA,0.25f);
    set_checked(FTYPE,(float)(variant%3u)); set_checked(BLE,(variant&1u)?1:0);
    set_checked(I1,((variant+1u)%3u)*0.33333334f+0.12f);
    set_checked(I2,((variant+2u)%3u)*0.33333334f+0.18f);
    set_checked(SUBSQ,variant&1u); set_checked(LPITCH,(variant&1u)?2:0);
    const unsigned filter=(unsigned)part.e.t[FTYPE];
    const unsigned ble=part.e.t[BLE]>0.0f;
    assert(filter==variant%3u && ble==(variant&1u) && part.e.t[MONO]==0.0f);
    return filter*2u+ble;
}
/* Directed host unit scenario: initialize the smoother exactly at the
 * accepted control targets to exercise the prepared admission boundary.
 * This is separate from the continuous stress preset. */
static void directed_prepared(void)
{
#if DNBOX_DIAG_STEADY_VOICE && DNBOX_DIAG_LOWCUT_KERNEL
    assert(s1_part_program(&part,826));
    part.e.port_c2=0.0f;
    const struct { unsigned id; float value; } edits[]={
        {MONO,0},{ARPON,0},{FTYPE,0},{BLE,0},{SUBSQ,0},{FMV,0.25f},{NOISEV,0.25f},
        {LPITCH,1},{LFM,3},{LCUT,3},{LDET,0},{LMIX,0},{LRES,0},{LFENV,0},{LNOISE,0},
        {LDEC,0},{KTRK,0},{I1,0.875f},{I2,0.875f},{FMIX,1},{CUT,1000},{RES,0.1f},
        {L1I,1},{L2I,0},{L1A,0.2f},{L1R,1},{L2A,0.1f},{L2R,1},{FENV,0.1f}
    };
    for (unsigned i=0;i<sizeof edits/sizeof edits[0];++i)
        set_checked(edits[i].id,edits[i].value);
    for (unsigned j=0;j<sizeof s1c_smid/sizeof s1c_smid[0];++j)
        part.e.c[j]=part.e.t[s1c_smid[j]];
    float l[BLOCK],r[BLOCK];
    six(1);
    unsigned on=0;
    for (unsigned i=0;i<40;++i) {
        s1_part_render(&part,l,r,BLOCK);
        on+=part.e.prepared_voice.active==2 && rendered_voices()==6u;
        for (unsigned n=0;n<BLOCK;++n) assert(isfinite(l[n]) && isfinite(r[n]));
    }
    assert(on>0);
    set_checked(BLE,1);
    s1_part_render(&part,l,r,BLOCK);
    assert(!part.e.prepared_voice.active && rendered_voices()==6u);
    for (unsigned n=0;n<BLOCK;++n) assert(isfinite(l[n]) && isfinite(r[n]));
    printf("directed_prepared_dense_blocks=%u directed_ble_fallback=1\n",on);
#else
    fputs("prepared lowcut path not built\n",stderr);
    exit(2);
#endif
}

int main(int argc,char **argv)
{
    if (argc!=2) return 2;
    FILE *f=fopen(argv[1],"rb"); assert(f);
    size_t bytes=fread(pack,1,sizeof pack,f);
    assert(feof(f) && !ferror(f)); fclose(f);
    assert(s1_part_set_pack(pack,bytes)==906);
    s1_part_init(&part);
    s1_part_bind_delay_spare(&part,spare);
    s1_part_bind(&part,arena);
    if (getenv("S1_DIRECTED_PREPARED")) { directed_prepared(); return 0; }
    assert(s1_part_program(&part,826));
    for (unsigned i=0;i<PARAMS;++i)
        varying[i]=i!=PITCH_SCALE && s1c_front_clamp(i,-FLT_MAX)<s1c_front_clamp(i,FLT_MAX);
    float l[BLOCK],r[BLOCK];
    unsigned frames=0,block=0,phase=0,dense_mask=0,peak_voices=0,fully_dense_blocks=0;
    double energy=0;
    six(1);
    while (frames<RATE*DUR) {
        unsigned seconds=frames/RATE;
        if (seconds<SWEEP) {
            if (!(block%43u)) { six(0); six(1); }
            sweep(block);
        } else if (seconds<DENSE) {
            unsigned plateau=(seconds-SWEEP)/2u+1u;
            if (plateau!=phase) {
                if (!phase) { s1c_damper(&part.e,0); six(0); }
                phase=plateau;
                dense_mask|=1u<<setup_dense(phase-1u);
                if (phase==1) six(1);
            }
        } else if (phase!=100u) {
            phase=100u; six(0);
        }
        unsigned n=RATE*DUR-frames; if(n>BLOCK)n=BLOCK;
        s1_part_render(&part,l,r,n);
        unsigned voices=rendered_voices();
        if (voices>peak_voices) peak_voices=voices;
        if (seconds>=SWEEP && seconds<DENSE && voices==6u) ++fully_dense_blocks;
        for(unsigned i=0;i<n;++i) {
            assert(isfinite(l[i]) && isfinite(r[i]));
            energy+=(double)l[i]*l[i]+(double)r[i]*r[i];
        }
        frames+=n; ++block;
    }
    unsigned count=0,visited=0,unchanged=0;
    for (unsigned i=0;i<PARAMS;++i) if(varying[i]) {
        ++count; visited+=touched[i]!=0;
        if (!targets_changed[i]) { ++unchanged; printf("unchanged_target=%u\n",i); }
    }
    assert(visited==count && dense_mask==63 && fully_dense_blocks>0 && energy>0);
    printf("frames=%u varying_targets=%u visited=%u unchanged_readback=%u dense_filter_ble_mask=0x%x peak_voices=%u six_voice_dense_blocks=%u nonfinite=0\n",
           frames,count,visited,unchanged,dense_mask,peak_voices,fully_dense_blocks);
}
