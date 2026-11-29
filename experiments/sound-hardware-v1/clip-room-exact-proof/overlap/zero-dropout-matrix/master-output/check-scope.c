#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define SCOPE_N 128u
static int16_t eng_scope[SCOPE_N];
static uint32_t eng_scope_w;
static float out_lim,out_scale;
#include "scope-parts.h"
static uint32_t seed=19;
static uint32_t rng(void) {seed=1664525u*seed+1013904223u;return seed;}
int main(void) {
    int16_t base[SCOPE_N],expected[SCOPE_N];
    float l[256],r[256];
    int32_t a[512],b[512];
    for (unsigned k=0;k<20000u;k++) {
        unsigned n=k%257; uint32_t w=rng();
        if(k%7==0) w=UINT32_MAX-(k%130u);
        out_lim=k%5==0?0.50f:1.0f;
        out_scale=k&1u?8388607.0f:4194304.0f;
        for(unsigned i=0;i<256;i++) {
            uint32_t x=rng(),y=rng();
            l[i]=(int32_t)x*0x1p-31f; r[i]=(int32_t)y*0x1p-31f;
            if(i%19==1)l[i]=-0.0f;
            if(i%19==2)r[i]=0x1p-149f;
        }
        for(unsigned i=0;i<SCOPE_N;i++)base[i]=(int16_t)rng();
        memset(a,0x31,sizeof a); memset(b,0x31,sizeof b);
        memcpy(eng_scope,base,sizeof base);eng_scope_w=w;
        old(l,r,a,n);memcpy(expected,eng_scope,sizeof expected);
        uint32_t want=eng_scope_w;
        memcpy(eng_scope,base,sizeof base);eng_scope_w=w;
        next(l,r,b,n);
        assert(!memcmp(a,b,sizeof a));
        assert(!memcmp(expected,eng_scope,sizeof expected));
        assert(want==eng_scope_w);
    }
    puts("20,000 varied-length blocks: all PCM, scope storage and cursor match");
}
