#include <assert.h>
#include <float.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define H UINT32_C(0x80000000)
#define P UINT32_C(0x20000000)
#ifndef WRONG_EDGE
#define HALF UINT32_C(0x7fffffc0)
#else
#define HALF H
#endif
#define PULSE UINT32_C(0x1ffffff0)
static uint32_t bits(float x){uint32_t n;memcpy(&n,&x,4);return n;}
static int quiet_stock(uint32_t ph,uint32_t step){
    if(step>(1u<<28))return 0;
    uint32_t r=step+1024,w=r*2,u=ph+r;
    return u>w && u-H>w && u-P>w;
}
static int quiet_compact(uint32_t ph,uint32_t step){
    if(step>(1u<<28))return 0;
    uint32_t r=step+1024,w=r*2,u=ph+r;
    return (u<<1)>(w<<1) && u-P>w;
}
static float plain(float f,uint32_t ph){
    float t=(float)ph * 0x1p-32f;
    float a=t<0.5f?-1:1,b=t<0.125f?-1:1;
    a+=f*(b-a);
    return a;
}
static float middle(float f){float a=-1,b=1;a+=f*(b-a);return a;}
static float fast(float cache,uint32_t ph){return ph<PULSE?-1:ph<HALF?cache:1;}
static void check(uint32_t ph,uint32_t step,float f){
    assert(quiet_stock(ph,step)==quiet_compact(ph,step));
    assert(bits(plain(f,ph))==bits(fast(middle(f),ph)));
}
int main(void){
    assert(FLT_RADIX==2&&FLT_MANT_DIG==24&&sizeof(float)==4);
    uint32_t s=941203, count=0;
    static const uint32_t edge[]={0,P,H,0xffffffffu};
    float values[]={0x1p-24f,0.09755409f,0.53412986f,0.49999997f,0.5f,0.50000006f,0.99999994f,1.0f};
    for(unsigned k=0;k<4;k++) for(int o=-160;o<=160;o++) for(unsigned i=0;i<8;i++){
        check(edge[k]+o,0,values[i]);
        check(edge[k]+o,(1u<<28),values[i]);
        for(int j=-3;j<=3;j++){
            uint32_t step=(1u<<28)+j;
            check(edge[k]+step+1024u+o,step,values[i]);
            check(edge[k]-step-1024u+o,step,values[i]);
            count+=2;
        }count+=2;
    }
    for(unsigned i=0;i<5000000;i++){
        s=s*1664525u+1013904223u;uint32_t ph=s;
        s=s*1664525u+1013904223u;
        check(ph,s&0x1fffffffu,values[i&7]); ++count;
    }
    printf("PASS raw plain levels and exact integer edge admission: %u comparisons\n",count);
}
