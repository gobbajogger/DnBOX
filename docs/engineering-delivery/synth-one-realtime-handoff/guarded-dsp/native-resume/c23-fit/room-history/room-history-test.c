/* SPDX-License-Identifier: GPL-3.0-only */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "dsp/s1c/s1u.c"
#include "dsp/s1c/s1c.h"
static const uint16_t lens[] = {RVB_L0,RVB_L1,RVB_L2,RVB_L3};
enum {
    N0=S1C_RVA(RVB_L0), N1=S1C_RVA(RVB_L1),
    N2=S1C_RVA(RVB_L2), N3=S1C_RVA(RVB_L3),
    WORDS=N0+N1+N2+N3, ARENA=WORDS+WORDS/16+128
};
static const uint16_t off[] = {0,N0,N0+N1,N0+N1+N2,WORDS};
static uint32_t rng=42;
static float draw(void)
{
    rng=1664525u*rng+1013904223u;
    return ((float)((int32_t)rng)/2147483648.0f)*0.75f;
}
int main(void)
{
    for(int rate=32000; rate<=48100; rate+=100) {
        s1u_rvb ref={0}, alt={0};
        _Alignas(8) unsigned char x[ARENA],y[ARENA];
        s1u_rvb_init(&ref,lens,off,(float)rate);
        s1u_rvb_init(&alt,lens,off,(float)rate);
        s1u_rvb_attach(&ref,x);
        s1u_rvb_attach(&alt,y);
        /* An intentionally short but valid line must use staged history. */
        if (rate==48100) ref.ln[0]=alt.ln[0]=1;
        int safe=s1u_rvb_committed_only(&alt);
        if (rate==44100) assert(safe);
        if (rate==48000) assert(!safe);
        for(unsigned i=0;i<10000;i++) {
            float fb=i/251%4==0?0.0f:i/251%4==1?0.26f:i/251%4==2?0.88f:0.991f;
            float l=draw(), r=draw(), a[2], b[2];
            s1u_rvb_run(&ref,fb,l,r,a,a+1,0.5f*(float)rate,0);
            s1u_rvb_run(&alt,fb,l,r,b,b+1,0.5f*(float)rate,safe);
            assert(!memcmp(a,b,sizeof a));
            assert(!memcmp(x,y,sizeof x));
            s1u_rvb p=ref,q=alt;
            p.m=q.m=NULL; p.e=q.e=NULL;p.st=q.st=NULL;
            assert(!memcmp(&p,&q,sizeof p));
        }
    }
    printf("Room bit-exact across 1,620,000 ticks with wrap and feedback edits; committed reads %u, staged reads %u\n",s1u_rvb_committed_reads,s1u_rvb_staged_reads);
    assert(s1u_rvb_committed_reads>0 && s1u_rvb_staged_reads>0);
}
