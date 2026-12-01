#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "functions.inc"

static uint32_t bits(float x) { uint32_t u; memcpy(&u,&x,4); return u; }
static float flt(uint32_t u) { float x; memcpy(&x,&u,4); return x; }
static uint32_t rng=0x12345678;
static uint32_t rnd(void) { rng^=rng<<13; rng^=rng>>17; return rng^=rng<<5; }
static uint64_t cases;
static uint64_t plain_cases, bandlimited_cases;
static int check(int k,float f,float t,float dt) {
    float a=base_shape_morph(k,f,t,dt), b=candidate_shape_morph(k,f,t,dt);
    ++cases;
    if(bits(a)!=bits(b)) {
        printf("mismatch case=%llu k=%d f=%08x t=%08x dt=%08x base=%08x candidate=%08x\n",
            (unsigned long long)cases,k,bits(f),bits(t),bits(dt),bits(a),bits(b));
        return 1;
    }
    a=base_shape(k,t,dt,0); b=candidate_shape(k,t,dt,0,0.0f);
    ++plain_cases;
    if(bits(a)!=bits(b)) {
        printf("plain mismatch k=%d t=%08x dt=%08x base=%08x candidate=%08x\n",k,bits(t),bits(dt),bits(a),bits(b));
        return 1;
    }
    a=base_shape(k,t,dt,1); b=candidate_shape(k,t,dt,1,candidate_blep(t,dt));
    ++bandlimited_cases;
    if(bits(a)!=bits(b)) {
        printf("bandlimited mismatch k=%d t=%08x dt=%08x base=%08x candidate=%08x\n",k,bits(t),bits(dt),bits(a),bits(b));
        return 1;
    }
    return 0;
}
int main(int argc,char **argv) {
    if(argc>1 && !strcmp(argv[1],"--cost")) {
        base_calls=candidate_calls=0;
        volatile float a=base_shape_morph(2,.5f,.2f,.01f);
        volatile float b=candidate_shape_morph(2,.5f,.2f,.01f);
        printf("pulse_saw base_blep=%u candidate_blep=%u output=%08x/%08x\n",base_calls,candidate_calls,bits(a),bits(b));
        return bits(a)!=bits(b)||candidate_calls>2;
    }
    const uint32_t raw[]={0,0x80000000,1,0x80000001,0x007fffff,0x00800000,0x3d000000,0x3e000000,0x3e800000,0x3f000000,0x3f7fffff,0x3f800000,0x3f800001,0xbf800000,0x40000000,0x7f7fffff,0xff7fffff,0x7f800000,0xff800000,0x7fc00001,0x7fc01234,0xffc05678,0x7f800001};
    const unsigned n=sizeof raw/sizeof *raw;
    for(int k=-3;k<=5;k++)for(unsigned a=0;a<n;a++)for(unsigned b=0;b<n;b++)for(unsigned c=0;c<n;c++)
        if(check(k,flt(raw[a]),flt(raw[b]),flt(raw[c])))return 1;
    const float dts[]={0.f,0x1p-30f,0x1p-16f,.0001f,.001f,.01f,.1f,.125f,.25f,.49f,.5f,.75f,1.f,2.f,-.01f};
    const float fs[]={-1.f,-0.f,0.f,0x1p-149f,.001f,.125f,.5f,.99999994f,1.f,1.00000012f,2.f};
    for(unsigned d=0;d<sizeof dts/sizeof *dts;d++) {
        float dt=dts[d];float ts[]={0.f,.125f,.5f,1.f,dt,1.f-dt,.125f-dt,.125f+dt,.5f-dt,.5f+dt};
        for(unsigned x=0;x<sizeof ts/sizeof *ts;x++)for(int e=-2;e<=2;e++) {
            float t=ts[x];for(int j=0;j<abs(e);j++)t=nextafterf(t,e<0?-INFINITY:INFINITY);
            for(int k=-3;k<=5;k++)for(unsigned f=0;f<sizeof fs/sizeof *fs;f++)if(check(k,fs[f],t,dt))return 1;
        }
    }
    for(unsigned i=0;i<1000000;i++) {
        int k=(int)(rnd()%9)-3;float f=(float)(rnd()>>8)*0x1p-24f;
        float t=(float)(rnd()>>8)*0x1p-24f,dt=(float)(rnd()>>8)*0x1p-25f;
        if(check(k,f,t,dt)||check(2,1.f,t,dt))return 1;
        uint32_t u=rnd(),v=rnd(),w=rnd();
        if(check(k,flt(u),flt(v),flt(w)))return 1;
    }
    printf("PASS morph=%llu plain=%llu bandlimited=%llu raw-bit comparisons\n",(unsigned long long)cases,(unsigned long long)plain_cases,(unsigned long long)bandlimited_cases);
    return 0;
}
