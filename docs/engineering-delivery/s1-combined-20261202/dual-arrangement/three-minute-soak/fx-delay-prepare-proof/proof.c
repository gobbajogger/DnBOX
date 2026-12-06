/* SPDX-License-Identifier: GPL-3.0-only */
#include <stdint.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "fxbus.h"

int prepared_fxbus_delay_wet(fxbus_t *,const float *,float *,float *,int);
void prepared_fxbus_finish_st(fxbus_t *,const float *,const float *,const float *,
                              const float *,const float *,int,float *,float *,int);
enum { RING_N = 8192, SPAN_N = 24 };
static fxbus_t stock, split;
static int16_t original[RING_N], candidate[RING_N];
static float left[SPAN_N],right[SPAN_N],rev[SPAN_N],dly[SPAN_N];
static float old_l[SPAN_N],old_r[SPAN_N],new_l[SPAN_N],new_r[SPAN_N];
static unsigned long cases,frames,active,ping_fits,ping_does_not_fit;
static unsigned long tape, digi, tail, signed_zero, audible_wet, idle_wet;

static void fail(const char *msg, int n) {
    fprintf(stderr,"%s at span %lu (%d frames, type %d, ping %d, pos %d)\n",
            msg,cases,n,stock.dl_type,stock.dl_ping,stock.w);
    exit(1);
}

static uint32_t seed=0x9ec8a21b;
static uint32_t rand32(void) {
    seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;return seed;
}
static float value(void) { return ((int32_t)(rand32()>>16)-32768)*(1.0f/32768.0f); }
static void accept_state(void) {
    memcpy(&split,&stock,sizeof split);
    split.dbuf=candidate;
    memcpy(candidate,original,sizeof candidate);
}
static void compare(int n) {
    const int is_live=stock.dl_quiet<stock.dlen;
    const int ping = stock.dl_ping &&
        2.0f*(stock.dcur>stock.dl_time_ms*0.001f*D9_SR ?
              stock.dcur : stock.dl_time_ms*0.001f*D9_SR)+4.0f < (float)stock.dlen;
    active += is_live;
    if (stock.dl_ping) { ping_fits+=ping; ping_does_not_fit+=!ping; }
    tape+=stock.dl_type==1;digi+=stock.dl_type==0;
    int zero_send=1;
    for (int i=0;i<n;++i) zero_send &= dly[i]==0.0f;
    tail+=zero_send && is_live;
    if (zero_send && !is_live) ++idle_wet; else ++audible_wet;
    memset(old_l,0, sizeof old_l); memset(old_r,0,sizeof old_r);
    memset(new_l,0, sizeof new_l); memset(new_r,0,sizeof new_r);
    fxbus_process_st(&stock,left,right,rev,dly,old_l,old_r,n);
#ifdef NEGATIVE
    /* Model a supposedly harmless +0 when the delay stage skipped. */
    memcpy(new_l,old_l,sizeof new_l);memcpy(new_r,old_r,sizeof new_r);
    split=stock;split.dbuf=candidate;
    memcpy(candidate,original,sizeof candidate);
    for(int i=0;i<n;++i) { new_l[i]+=0.0f;new_r[i]+=0.0f; }
#else
    float wet_l[SPAN_N],wet_r[SPAN_N],sentinel[SPAN_N];
    for (int i=0;i<SPAN_N;++i) wet_l[i]=wet_r[i]=sentinel[i]=-1200.5f-(float)i;
    int did=prepared_fxbus_delay_wet(&split,dly,wet_l,wet_r,n);
    if (did != (!zero_send || is_live)) fail("No-return status mismatch",n);
    int unchanged=did?n:0;
    if (memcmp(wet_l+unchanged,sentinel+unchanged,(SPAN_N-unchanged)*sizeof(float))
        || memcmp(wet_r+unchanged,sentinel+unchanged,(SPAN_N-unchanged)*sizeof(float)))
        fail("Scratch modified outside valid return",n);
    prepared_fxbus_finish_st(&split,left,right,rev,wet_l,wet_r,did,new_l,new_r,n);
#endif
    for(int i=0;i<n;++i) if(old_l[i]==0.0f && signbit(old_l[i])) ++signed_zero;
    if (memcmp(old_l,new_l,sizeof old_l) || memcmp(old_r,new_r,sizeof old_r))
        fail("PCM word mismatch",n);
    fxbus_t state;
    memcpy(&state,&split,sizeof state); state.dbuf=stock.dbuf;
    if (memcmp(&state,&stock,sizeof stock)) fail("FX state mismatch",n);
    if (memcmp(original,candidate,sizeof original)) fail("Delay-ring mismatch",n);
    ++cases;frames+=(unsigned)n;
}
#ifndef NEGATIVE
static void current_stripe_input(int variant,int stripe) {
    /* Deterministic test tape independent of processing order. */
    for(int i=0;i<SPAN_N;++i) {
        left[i]=((i*99+variant*17+stripe*319)%255-128)*(1.0f/181.0f);
        right[i]=((i*61+variant*41+stripe*173)%255-128)*(1.0f/211.0f);
        rev[i]=left[i]*0.1f;
        dly[i]=(variant&64)?right[i]*0.23f:0.0f;
    }
}
/* Sequential dependency proof for queued preparation only, no concurrency:
 * run an ordered batch of three delay stripes before handing their wet returns
 * to the dry+reverb+glue operation on the original stripe boundaries. */
