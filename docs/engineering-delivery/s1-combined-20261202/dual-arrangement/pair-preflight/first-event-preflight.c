#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define DNBOX_DIAG_ARP_SKIP_QUIET 1
#include "dsp/synthone/sequencer/S1Sequencer.c"

typedef struct {
    unsigned on, off, count, overflow;
    uint32_t order[16];
} action_count;
static void record(action_count *c,uint32_t word) {
    if(c->count<16)c->order[c->count++]=word;
    else c->overflow=1;
}
static void on(void *ctx,int note,int vel) {
    action_count *c=ctx;
    assert(0<=note && note<128 && 0<=vel && vel<=127);
    ++c->on;
    record(c,0x10000u | (uint32_t)(note<<8) | (uint32_t)vel);
}
static void off(void *ctx,int note) {
    action_count *c=ctx;
    assert(0<=note && note<128);
    ++c->off;
    record(c,(uint32_t)(note<<8));
}
static int preview_quiet(const S1Sequencer *s,const S1SequencerParams *p,int held,unsigned n,S1Sequencer *out)
{
    *out=*s;
    return n!=0 && S1Sequencer_skipQuiet(out,p,held,n)==n;
}
/* The span can contain a real event at offset 0, never later.
 * Actual firmware must deliver its staged events to each lane independently. */
static int preview_first(const S1Sequencer *s,const S1SequencerParams *p,
                         const NoteNumber *notes,int held,unsigned n,
                         S1Sequencer *out,action_count *seen)
{
    *seen=(action_count){0};
    *out=*s;
    if (!n) return 0;
    if (S1Sequencer_willFire(out,p,held)) {
        S1Sequencer_process(out,p,notes,held,seen,on,off);
        --n;
    }
    return !seen->overflow && S1Sequencer_skipQuiet(out,p,held,n)==n;
}
static uint32_t rng=0x79b34f29u;
static uint32_t entropy(void) {return rng=rng*1664525u+1013904223u;}

int main(void)
{
    const NoteNumber held[S1_SEQ_MAX_HELD]={{48,111},{52,111},{55,110},{59,104},{62,114},{65,108},{67,118},{69,100}};
    S1SequencerParams param={0};
    param.arpIsOn=1;param.seqGate=100;param.arpBeatsPerSample=S1_SAMPLE_TICKS;
    S1Sequencer_setStep(&param,16*S1_SAMPLE_TICKS);
    S1Sequencer a={0},p;
    S1Sequencer_init(&a);
    assert(!preview_quiet(&a,&param,6,1,&p)); // initial key event
    a.previousHeldNoteNumbersAECount=6;
    a.mBeatTime=15*S1_SAMPLE_TICKS;
    assert(!preview_quiet(&a,&param,6,1,&p)); // exactly on step boundary
    a.mBeatTime-=S1_SAMPLE_TICKS;
    assert(preview_quiet(&a,&param,6,1,&p));
    assert(!preview_quiet(&a,&param,6,2,&p));
    unsigned accepts=0,rejects=0,events=0,first_admissions=0;
    for(unsigned i=0;i<120000u;i++){
        memset(&param,0,sizeof param);
        param.arpIsOn=(i%13u)!=0;
        param.arpIsSequencer=(i%7u)==0;
        param.arpDirection=(uint8_t)(entropy()%3u); param.arpOctave=(uint8_t)(entropy()%3u);
        param.arpInterval=12;param.arpTotalSteps=16;param.sequencerNoteOn=0xffff;
        param.patternRange=12;
        param.seqGate=(uint8_t)(10u+entropy()%91u);
        param.arpBeatsPerSample=S1_SAMPLE_TICKS;
        S1Sequencer_setStep(&param,S1_SAMPLE_TICKS*(2+entropy()%1024u));
        memset(&a,0,sizeof a);S1Sequencer_init(&a);
        unsigned nheld=entropy()%9u, warm=entropy()%1024u;
        action_count c={0};
        for(unsigned j=0;j<warm;j++) S1Sequencer_process(&a,&param,held,nheld,&c,on,off);
        if (i%2u) {
            param.clocked=1;
            S1Sequencer_clock(&a,&param,(int)(entropy()%512u)-1,
                   entropy()%param.arpSeqTempoMultiplier,(i%17u)==0);
        }
        if (i%9u==0) nheld=entropy()%9u;  // independently arriving key edge
        unsigned n=1+entropy()%256u;
        S1Sequencer const before=a;
        action_count seen;
        int admit=preview_first(&a,&param,held,nheld,n,&p,&seen);
        assert(!memcmp(&a,&before,sizeof a));
        c=(action_count){0};
        for(unsigned j=0;j<n;j++) S1Sequencer_process(&a,&param,held,nheld,&c,on,off);
        if(admit){
            assert(!c.overflow && c.on==seen.on && c.off==seen.off && c.count==seen.count);
            assert(!memcmp(c.order,seen.order,c.count*sizeof *c.order));
            assert(!memcmp(&a,&p,sizeof a));
            ++accepts;
            first_admissions+=!!c.count;
        } else ++rejects;
        events+=!!(c.on||c.off);
    }
    assert(accepts>1000 && rejects>1000 && events>1000 && first_admissions>100);
    printf("120000 ARP windows: %u exact admissions including %u first-sample events; %u fallbacks; %u event windows\n",accepts,first_admissions,rejects,events);
}
