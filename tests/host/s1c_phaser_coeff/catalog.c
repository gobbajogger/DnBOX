#define _XOPEN_SOURCE 700
/* SPDX-License-Identifier: GPL-3.0-only */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "app/s1c_part.h"
#include "dsp/synthone/sequencer/S1Sequencer.h"
extern void candidate_s1u_sine_prepare(void);
extern void candidate_s1c_render(s1c *,float *,float *,unsigned);
#if S1C_VOICE_WORKER
extern uint8_t candidate_s1c_worker_allowed;
extern volatile unsigned s1c_worker_stats[3],candidate_s1c_worker_stats[3];
static unsigned fail_job, late_n, late_calls;
static void (*late_job)(uint32_t);
#include <ucontext.h>
static ucontext_t foreground, worker;
static _Alignas(16) unsigned char worker_stack[128 * 1024];
static void (*active_job)(uint32_t);
static uint32_t active_frames;
static int running, pending;
static void worker_main(void)
{
    running=1;
    active_job(active_frames);
    running=pending=0;
}
int plat_cpu2_run(void (*job)(uint32_t), uint32_t n)
{
    assert(!pending);
    if (fail_job) {late_job=job;late_n=n;return 1;}
    active_job=job;active_frames=n;pending=1;
    assert(!getcontext(&worker));
    worker.uc_stack.ss_sp=worker_stack;worker.uc_stack.ss_size=sizeof worker_stack;
    worker.uc_link=&foreground;makecontext(&worker,worker_main,0);
    assert(!swapcontext(&foreground,&worker));
    return 1;
}
int plat_cpu2_busy(void){return pending;}
void plat_cpu2_sync(void)
{
    if (running) {
        running=0;assert(!swapcontext(&worker,&foreground));running=1;
    } else if (pending) {
        assert(!swapcontext(&foreground,&worker));
    }
}
int plat_cpu2_wait(void)
{
    if (fail_job) return -1;
    while (pending) plat_cpu2_sync();
    return 0;
}
uint32_t plat_ticks24(void){return 0;}
#endif
static s1_dry_part part, before, expected;
_Alignas(16) static uint8_t arena[S1C_ARENA_BYTES], before_arena[S1C_ARENA_BYTES], expected_arena[S1C_ARENA_BYTES];
static float ref[2][512], got[2][512];
static unsigned frames,spans,eligible,moving,mono,route,negativezero,nonzero;
static const unsigned LPITCH=57,LDET=55,SEMI1=3,DETM=31,MONO=20;
static const unsigned smooth[46]={0,1,2,5,6,7,10,11,12,14,16,17,18,19,21,22,23,24,25,26,27,28,29,30,31,32,34,35,36,37,38,39,40,41,42,43,44,46,116,117,118,119,121,143,144,149};
static unsigned bits(float x){unsigned u;memcpy(&u,&x,4);return u;}
static void check(unsigned n){
    float c2=part.e.port_c2,c1=1.f-c2;
    int moves=0;
    for(unsigned k=0;k<46;k++)
        moves|=bits(part.e.c[k])!=bits(c1*part.e.t[smooth[k]]+c2*part.e.c[k]);
    moving+=moves;mono+=part.e.t[MONO]>0.f;
    route+=part.e.t[LDET]!=0.f||part.e.t[LPITCH]!=0.f;
    negativezero+=bits(part.e.t[LDET])==0x80000000u;
    if(!moves && part.e.t[MONO]==0.f && part.e.t[LDET]==0.f && part.e.t[LPITCH]==0.f && n>8){
        for(unsigned v=0;v<S1C_VOICES;v++)if(part.e.v[v].stage && part.e.v[v].root>=0)eligible++;
    }
    memcpy(&before,&part,sizeof part); memcpy(before_arena,arena,sizeof arena);
    s1c_render(&part.e,ref[0],ref[1],n);
#if S1C_VOICE_WORKER
    if(late_job){late_job(late_n);late_job=NULL;late_calls++;}
#endif
    memcpy(&expected,&part,sizeof part);memcpy(expected_arena,arena,sizeof arena);
    memcpy(&part,&before,sizeof part);memcpy(arena,before_arena,sizeof arena);
    candidate_s1c_render(&part.e,got[0],got[1],n);
#if S1C_VOICE_WORKER
    if(late_job){late_job(late_n);late_job=NULL;late_calls++;}
#endif
    if(memcmp(ref[0],got[0],4*n)||memcmp(ref[1],got[1],4*n)||memcmp(&expected,&part,sizeof part)||memcmp(arena,expected_arena,sizeof arena)){
        fprintf(stderr,"span %u, %u frames mismatch\n",spans,n);exit(1);
    }
    for(unsigned i=0;i<n;i++)if(got[0][i]!=0.f || got[1][i]!=0.f)nonzero++;
    frames+=n;spans++;
}
static unsigned arp_ons, arp_offs;
static void arp_on(void *ctx, int key, int vel) {
    s1_part_note(ctx,key,vel); arp_ons++;
}
static void arp_off(void *ctx, int key) {
    s1_part_note(ctx,key,0); arp_offs++;
}
static void shared_arp(unsigned program, int sequence) {
    assert(s1_part_program(&part,program));
    s1c_set(&part.e,MONO,0.f);
    S1Sequencer seq={0};
    S1SequencerParams param={.arpIsOn=1,.arpDirection=ArpeggiatorMode_UpDown,
        .arpOctave=1,.arpInterval=12,.arpTotalSteps=16,.sequencerNoteOn=65535,
        .arpBeatsPerSample=S1_SAMPLE_TICKS,.seqGate=80,.patternRange=12};
    const NoteNumber held[]={{96,110},{83,95},{71,86},{59,100},{50,96},{41,91}};
    param.arpIsSequencer = sequence;
    if (sequence) param.sequencerNoteOn = 0xdddd;
    unsigned prev_ons = arp_ons, prev_offs = arp_offs;
    S1Sequencer_init(&seq);
    S1Sequencer_setStep(&param,1378*S1_SAMPLE_TICKS);
    for(unsigned block=0;block<128;block++){
        unsigned start=0,nheld=block<120?6:0;
        for(unsigned i=0;i<256;i++){
            if(S1Sequencer_willFire(&seq,&param,nheld)){
                if(i>start)check(i-start);
                start=i;
            }
            S1Sequencer_process(&seq,&param,held,nheld,&part,arp_on,arp_off);
        }
        if(start<256)check(256-start);
    }
    assert(arp_ons-prev_ons >= 16 && arp_offs-prev_offs == arp_ons-prev_ons);
    printf("Shared %s program %u, %u note-ons and %u note-offs. ",sequence?"SEQ":"ARP",program,arp_ons-prev_ons,arp_offs-prev_offs);
}
enum envelope_case {
    EQUAL_DECAY, ATTACK_CROSSING, RELEASE_EDGE, CLEAR_WITH_HISTORY, FIRST_SLOT_RETIRED,
    AMP_Y, AMP_POLE, AMP_PREV, AMP_MODE, AMP_PAD,
    FILTER_Y, FILTER_POLE, FILTER_PREV, FILTER_MODE, FILTER_PAD, SIGNED_GATE
};