static void queued_batch(int variant) {
    enum { BATCH_N = 3 };
    float wl[BATCH_N][SPAN_N],wr[BATCH_N][SPAN_N];
    float outs_l[BATCH_N][SPAN_N] = {{0}}, outs_r[BATCH_N][SPAN_N] = {{0}};
    int returns[BATCH_N], n[BATCH_N];
    fxbus_init(&stock,original,RING_N);
    fxbus_set(&stock,FX_DL_TYPE,variant&1);
    fxbus_set(&stock,FX_DL_PING,(variant>>1)&1);
    fxbus_set(&stock,FX_DL_TIME,0);
    fxbus_set(&stock,FX_DIST,variant%8);
    fxbus_set(&stock,FX_COMP,variant%128);
    fxbus_set(&stock,FX_VOLUME,variant&16?127:44);
    stock.muted=(uint8_t)((variant>>3)&7);
    if (variant&32) {
        for(int i=0;i<RING_N;++i) original[i]=(int16_t)(rand32()%257)-128;
        stock.dl_quiet=0;
    }
    stock.w=RING_N-8;
    stock.dcur=12.0f+(float)(variant%29)*113.0f;
    accept_state();
    for(int stripe=0;stripe<BATCH_N;++stripe) {
        n[stripe]=1+(int)(rand32()%SPAN_N);
        current_stripe_input(variant,stripe);
        fxbus_process_st(&stock,left,right,rev,dly,outs_l[stripe],outs_r[stripe],n[stripe]);
        returns[stripe]=prepared_fxbus_delay_wet(&split,dly,wl[stripe],wr[stripe],n[stripe]);
    }
    for(int stripe=0;stripe<BATCH_N;++stripe) {
        memset(new_l,0,sizeof new_l); memset(new_r,0,sizeof new_r);
        current_stripe_input(variant,stripe);
        prepared_fxbus_finish_st(&split,left,right,rev,wl[stripe],wr[stripe],returns[stripe],
                               new_l,new_r,n[stripe]);
        if (memcmp(outs_l[stripe],new_l,sizeof new_l) || memcmp(outs_r[stripe],new_r,sizeof new_r))
            fail("Queued stripe PCM mismatch",n[stripe]);
    }
    fxbus_t state;
    memcpy(&state,&split,sizeof state); state.dbuf=stock.dbuf;
    if (memcmp(&state,&stock,sizeof stock) || memcmp(original,candidate,sizeof original))
        fail("Queued stripe final-state mismatch",0);
}
#endif
int main(void) {
    fxbus_init(&stock,original,RING_N);
    fxbus_set(&stock,FX_VOLUME,127);
    accept_state();
    for(int i=0;i<SPAN_N;++i) left[i]=right[i]=-0.0f;
    compare(7);
#ifndef NEGATIVE
    /* Many actual consecutive stripes, with control writes between stripes only. */
    for(int ring=0;ring<2;++ring) for(int mode=0;mode<8;++mode)
    for(int type=0;type<2;++type) for(int ping=0;ping<2;++ping) {
        const int length=ring?8192:513;
        fxbus_init(&stock,original,length);
        fxbus_set(&stock,FX_DL_TYPE,type);fxbus_set(&stock,FX_DL_PING,ping);
        fxbus_set(&stock,FX_DL_TIME,ring?0:12);
        fxbus_set(&stock,FX_DL_FDBK,(mode*29+52)%128);
        fxbus_set(&stock,FX_DL_WEAR,(mode*13+1)%128);
        fxbus_set(&stock,FX_DIST,mode);fxbus_set(&stock,FX_DRIVE,(mode*7+54)%128);
        fxbus_set(&stock,FX_COMP,mode?32+mode*13:0);
        fxbus_set(&stock,FX_VOLUME,mode&1?127:44);
        stock.w=length-5;
        accept_state();
        for(int s=0;s<1700;++s) {
            if (s==210 || s==1020) {
                int bpm=s==210?213:77;
                fxbus_set_bpm(&stock,(float)bpm);fxbus_set_bpm(&split,(float)bpm);
                fxbus_set(&stock,FX_DL_TIME,s==210?3:12);
                fxbus_set(&split,FX_DL_TIME,s==210?3:12);
            }
            if (s%103==0) stock.muted=split.muted=(uint8_t)((s/103+mode)%8);
            if (s==281 || s==1070) {
                int val=s==281?1-type:type;
                fxbus_set(&stock,FX_DL_TYPE,val);fxbus_set(&split,FX_DL_TYPE,val);
                fxbus_set(&stock,FX_DL_PING,!ping);fxbus_set(&split,FX_DL_PING,!ping);
            }
            int n=(int)(rand32()%SPAN_N)+1;
            if(s<SPAN_N) n=s+1;
            for(int i=0;i<SPAN_N;++i) {
                float l=value(),r=value();
                left[i]=(s+i)%17==0?-0.0f:l;
                right[i]=(s+i)%19==0?-0.0f:r;
                /* Dry alone, wet attacks, long tails, then fresh wet attacks. */
                int send=(s>=24 && s<310) || (s>=1580 && s<1640);
                rev[i]=send ? l*0.35f:0.0f;
                dly[i]=send ? r*0.47f:0.0f;
            }
            compare(n);
        }
    }
    for(int batch=0;batch<128;++batch) queued_batch(batch);
    puts("PASS 128 three-stripe batches with all delay preparation before FX finish");
    if (!active||!ping_fits||!ping_does_not_fit||!tape||!digi||!tail||
        !signed_zero||!audible_wet||!idle_wet) fail("Uncovered state",0);
    printf("PASS %lu spans, %lu frames; active=%lu ping-admitted=%lu ping-out-of-range=%lu tape=%lu digi=%lu live-tail=%lu signed-zero=%lu non-silent-branch=%lu idle-early-return=%lu; stereo PCM, entire FX state and ring byte-exact per span\n",
          cases,frames,active,ping_fits,ping_does_not_fit,tape,digi,tail,signed_zero,audible_wet,idle_wet);
#endif
    return 0;
}
