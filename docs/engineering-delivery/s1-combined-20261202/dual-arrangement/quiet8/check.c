/* SPDX-License-Identifier: GPL-3.0-only */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "drum808.h"

extern void baseline_init(drum808_t *);
extern void baseline_trigger(drum808_t *,int,float);
extern void baseline_set(drum808_t *,int,int,int);
extern int baseline_nparams(int);
extern void baseline_render_st_masked(drum808_t *,float *,float *,float *,float *,int,uint16_t);
extern void baseline_metal_prepare(drum808_t *,float [4][256],int,uint16_t);
extern void baseline_finish_rest(drum808_t *,const float [4][256],float *,float *,float *,float *,int,uint16_t);
extern void baseline_render_st_lanes(drum808_t *,float *,float *,float *,float *,int,uint16_t,uint32_t);
extern void baseline_bank(d8_bank_t *,float *,float *,int,int);
extern void render_bank(d8_bank_t *,float *,float *,int,int);
extern unsigned probe_quiet(d8_bank_t *,float *,float *,int,unsigned);
static uint32_t rand32(void) {
    static uint32_t s=0xbaa1fc01;
    s^=s<<13; s^=s>>17; s^=s<<5; return s;
}
static d8_bank_t start(void)
{
    drum808_t d;
    drum808_init(&d);
    return d.bank;
}
int main(void)
{
    unsigned n4=0,n8=0,n0=0;
    for (unsigned polarity=0;polarity<2;++polarity)
    for (unsigned lead=0;lead<6;++lead)
    for (unsigned edge=5;edge<=9;++edge)
    for (int delta=-1;delta<=1;++delta)
    for (unsigned drift=4;drift<=9;++drift)
    for (unsigned wrap=0;wrap<2;++wrap)
    for (unsigned stepidx=0;stepidx<4;++stepidx)
    for (unsigned cb=0;cb<2;++cb) {
        const uint32_t steps[]={1,19,1000091,317000003};
        const uint32_t duty=2060725309u,step=steps[stepidx];
        d8_bank_t a=start(),b,c;
        a.drift_cnt=(int)drift;
        a.pend_wrap=wrap ? (1u<<lead) : 0;
        a.dt_valid=1;
        for(unsigned i=0;i<6;++i) {
            a.dt[i] = i==lead ? step : 31;
            a.ph[i] = (i&1) ? 3000000000u : 12345u;
        }
        const uint32_t distance=edge*step+(uint32_t)delta;
        const uint32_t maxdist=polarity ? duty : 0u-duty;
        if(distance>maxdist || (!polarity && !distance)) continue;
        a.ph[lead]=(polarity ? duty : 0u)-distance;
        b=c=a;
        float base[2][8]={{0}}, got[2][8]={{0}};
        unsigned expected= wrap ? 0 : (drift>8 && distance>=9u*step ? 8 :
                                          (drift>4 && distance>=5u*step ? 4 : 0));
        unsigned actual=probe_quiet(&b,got[0],cb?got[1]:NULL,cb,8);
        assert(actual==expected);
        if (actual) baseline_bank(&c,base[0],cb?base[1]:NULL,actual,cb);
        assert(!memcmp(&b,&c,sizeof b));
        assert(!memcmp(base,got,sizeof base));
        if(actual==8) ++n8; else if(actual==4) ++n4; else ++n0;

        /* Compare repeated tiled and scalar paths across the real event. */
        c=b=a;
        float ref[2][17]={{0}}, out[2][17]={{0}};
        baseline_bank(&c,ref[0],cb?ref[1]:NULL,17,cb);
        render_bank(&b,out[0],cb?out[1]:NULL,17,cb);
        assert(!memcmp(&b,&c,sizeof b));
        assert(!memcmp(ref,out,sizeof ref));
    }
    assert(n4 && n8 && n0);
    printf("directed bank cases: eight=%u four=%u scalar=%u\n",n8,n4,n0);

    const unsigned counts[]={0,1,3,4,7,8,9,15,16,17,31,32,63,64,127,255,256};
    drum808_t a={0},b={0};
    baseline_init(&a); drum808_init(&b);
    unsigned splits=0;
    for(unsigned i=0;i<16000;++i) {
        if(i%193==0 || i%193==2) {
            unsigned track=i%193==0 ? D8_OH : D8_CH;
            baseline_trigger(&a,track,1.0f); drum808_trigger(&b,track,1.0f);
        }
        if(i%29==0) for(int j=0;j<D8_NUM;++j) {
            const float vel=(float)(rand32()&255u)*(1.0f/256.0f);
            baseline_trigger(&a,j,vel); drum808_trigger(&b,j,vel);
        }
        if(i%23==0) {
            const int track=rand32()%(D8_NUM+1), n=baseline_nparams(track);
            if(n>0) {
                const int knob=rand32()%n, val=rand32()%128;
                baseline_set(&a,track,knob,val); drum808_set(&b,track,knob,val);
            }
        }
        uint16_t mask=i%3==0 ? (uint16_t)rand32() : 0xffff;
        const unsigned n=counts[i%(sizeof counts/sizeof *counts)];
        float ref[4][256],out[4][256];
        for(unsigned j=0;j<4;++j) for(unsigned k=0;k<256;++k)
            ref[j][k]=out[j][k]=(float)(int16_t)rand32()*(1.0f/65536.0f);
        if (i & 1u) {
            float base_raw[4][256]={{0}}, got_raw[4][256]={{0}};
            baseline_render_st_lanes(&a,ref[0],ref[1],ref[2],ref[3],n,mask,D8_LANES_BODY);
            drum808_render_st_lanes(&b,out[0],out[1],out[2],out[3],n,mask,D8_LANES_BODY);
            baseline_metal_prepare(&a,base_raw,n,mask);
            drum808_metal_prepare(&b,got_raw,n,mask);
            assert(!memcmp(base_raw,got_raw,sizeof base_raw));
            baseline_finish_rest(&a,base_raw,ref[0],ref[1],ref[2],ref[3],n,mask);
            drum808_finish_rest(&b,got_raw,out[0],out[1],out[2],out[3],n,mask);
            ++splits;
        } else {
            baseline_render_st_masked(&a,ref[0],ref[1],ref[2],ref[3],n,mask);
            drum808_render_st_masked(&b,out[0],out[1],out[2],out[3],n,mask);
        }
        assert(!memcmp(ref,out,sizeof ref));
        assert(!memcmp(&a,&b,sizeof a));
    }
    assert(splits == 8000);
    printf("16,000 complete 808 blocks (%u split): raw metal, stereo, both sends, and all engine state bit-exact\n",splits);
}
