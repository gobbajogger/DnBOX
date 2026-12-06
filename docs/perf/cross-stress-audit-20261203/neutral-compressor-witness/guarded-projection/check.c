/* Minimal differential proof against the stock packed stereo compressor. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include "s1u.h"
typedef union { float f; uint32_t u; } s1c_fb;
typedef uint64_t (*s1_comp_pair_fn)(float[2][4], float, float, const s1u_cc *);
extern uint64_t s1u_comp_pair_refresh(float[2][4],float,float,const s1u_cc *);
extern uint64_t s1u_comp_pair_advance(float[2][4],float,float,const s1u_cc *);
#include "tested.inc"
static uint32_t r=0x5acde120u, admitted, stock, runs;
static float word(uint32_t u){return ((s1c_fb){.u=u}).f;}
static uint32_t random_u32(void){r=r*1664525u+1013904223u;return r;}
static uint64_t run_pack(float st[2][4],float l,float r,const s1u_cc *k,int cu)
{ return (cu?s1u_comp_pair_refresh:s1u_comp_pair_advance)(st,l,r,k); }
static void check(unsigned first,unsigned count,unsigned invalid,unsigned mode)
{
    const s1_comp_pair_fn ref=s1u_comp_pair_refresh, adv=s1u_comp_pair_advance;
    s1u_cc k={.below=1}, active={.s1=.34f,.s2=-.28f,.s3=.7f,.s4=.9f,.thr=-4.0f,.below=.5f};
    float base[2][4]={{.35f,0,4.5f,1},{1.5f,0,7,1}}, cand[2][4];
    if(mode==1)base[0][3]=0.4f; /* Never skip the old gain carry. */
    if(mode==2)base[1][1]=-0.3f;
    if(mode==3)k=active;
    if(mode==4)base[0][2]=word(0x80000000u);
    if(mode==5)base[0][0]=word(0x7fc01234u);
    if(mode==6)base[1][1]=word(0x80000000u);
    if(mode==7)base[0][0]=word(0x1u);
    if(mode==8)base[0][2]=word(0x1u);
    memcpy(cand,base,sizeof cand);
    s1_neutral_comp shadow;
    shadow.tag=nc_begin(cand,&k,count);
    if(count<8 || (1<=mode && mode<=6)) assert(!shadow.tag);
    for (unsigned j=0; j<count; ++j) {
        static const uint32_t values[]={0x80000000u,0,0x3f800000u,0xbf800000u,
            0x3f800001u,0xbf7fffffu,0x4a340b60u,0xc21c9f2cu,0x00800000u,0x80800000u,
            0x3e124008u,0xbe12af41u,0x7f7fffffu,0xff7fffffu};
        float l=word(values[random_u32()%14u]), r=word(values[random_u32()%14u]);
        if(j==invalid) {
            static const uint32_t exceptional[]={1u,0x807fffffu,0x7f800000u,
                                                 0xff800000u,0x7fc01234u,0x7fa00000u};
            const float edge=word(exceptional[(first+count)%6]);
            if(count&1)r=edge;else l=edge;
        }
        const unsigned cu=((first+j)&3u)==0;
        const uint64_t want=run_pack(base,l,r,&k,cu);
        union {uint64_t u;float v[2];} got={.u=0};
        got.v[0]=l;got.v[1]=r;
        if(nc_step(&shadow,cand,&k,&got.v[0],&got.v[1],cu,ref,adv))++admitted;
        else {got.u=run_pack(cand,l,r,&k,cu);++stock;}
        assert(want==got.u);
    }
    nc_commit(&shadow,cand,&k,ref,adv);
    assert(!memcmp(base,cand,sizeof base));
    for (unsigned j=0;j<8;++j) { /* Verify immediate coefficient/edit handoff. */
        float l=(int32_t)random_u32()*0x1p-27f,r=(int32_t)random_u32()*0x1p-27f;
        int cu=((first+count+j)&3u)==0;
        assert(run_pack(base,l,r,&active,cu)==run_pack(cand,l,r,&active,cu));
        assert(!memcmp(base,cand,sizeof base));
    }
    ++runs;
}
int main(void)
{
    for(unsigned first=0;first<16;++first)
        for(unsigned count=0;count<=68;++count)
            for(unsigned mode=0;mode<9;++mode)
                for(unsigned edge=0;edge<5;++edge)
                    check(first,count,edge==4?~0u:edge*(count/3u),mode);
    assert(admitted>=10000 && stock>=10000);
    printf("%u spans, %u projected and %u stock calls; each stereo word and terminal/edited state exact\n",runs,admitted,stock);
}