static void envelope_case(enum envelope_case test)
{
    assert(s1_part_program(&part, S1_PART_INIT));
    s1c_set(&part.e, MONO, 0.f);
    check(1);
    for (unsigned i = 0; i < S1C_VOICES; ++i)
        s1_part_note(&part, 45 + 3 * i, 76 + 5 * i);
    for (unsigned i = 0; i < S1C_VOICES; ++i) {
        s1c_voice *v = &part.e.v[i];
        assert(v->root >= 0 && v->stage == 1);
        v->ea = (s1c_env){.y=.375f, .a=.75f, .prev=1.f, .mode=S1U_E_DEC};
        v->ef = v->ea;
        v->gate = 1.f;
        v->kc = 1 + (int)i;
        if (test == ATTACK_CROSSING) {
            v->ea.y = v->ef.y = .989f;
            v->ea.a = v->ef.a = .5f;
            v->ea.mode = v->ef.mode = S1U_E_ATK;
        }
        if (test == RELEASE_EDGE) v->gate = 0.f;
        if (test == CLEAR_WITH_HISTORY || test == SIGNED_GATE) {
            v->gate = v->ea.prev = v->ef.prev = 0.f;
            v->ea.mode = v->ef.mode = S1U_E_CLEAR;
        }
        if (test == AMP_PREV) v->ea.mode = S1U_E_REL;
        if (test == FILTER_PREV) v->ef.mode = S1U_E_REL;
    }
    s1c_voice *v = &part.e.v[3];
    switch (test) {
    case AMP_Y: v->ea.y = .5f; break;
    case AMP_POLE: v->ea.a = .25f; break;
    case AMP_PREV: v->ea.prev = 0.f; break;
    case AMP_MODE: v->ea.mode = S1U_E_ATK; break;
    case AMP_PAD: v->ea.pad[1] = 173; break;
    case FILTER_Y: v->ef.y = .5f; break;
    case FILTER_POLE: v->ef.a = .25f; break;
    case FILTER_PREV: v->ef.prev = 0.f; break;
    case FILTER_MODE: v->ef.mode = S1U_E_ATK; break;
    case FILTER_PAD: v->ef.pad[2] = 173; break;
    case SIGNED_GATE: v->gate = -0.f; break;
    case FIRST_SLOT_RETIRED:
        part.e.v[0].stage = 2;
        part.e.v[0].amp = 0.f;
        break;
    default: break;
    }
    check(17);
    if (test == CLEAR_WITH_HISTORY)
        assert(v->amp == 0.f && v->fenv == 0.f && v->ea.y == .375f && v->ef.y == .375f);
    if (test == ATTACK_CROSSING) assert(v->ea.mode == S1U_E_DEC && v->ef.mode == S1U_E_DEC);
    if (test == RELEASE_EDGE) assert(v->ea.mode == S1U_E_REL && v->ef.mode == S1U_E_REL);
    if (test == FIRST_SLOT_RETIRED) assert(part.e.v[0].root == -1);
}

