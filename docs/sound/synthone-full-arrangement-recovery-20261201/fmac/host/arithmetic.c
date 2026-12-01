#include <stdint.h>
#include <stdio.h>
#include <math.h>
#include "fm_mac.h"
typedef union {float f;uint32_t u;} word;
static uint32_t seed=0x8e9521b1u;
static uint32_t next(void){seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;return seed;}
static unsigned total,nans;
static int check(float a,float b,float c){
    volatile float p=b*c;
    word expected[2]={{.f=a+p},{.f=a-p}};
#if FUSED_MUTANT
    word got[2]={{.f=fmaf(b,c,a)},{.f=fmaf(-b,c,a)}};
#else
    word got[2]={{.f=fm_mac_add(a,b,c)},{.f=fm_mac_sub(a,b,c)}};
#endif
    for(unsigned t=0;t<2;t++){
        ++total;
        if(isnan(expected[t].f)){++nans;if(isnan(got[t].f))continue;}
        if(expected[t].u!=got[t].u){printf("mismatch op%u %08x %08x %08x expected %08x got %08x\n",t,
            ((word){.f=a}).u,((word){.f=b}).u,((word){.f=c}).u,expected[t].u,got[t].u);return 7;}
    }
    return 0;
}
int main(void){
    if(check(-1.f,0x1.000002p0f,0x1.fffffep-1f))return 7;
    const uint32_t e[]={0,0x80000000,1,0x80000001,0x007fffff,0x00800000,0x3effffff,
        0x3f000000,0x3f7fffff,0x3f800000,0x3f800001,0xbf800000,0x7f7fffff,0xff7fffff,
        0x7f800000,0xff800000,0x7fc00123,0xffc00234};
    unsigned n=sizeof e/sizeof *e;
    for(unsigned i=0;i<n;i++)for(unsigned j=0;j<n;j++)for(unsigned k=0;k<n;k++)
        if(check(((word){.u=e[i]}).f,((word){.u=e[j]}).f,((word){.u=e[k]}).f))return 7;
    for(unsigned i=0;i<250000;i++){
        word a={.u=next()},b={.u=next()},c={.u=next()};
        if(check(a.f,b.f,c.f))return 7;
    }
    printf("%u comparisons, %u NaN-class checks\n",total,nans);
}
