#include <assert.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef struct {float cur,tgt;} glide_t;
enum {GL_L,GL_R,GL_REV,GL_DLY,GL_VREV,GL_VDLY,GL_N};
enum {PART_808,PART_909};
#define GLIDE_A 0.0022651f
#define fm_fabsf fabsf
static glide_t mix_glide[2][GL_N];
static float part_peak[2],mix_level[2],bus[9][256],old[9][256],init[9][256];
#define dry_l bus[0]
#define dry_r bus[1]
#define rev bus[2]
#define dly bus[3]
#define mono bus[4]
#define t1 bus[5]
#define t2 bus[6]
#include "kit-under-test.h"
static void oracle(unsigned p,unsigned n)
{
    glide_t *g=mix_glide[p];
    if(p==PART_808) {
        add_glide(dry_l,bus[7],&g[GL_L],n);
        add_glide(dry_r,bus[8],&g[GL_R],n);
        add_glide(rev,t1,&g[GL_VREV],n);
        add_glide(dly,t2,&g[GL_VDLY],n);
        for(unsigned i=0;i<n;++i) bus[7][i]=(bus[7][i]+bus[8][i])*0.5f;
        kit_sends(p,bus[7],n);
    } else {
        for(unsigned i=0;i<n;++i) mono[i]=(dry_l[i]+dry_r[i])*0.5f;
        scale_glide(dry_l,&g[GL_L],n);
        scale_glide(dry_r,&g[GL_R],n);
        scale_glide(rev,&g[GL_VREV],n);
        scale_glide(dly,&g[GL_VDLY],n);
        kit_sends(p,mono,n);
    }
}
static unsigned q=0x130400afu;
static unsigned r(void){q^=q<<13;q^=q>>17;return q^=q<<5;}
static float sample(void) {
    if(!(r()&7u))return r()&1u?0.0f:-0.0f;
    return ((int)(r()&65535u)-32768)/13107.f;
}
int main(void)
{
    unsigned total=0; float gp[2];
    for(unsigned j=0;j<10000;++j){
        for(unsigned p=0;p<2;++p){
            mix_level[p]=(r()&1023u)/1023.f;
            part_peak[p]=gp[p]=(r()&127u)/127.f;
            for(unsigned k=0;k<GL_N;++k)
                mix_glide[p][k].cur=mix_glide[p][k].tgt=(r()&1u)?sample():0.f;
        }
        for(unsigned o=0;o<9;++o)for(unsigned i=0;i<256;++i)init[o][i]=sample();
        unsigned n=(r()&255u)+1;
        memcpy(bus,init,sizeof bus);
        oracle(PART_909,n);
        oracle(PART_808,n);
        memcpy(old,bus,sizeof bus);
        float compare[2]={part_peak[0],part_peak[1]};
        memcpy(bus,init,sizeof bus);memcpy(part_peak,gp,sizeof gp);
        mix_909_settled(n);mix_808_settled(bus[7],bus[8],n);
        assert(!memcmp(bus,old,sizeof bus)&&!memcmp(part_peak,compare,sizeof compare));
        total+=n;
    }
    printf("10,000 dual-kit spans, %u frames and all buses, meters and intermediate scratch bit exact\n",total);
}
