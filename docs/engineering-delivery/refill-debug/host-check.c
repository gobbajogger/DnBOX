#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#include <string.h>
#include <math.h>
#define Q32 4294967296.0f
#define FM1_XIP_ENTRY(f) f
#define S1_GENERIC_CODE(x)
#define X0X_COLD __attribute__((cold))
#define DNBOX_DIAG_S1_INTEDGE 1
#define DNBOX_DIAG_S1_K1_INTEGER_PLAIN 1
#include "original.inc"
#define DNBOX_DIAG_S1_COLD_K0_LEAF 1
#include "cold_leaf.inc"

static uint32_t seed=0x5ec00fe1u;
static uint32_t rng(void) { seed^=seed<<13u; seed^=seed>>17u; return seed^=seed<<5u; }
static unsigned long long leaf_count, render_count;
static void check_leaf(float t,float dt,int k,float f)
{
    const float a=original_shape_morph(k,f,t,dt);
    const float b=cold_leaf_shape_morph(k,f,t,dt);
    assert(memcmp(&a,&b,sizeof a)==0);
    ++leaf_count;
}
static void check_render(uint32_t p,uint32_t step,float dt,int k,float f,int bl)
{
    uint32_t a=p,b=p;
    const float x=original_morph_decoded(&a,dt,k,f,bl,step);
    const float y=cold_leaf_morph_decoded(&b,dt,k,f,bl,step);
    assert(a==b && a==p+step);
    assert(memcmp(&x,&y,sizeof x)==0);
    ++render_count;
}
int main(void)
{
    const float dt_cases[]={0.0f,0x1p-149f,0x1p-24f,0x1p-16f,0.017f,0.0625f,0.125f,0.25f};
    const float frac_cases[]={-1.0f,-0.0f,0.0f,0x1p-149f,0x1p-24f,0.02f,0.33f,0.99f,1.0f, NAN};
    for (unsigned j=0;j<sizeof dt_cases/sizeof *dt_cases;++j){
        const float dt=dt_cases[j];
        const float boundaries[]={0.0f,0.125f,0.5f,1.0f,dt,1.0f-dt,0.5f+dt,0.5f-dt};
        for (unsigned b=0;b<sizeof boundaries/sizeof *boundaries;++b) {
            float t=boundaries[b];
            for(unsigned i=0;i<32;++i) t=nextafterf(t,-INFINITY);
            for(unsigned i=0;i<65;++i,t=nextafterf(t,INFINITY)) {
                if(t<0.0f || t>1.0f) continue;
                for(int k=-1;k<=4;++k)
                    for(unsigned f=0;f<sizeof frac_cases/sizeof *frac_cases;++f)
                        check_leaf(t,dt,k,frac_cases[f]);
            }
        }
        const uint32_t step=(uint32_t)(dt*Q32);
        for(unsigned b=0;b<8u;++b)
            for(unsigned i=0;i<256u;++i) {
                const uint32_t p=(b<<29u)+i-128u;
                for(int k=-1;k<=4;++k)
                    for(unsigned f=0;f<sizeof frac_cases/sizeof *frac_cases;++f)
                        for(int bl=0;bl<2;++bl)
                            check_render(p,step,dt,k,frac_cases[f],bl);
            }
    }
    for(unsigned i=0;i<4000000u;++i){
        const uint32_t p=rng(), step = rng()&0x3fffffffu;
        const float dt=step*(1.0f/Q32), frac=(i&1u)?rng()*(1.0f/Q32):frac_cases[rng()%10u];
        const int k=(i&7u)?0:(int)(rng()%6u)-1;
        check_leaf(p*(1.0f/Q32),dt,k,frac);
        check_render(p,step,dt,k,frac,(i&15u)!=0u);
    }
    printf("%llu bitwise shape_morph checks, %llu bitwise morph output and phase checks\n",leaf_count,render_count);
}