static void check_mix_crossing(void)
{
    assert(s1_part_program(&part,S1_PART_INIT));
    s1c_set(&part.e,MONO,0.f);
    s1c_set(&part.e,S1C_P_PHMIX,1.f);
    s1c_set(&part.e,S1C_P_PHMIX+1,2.f);
    part.e.port_c2=0.f;
    check(1);
    for (unsigned i=0;i<6;i++) s1_part_note(&part,45+i*3,96);
    check(32); /* Populate every ring slot on the worker path. */
    unsigned mix_index=0;
    while (mix_index<sizeof smooth/sizeof *smooth && smooth[mix_index]!=S1C_P_PHMIX)
        ++mix_index;
    assert(mix_index<sizeof smooth/sizeof *smooth && part.e.c[mix_index]==1.f);
    part.e.c[mix_index]=-1.f;
    part.e.port_c2=.5f;
    float phase=part.e.ph.ph;
    /* The first update is exactly zero; the next 15 are nonzero. */
    for(unsigned f=1;f<16;f++) {
        phase+=0.10472f*2.f/part.e.sr;
        if(phase>6.28318530718f)phase-=6.28318530718f;
    }
    check(16);
    assert(!memcmp(&phase,&part.e.ph.ph,sizeof phase));
}

int main(int argc,char **argv){
    assert(argc == 2);
    candidate_s1u_sine_prepare();
    unsigned char pack[262144]; FILE *fp=fopen(argv[1],"rb");assert(fp);
    const size_t bytes=fread(pack,1,sizeof pack,fp);fclose(fp);
    unsigned presets=s1_part_set_pack(pack,bytes);assert(presets > 1);
#if S1C_VOICE_WORKER
    s1c_worker_allowed=!getenv("PARENT_SERIAL");candidate_s1c_worker_allowed=1;
#endif
    const unsigned sizes[]={0,1,3,7,8,9,15,16,17,31,32,63,64,96,127,128,129,160,255,256,511,512};
    const unsigned keys[]={41,51,55,90,95,112};
    s1_part_init(&part);s1_part_bind(&part,arena);
    check_mix_crossing();
    for(int seq=0;seq<2;seq++) shared_arp(presets > 433 ? 308 : presets > 126 ? 126 : S1_PART_INIT,seq);
    for(unsigned mask=0; mask<4; mask++){
        assert(s1_part_program(&part,S1_PART_INIT));
        s1c_set(&part.e,MONO,0.f);
        check(1);
        for(unsigned k=0;k<6;k++)s1_part_note(&part,keys[k],85+k);
        /* Include both possible single suffix slots, and a stage-2 slot
         * that the ordinary block entry retire pass must discard. */
        for(unsigned j=0;j<2;j++){
            assert(part.e.v[4+j].root >= 0 && part.e.v[4+j].stage);
            if(!(mask & (1u<<j))){
                part.e.v[4+j].stage=2;
                part.e.v[4+j].amp=0.f;
            }
        }
        part.e.port_c2=.9f;
        s1c_set(&part.e,12,1.f);
        s1c_set(&part.e,53,2.f);
        check(64);
        s1c_set(&part.e,12,0.f);check(18);
        part.e.port_c2=.5f;
        /* Force an exact zero on the first step, then a nonzero draw. */
        part.e.c[8]=-1.f;s1c_set(&part.e,12,1.f);
        check(64);
        part.e.port_c2=0.f;s1c_set(&part.e,12,-0.f);check(32);
    }
    for(unsigned voices=0; voices<=6; voices+=voices?5:1){
        assert(s1_part_program(&part,S1_PART_INIT));
        s1c_set(&part.e,MONO,0.f);
        check(1);
        part.e.port_c2=0.f;
        enum {NOISE=12,CRUSH=34,PANA=35,PANF=36,RVON=37,RVMIX=40,DLON=41,DLFB=42,DLT=43,DLMIX=44,LTREM=59,PHMIX=116,PHRATE=117,PHFB=118,PHW=119,WIDEN=121};
        const unsigned ids[]={NOISE,CRUSH,PANA,PANF,RVON,RVMIX,DLON,DLFB,DLT,DLMIX,LTREM,PHMIX,PHRATE,PHFB,PHW,WIDEN};
        const float vals[]={.3f,4000.f,.8f,3.f,1.f,1.f,1.f,.6f,.025f,1.f,1.f,.85f,2.f,.75f,900.f,1.f};
        for(unsigned j=0;j<sizeof ids/sizeof *ids;j++)s1c_set(&part.e,ids[j],vals[j]);
        for(unsigned k=0;k<voices;k++)s1_part_note(&part,keys[k],85+k);
        unsigned live=0;
        for(unsigned j=0;j<S1C_VOICES;j++) live+=(part.e.v[j].root>=0 && part.e.v[j].stage);
        assert(live==voices);
        for(unsigned b=0;b<24;b++)check(254+b%3);
        for(unsigned k=0;k<voices;k++)s1_part_note(&part,keys[k],0);
        for(unsigned b=0;b<8;b++)check(256);
    }
    /* Exercise the private smoother list with every compact control in flight.
     * Follow the poly span with mono so the public glide history is observed. */
    assert(s1_part_program(&part, S1_PART_INIT));
    s1c_set(&part.e, MONO, 0.f);
    check(1);  /* Apply the mode reset before allocating the voices. */
    for (unsigned k = 0; k < 6; ++k) {
        s1_part_note(&part, keys[k], 80 + k);
        part.e.v[k].kc = (int)k + 1;
    }
    for (unsigned k = 0; k < S1C_VOICES; ++k)
        assert(part.e.v[k].root >= 0 && part.e.v[k].stage == 1 && part.e.v[k].gate == 1.f);
    part.e.port_c2 = .995f;
    for (unsigned k = 0; k < 46; ++k) {
        float target = part.e.t[smooth[k]];
        part.e.c[k] = target == 0.f ? .001f : .875f * target;
        assert(bits(part.e.c[k]) != bits((1.f - part.e.port_c2) * target +
                                        part.e.port_c2 * part.e.c[k]));
    }
    check(256);
    s1c_set(&part.e, MONO, 1.f);
    check(1);  /* Apply the mode reset before starting the mono note. */
    s1_part_note(&part, 76, 88);
    check(127);
    assert(part.e.v[0].root == 76 && part.e.v[0].stage == 1 && part.e.v[0].amp > 0.f);
    for (unsigned k = 1; k < S1C_VOICES; ++k)
        assert(part.e.v[k].root == -1 && part.e.v[k].stage == 0);
    for (int test = EQUAL_DECAY; test <= SIGNED_GATE; ++test) envelope_case(test);
    for(unsigned p=0;p<=presets;p++){
#if S1C_VOICE_WORKER
        fail_job = (p>=presets-1);
        if (p == presets-1) envelope_case(ATTACK_CROSSING);
#endif
        assert(s1_part_program(&part,p==presets?S1_PART_INIT:p));
        for(unsigned k=0;k<6;k++)s1_part_note(&part,keys[k],75+7*k);
        for(unsigned b=0;b<28;b++){
            if(b==2){s1c_set(&part.e,LPITCH,0.f);s1c_set(&part.e,LDET,-0.f);s1c_set(&part.e,MONO,0.f);}
            if(b==3){part.e.port_c2=0.f;}
            if(b==5){s1c_set(&part.e,SEMI1,-7.f);s1_part_note(&part,127,100);}
            if(b==7){s1c_set(&part.e,LDET,2.f);s1c_set(&part.e,LPITCH,1.f);}
            if(b==9){s1c_set(&part.e,LDET,0.f);s1c_set(&part.e,LPITCH,0.f);}
            if(b==11){part.e.port_c2=.5f;s1c_set(&part.e,DETM,1.25f);}
            if(b==14){s1c_set(&part.e,MONO,1.f);s1_part_note(&part,88,103);}
            if(b==16){s1c_set(&part.e,MONO,0.f);s1_part_note(&part,91,78);}
            if(b==18){part.e.port_c2=0.f;s1c_set(&part.e,LPITCH,-0.f);s1c_set(&part.e,LDET,-0.f);}
            if(b==19){for(unsigned k=0;k<6;k++)s1_part_note(&part,keys[k],85+k);}
            if(b==20){
                s1c_set(&part.e,115,p%3);
                s1c_set(&part.e,19,0.75f);
                for(unsigned k=0;k<6;k++) {
                    part.e.v[k].kc=1;
                    part.e.v[k].ef.y=k<3 ? .125f : .25f + k*.0625f;
                }
            }
            if(b==21){for(unsigned k=0;k<6;k++)part.e.v[k].kc=(int)k+1;}
            if(b==22){for(unsigned k=0;k<6;k++)s1_part_note(&part,keys[k],0);}
            if(b==24){s1_part_note(&part,93,95);s1c_set(&part.e,DETM,-0.f);}
            check(sizes[(p+b)% (sizeof sizes/sizeof *sizes)]);
        }
    }
#if S1C_VOICE_WORKER
    if(!getenv("PARENT_SERIAL")){
        for(unsigned i=0;i<3;++i)assert(s1c_worker_stats[i]==candidate_s1c_worker_stats[i]);
        assert(late_calls==2);
    } else assert(late_calls==1);
    assert(candidate_s1c_worker_stats[0]>0 && candidate_s1c_worker_stats[1]==1);
    printf("Worker jobs %u; recovery %u; worker frames %u. ",candidate_s1c_worker_stats[0],candidate_s1c_worker_stats[1],candidate_s1c_worker_stats[2]);
#endif
    assert(eligible && moving && mono && route && negativezero && nonzero);
    printf("%u packed programs + INIT, %u spans, %u frames (%u nonzero), %u eligible live-voice spans, %u moving-control, %u mono, %u routed, %u negative-zero selector spans. All stereo words, part and arena match.\n",presets,spans,frames,nonzero,eligible,moving,mono,route,negativezero);
}
