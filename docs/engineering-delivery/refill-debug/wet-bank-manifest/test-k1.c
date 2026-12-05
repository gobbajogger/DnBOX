#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#include <string.h>
#include "adaptive-k1.h"
static int same(float a,float b){return memcmp(&a,&b,sizeof a)==0;}
static int original_op(uint32_t *p, uint32_t step, int bl,float f,float *y){
    uint32_t x=*p;
    if(bl){
        if(step>(UINT32_C(1)<<28))return 0;
        uint32_t radius=step+1024u,w=radius*2u;
        if(x+radius<=w || x+radius-UINT32_C(0x80000000)<=w ||
            (f>0.0f && x+radius-UINT32_C(0x20000000)<=w))return 0;
    }
    *p=x+step;
    *y=x>=UINT32_C(0x7fffffc0)?1.0f:x<UINT32_C(0x1ffffff0)||!(f>0.0f)?-1.0f:-1.0f+f*2.0f;
    return 1;
}
static void check(const s1_k1_span *s,uint32_t p,uint32_t step,int bl,float f){
    uint32_t a=p,b=p;float x=9.0f,y=x;
    assert(s1_k1_quiet(s,7,&a,step,bl,&x)==original_op(&b,step,bl,f,&y));
    assert(a==b && same(x,y));
}
int main(void){
    uint32_t rng=0x1042aa41u;
    unsigned n=0;
    s1_k1_span s={0};
    assert(!s1_k1_prepare(&s,2,.25f,7,1));
    assert(!s1_k1_prepare(&s,1,.25f,7,0));
    assert(!s1_k1_prepare(&s,1,0.0f,7,1));
    assert(!s1_k1_prepare(&s,1,1.0f,7,1));
    for(unsigned i=1;i<=128;i++){
        const float frac=i/129.0f;
        assert(s1_k1_prepare(&s,1,frac,7,1));
        uint32_t stale=123u;float val=19.0f;
        assert(!s1_k1_quiet(&s,8,&stale,7,0,&val) && stale==123u && val==19.0f);
        const uint32_t edges[]={0,UINT32_C(0x20000000),UINT32_C(0x80000000),UINT32_C(0x7fffffc0),UINT32_C(0x1ffffff0)};
        const uint32_t steps[]={0,1,UINT32_C(0x08000000),UINT32_C(0x10000000),UINT32_C(0x10000001),UINT32_MAX};
        for(unsigned j=0;j<sizeof edges/sizeof edges[0];j++)
         for(unsigned k=0;k<sizeof steps/sizeof steps[0];k++)
          for(int o=-128;o<=128;o++){
           uint32_t pt=edges[j]+(uint32_t)o;
           uint32_t step=steps[k];
           check(&s,pt,step,0,frac); check(&s,pt,step,1,frac);
           check(&s,pt+step+1024u,step,1,frac);
           check(&s,pt-step-1024u,step,1,frac);
           n+=4;
          }
        for(unsigned j=0;j<12000;j++){
            rng=rng*1664525u+1013904223u;
            uint32_t pt=rng;
            rng=rng*1664525u+1013904223u;
            check(&s,pt,rng>>3,rng&1,frac);n++;
        }
    }
    printf("%u exact phase and waveform comparisons; rejected states leave fallback inputs unchanged\n",n);
}
