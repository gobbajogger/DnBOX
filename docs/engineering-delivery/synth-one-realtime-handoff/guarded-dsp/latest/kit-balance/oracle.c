#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "drum808.h"
static drum808_t a,b;
static float aout[4][256],bout[4][256];
static uint32_t uid=6053519;
static uint32_t rand_u(void) { uid^=uid<<13; uid^=uid>>17; return uid^=uid<<5; }
int main(void) {
    const uint32_t prefix = 0;
    unsigned long long frames=0;
    unsigned long cases=0;
    for (unsigned t=0;t<120;t++) {
        drum808_init(&a);drum808_init(&b);
        for(unsigned j=0;j<194;j++){
            if(j%7==0){
                int v=rand_u()%D8_NUM, p=rand_u()%drum808_nparams(v), k=rand_u()&127;
                drum808_set(&a,v,p,k);drum808_set(&b,v,p,k);
            }
            if(j<158 && (j%3)!=2){
                int v=rand_u()%D8_NUM;float vel=(rand_u()&127)/127.f;
                drum808_trigger(&a,v,vel);drum808_trigger(&b,v,vel);
            }
            if(j==166 && (t&1)){ drum808_all_off(&a);drum808_all_off(&b); }
            int n=(rand_u()&255)+1;
            uint16_t mask=j%5==0?(rand_u()&0x7ffu):0x7ffu;
            if (j%17 == 0) { drum808_pan_settle(&a); drum808_pan_settle(&b); }
            for (int i=0; i < n; ++i) for (int k=0;k<4;k++)
                aout[k][i]=bout[k][i]=i%3==0?-0.0f:0.001f*(float)(i-96+k);
            drum808_render_st_lanes(&a,aout[0],aout[1],aout[2],aout[3],n,mask,D8_LANES_BODY);
            drum808_render_st_lanes(&a,aout[0],aout[1],aout[2],aout[3],n,mask,D8_LANES_MID|D8_LANES_METAL);

            drum808_render_st_lanes(&b,bout[0],bout[1],bout[2],bout[3],n,mask,D8_LANES_ALL ^ prefix);
            assert(memcmp(&a,&b,sizeof a)==0);
            assert(memcmp(aout,bout,sizeof aout)==0);
            cases++; frames+=n;
        }
    }
    printf("PASS %lu blocks, %llu frames across 4 buses and %zu state bytes\n",cases,frames,sizeof a);
}
