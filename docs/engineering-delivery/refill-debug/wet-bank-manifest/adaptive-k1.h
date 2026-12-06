#ifndef ADAPTIVE_K1_H
#define ADAPTIVE_K1_H
#include <stdint.h>
/* Host prototype, not a shipping merge. A caller must prove smoothing,
 * modulation route, and waveform descriptor are stable for this epoch.
 * Retain original frac and phase outside this helper for exact BLEP fallback. */
typedef struct { uint32_t epoch; float middle; unsigned active; } s1_k1_span;
static inline int s1_k1_prepare(s1_k1_span *s,int kind,float frac,uint32_t epoch,int stable)
{
    s->active=0;
    if(!stable || kind!=1 || !(frac>0.0f && frac<1.0f))return 0;
    s->epoch=epoch;s->middle=-1.0f+frac*2.0f;s->active=1;
    return 1;
}
static inline int s1_k1_quiet(const s1_k1_span *s,uint32_t epoch,uint32_t *phase,
                               uint32_t step,int bl,float *out)
{
    if(!s->active || s->epoch!=epoch)return 0;
    const uint32_t p=*phase;
    if(bl){
        if(step>(UINT32_C(1)<<28))return 0;
        const uint32_t r=step+1024u,w=r*2u;
        if(p+r<=w || p+r-UINT32_C(0x80000000)<=w || p+r-UINT32_C(0x20000000)<=w)return 0;
    }
    *phase=p+step;
    *out=p>=UINT32_C(0x7fffffc0)?1.0f:p<UINT32_C(0x1ffffff0)?-1.0f:s->middle;
    return 1;
}
#endif
