#include <assert.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "s1u.h"

void s1u_rvb_cold_ticks(s1u_rvb *,float,float,unsigned);
static const uint16_t sizes[]={350,414,476,548};
static const uint16_t off[]={0,368,800,1296,1856};
enum {ARENA=1856+1856/16+128};
static _Alignas(4) unsigned char a[ARENA], b[ARENA];
static uint32_t rng=70335;
static uint32_t rand_u32(void) { rng=rng*1664525u+1013904223u; return rng; }
int main(void) {
    size_t ticks=0;
    for(unsigned trial=0;trial<25000;trial++){
        float fb=(rand_u32()%1001)*.001f, sr=22050.f;
        s1u_rvb x={0}, y={0};
        s1u_rvb_init(&x,sizes,off,44100.f);
        s1u_rvb_attach(&x,a);
        for(unsigned i=0;i<1856/16;i++) x.e[i]=(rand_u32()>>28)>6?-128:0;
        for(unsigned i=0;i<4;i++) {
            x.w[i]=rand_u32()%(off[i+1]-off[i]);x.bn[i]=x.w[i]&15;
        }
        y=x;
        memcpy(b,a,sizeof a);
        y.m=(void*)b; y.e=(void*)(b+1856); y.st=(void*)(b+1856+1856/16);
        unsigned n=rand_u32()%130;
        for(unsigned i=0;i<n;i++){
            float l,r;
            s1u_rvb_run(&x,fb,0.f,-0.f,&l,&r,sr);
            float z=0.f;
            assert(!memcmp(&l,&z,4)&&!memcmp(&r,&z,4));
        }
        s1u_rvb_cold_ticks(&y,fb,sr,n);
        y.m=x.m;y.e=x.e;y.st=x.st;
        assert(!memcmp(&x,&y,sizeof x));assert(!memcmp(a,b,sizeof a));
        ticks+=n;
    }
    printf("PASS 25000 spans, %zu Room ticks, all state and arena bytes equal\n",ticks);
}
