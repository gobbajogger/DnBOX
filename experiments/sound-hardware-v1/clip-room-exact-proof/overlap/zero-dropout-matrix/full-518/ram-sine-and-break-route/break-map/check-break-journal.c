#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "firmware/src/dsp/breaks_peer_journal.h"
#include "firmware/src/dsp/busfx.h"

static uint32_t rng = 31;
static uint32_t next(void) {rng ^= rng<<13; rng ^= rng>>17; rng ^= rng<<5; return rng;}
typedef struct {unsigned count; unsigned values[32];} event_t;
static event_t evt;
static void accepted(void *unused,int slice,int bank,unsigned generation)
{
    (void)unused;
    assert(evt.count<32);
    evt.values[evt.count++]=(unsigned)slice | ((unsigned)bank<<8) | (generation<<16);
}
typedef struct {
    busfx_t filt;
    busfx_stut_hub_t hub;
    float pcm[256];
} mix_t;

static void render(breaks_t *b,mix_t *m,unsigned n,unsigned k)
{
    int silent=breaks_silent(b);
    breaks_render(b,m->pcm,(int)n);
    int hold=k%4!=0;
    if(!silent && (hold||busfx_settling(&m->filt)))
        busfx_apply(&m->filt,&m->hub,12,m->pcm,0,0,0,1,n,92,hold,BFX_STUT,n,n,113,(uint32_t)(k*247));
}
int main(void)
{
    static uint8_t a[23512],alt[11070]; static breaks_t player, pre, expected;
    for (unsigned j=0;j<sizeof a;++j) a[j]=(uint8_t)next();
    for (unsigned j=0;j<sizeof alt;++j) alt[j]=(uint8_t)next();
    breaks_init(&player);
    brk_loop_t b0={.adpcm=a,.nsamples=sizeof a*2,.rate=44100,.bars=1};
    brk_loop_t b1={.adpcm=alt,.nsamples=sizeof alt*2,.rate=22050,.bars=2};
    breaks_set_loop(&player,0,&b0);breaks_set_loop(&player,1,&b1);
    player.accepted=accepted;
    breaks_set(&player,BRK_LEVEL,112); breaks_set(&player,BRK_COMPLEX,100);
    breaks_set(&player,BRK_BCHANCE,100); breaks_set(&player,BRK_R2,127);
    breaks_set(&player,BRK_R3,92); breaks_set(&player,BRK_R4,53); breaks_set(&player,BRK_R8,63);
    mix_t before={0}; busfx_init(&before.filt);
    unsigned callbacks=0, frames=0, paths[4]={0};
    for (unsigned k=0;k<10000;++k) {
        if (k%10==0) {
            if (k%80==0) breaks_pin(&player,(int)(k/10%32));
            breaks_step(&player,k/10%16,k/160,5500.5f,k%170!=0);
        }
        if (k%13==0) breaks_live(&player,9,!((k/13)%2));
        if (k%23==0) breaks_live(&player,10,!((k/23)%2));
        if (k%51==0) breaks_slice_hold(&player,(int)(k/51%32),!((k/51)%2));
        if(k%5==2) {
            for(int i=0;i<32;++i) breaks_slice_hold(&player,i,0);
            breaks_sync_input(&player);
            player.step_on=1; player.trig_left=1; // exact intra-span accepted clock hit
        }
        evt.count = 1; evt.values[0] = 0xF00; // preexisting descriptor persists
        const event_t old_evt=evt;
        const unsigned n=1+next()%256, kind=k%4;
        assert(breaks_peer_admissible(&player));
        memcpy(&pre,&player,sizeof pre);
        mix_t ref=before; render(&player,&ref,n,k);
        memcpy(&expected,&player,sizeof expected);
        const event_t ref_evt = evt;
        callbacks += ref_evt.count - old_evt.count;
        memcpy(&player,&pre,sizeof player);
        evt=old_evt;
        mix_t actual=before;
        breaks_peer_journal_t j;
        breaks_peer_save(&j,&player);
        if(kind==1) {
            // partial decoder writes then worker stops before shaping
            breaks_render(&player,actual.pcm,(int)(next()%n+1));
        } else if(kind==2 || kind==3) {
            render(&player,&actual,n,k); // complete render, terminal completion never published
        }
        if(kind!=3) {
#ifndef NEGATIVE
            breaks_peer_restore(&j,&player);
            actual.filt=before.filt;
            memcpy(actual.hub.ring[12],before.hub.ring[12],sizeof actual.hub.ring[12]);
            actual.hub.ring_w[12]=before.hub.ring_w[12];
            evt.count=old_evt.count;
#endif
            render(&player,&actual,n,k);
        }
        assert(!memcmp(&player,&expected,sizeof expected));
        assert(!memcmp(actual.pcm,ref.pcm,n*sizeof *ref.pcm));
        assert(!memcmp(&actual.filt,&ref.filt,sizeof ref.filt));
        assert(!memcmp(&actual.hub,&ref.hub,sizeof ref.hub));
        assert(evt.count==ref_evt.count);
        assert(!memcmp(evt.values,ref_evt.values,evt.count*sizeof *evt.values));
        before=actual; ++paths[kind]; frames+=n;
    }
    breaks_live(&player,8,1); assert(!breaks_peer_admissible(&player));
    breaks_live(&player,8,0); player.v[0].on=player.v[0].rev=1;
    assert(!breaks_peer_admissible(&player));
    player.v[0].rev=0; player.restart=1;
    assert(!breaks_peer_admissible(&player));
    assert(callbacks > 1000);
    printf("PASS forward rollback %u frames, %u real descriptors, %u denied launch, %u partial render, %u lost terminal before publication, %u success (journal %zu B host)\n", frames,callbacks,paths[0],paths[1],paths[2],paths[3],sizeof(breaks_peer_journal_t));
}
