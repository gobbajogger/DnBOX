/*
 * Isolated, opt-in host diagnostic. No firmware integration.
 * Frame owner selects profile after smoothing and runs a dedicated slot
 * iteration; this function performs no BLE/kind dispatch inside that loop.
 */
#include <stdint.h>
#ifdef TARGET_OBJECT
#include "fm_mac.h"
#define LEAF
#else
#include <math.h>
#include <stdio.h>
#include <string.h>
#define LEAF static
static float fm_mac_add(float acc, float x, float y) { return acc + x*y; }
#endif

typedef struct { uint32_t phase[2], step[2]; float vamp, kbal; } Voice;
typedef struct { int k[2], ble; float f[2], vol[2]; } Params;
#ifndef TARGET_OBJECT
static uint32_t rng=1;
static uint32_t draw(void) { return rng=rng*1664525u+1013904223u; }
static uint32_t bits(float f) { uint32_t u; memcpy(&u,&f,4); return u; }
#endif
static float plain(int k,float f,float t) {
    float y,z;
    switch(k) {
    case 0: {
        const int low=t<0.5f;
        const float q=4.0f*t;
        y=low?q-1.0f:3.0f-q;
        z=low?-1.0f:1.0f;
        break;
    }
    case 1:
        y=t<0.5f?-1.0f:1.0f;
        z=t<0.125f?-1.0f:1.0f;
        break;
    default:
        y=t<0.125f?-1.0f:1.0f;
        z=2.0f*t-1.0f;
        break;
    }
    if(f>0.0f)y+=f*(z-y);
    return y;
}
LEAF float model_voice(Voice *v, const Params *p) {
    float o[2];
    for(int i=0;i<2;i++){
        float t=(float)v->phase[i]*0x1p-32f;
        o[i]=plain(p->k[i],p->f[i],t)*v->vamp*p->vol[i];
        v->phase[i]+=v->step[i];
    }
    return fm_mac_add((1.0f-v->kbal)*o[0],v->kbal,o[1]);
}
LEAF int admit(const Params *p) {
    return !p->ble && p->k[0]==0 && p->k[1]==2 &&
        p->f[0]>0.0f && p->f[0]<=1.0f && p->f[1]>0.0f && p->f[1]<=1.0f;
}
__attribute__((noinline)) LEAF float profile_voice_02(Voice *v,const Params *p){
    const uint32_t ph0=v->phase[0], ph1=v->phase[1];
    const float t0=(float)ph0*0x1p-32f;
    const float t1=(float)ph1*0x1p-32f;
    /* The cast/scaling may round up BEFORE t0/t1 comparisons. Use
     * rounded thresholds rather than raw Q32 half and one-eighth. */
#if RED_THRESHOLDS
    const int low0=ph0<0x80000000u, low1=ph1<0x20000000u;
#else
    const int low0=ph0<0x7fffffc0u, low1=ph1<0x1ffffff0u;
#endif
    const float q0=4.0f*t0;
    float y0=low0?q0-1.0f:3.0f-q0, y1=low1?-1.0f:1.0f;
    const float z0=low0?-1.0f:1.0f, z1=2.0f*t1-1.0f;
    y0+=p->f[0]*(z0-y0);
    y1+=p->f[1]*(z1-y1);
    const float o0=y0*v->vamp*p->vol[0];
    const float o1=y1*v->vamp*p->vol[1];
    v->phase[0]+=v->step[0]; v->phase[1]+=v->step[1];
    return fm_mac_add((1.0f-v->kbal)*o0,v->kbal,o1);
}
#ifndef TARGET_OBJECT
static int pair(Voice a,Params p){
    Voice b=a;
    float ref=model_voice(&a,&p), got=profile_voice_02(&b,&p);
    if(bits(ref)!=bits(got)||memcmp(&a,&b,sizeof a)){
        fprintf(stderr,"bad: p=%08x/%08x expected=%08x got=%08x\n",b.phase[0],b.phase[1],bits(ref),bits(got));
        return 0;
    }
    return 1;
}
int main(void){
    unsigned n=0;
    Params p={{0,2},0,{0.15334661f*3.0f,0.67178613f*3.0f-2.0f},{0.63158894f,0.54664397f}};
    if(!admit(&p))return 2;
    for(int i=-256;i<=256;i++)
      for(int j=-256;j<=256;j++){
        Voice v={{0x80000000u+(uint32_t)i,0x20000000u+(uint32_t)j},{0x01000000u,0x21001000u},.77f,.80640882f};
        if(!pair(v,p))return 1;
        n++;
      }
    const float fractions[]={0x1p-149f,0x1p-24f,.0154f,.46f,.75f,1.0f};
    for(unsigned j=0;j<sizeof fractions/sizeof *fractions;j++)
      for(unsigned k=0;k<sizeof fractions/sizeof *fractions;k++){
        p.f[0]=fractions[j]; p.f[1]=fractions[k];
        if(!admit(&p))return 2;
        for(unsigned i=0;i<32768;i++){
            Voice v={{draw(),draw()},{draw(),draw()},(float)draw()*0x1p-32f,(float)draw()*0x1p-32f};
            if(i==0){ v.phase[0]=0xffffffffu; v.phase[1]=0xffffffffu; v.vamp=-0.0f; }
            if(!pair(v,p))return 1;
            n++;
        }
      }
    Params bad=p;
    bad.ble=1; if(admit(&bad))return 2;
    bad=p;bad.f[0]=-0.0f;if(admit(&bad))return 2;
    bad=p;bad.f[1]=NAN;if(admit(&bad))return 2;
    bad=p;bad.k[1]=1;if(admit(&bad))return 2;
    printf("%u bit-identical pair/phase checks and 4 fallback cases\n",n);
}
#endif
