#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "drum808.h"
void trial_drum808_init(drum808_t *);
void trial_drum808_trigger(drum808_t *,int,float);
void trial_drum808_set(drum808_t *,int,int,int);
void trial_drum808_render_st_masked(drum808_t *,float *,float *,float *,float *,int,uint16_t);
void trial_drum808_pan_settle(drum808_t *);
void trial_drum808_render(drum808_t *,float *,float *,float *,int);
void trial_drum808_render_st_lanes(drum808_t *,float *,float *,float *,float *,int,uint16_t,uint32_t);
void trial_drum808_all_off(drum808_t *);
static drum808_t a,b;
static float aout[4][256],bout[4][256];
static uint32_t uid=6053519;
static uint32_t rand_u(void) { uid^=uid<<13; uid^=uid>>17; return uid^=uid<<5; }
extern uint32_t trial_bp_req[2], trial_bp_hits[2];
static void compare_canonical(void)
{
    const float bd_hz=b.bd.coef_hz, bd_q=b.bd.coef_q;
    float tom[3];
    b.bd.coef_hz=b.bd.coef_q=0.0f;
    for (int k=0;k<3;k++) { tom[k]=b.tom[k].coef_hz; b.tom[k].coef_hz=0.0f; }
    assert(memcmp(&a,&b,sizeof a)==0);
    b.bd.coef_hz=bd_hz; b.bd.coef_q=bd_q;
    for (int k=0;k<3;k++) b.tom[k].coef_hz=tom[k];
}
int main(void) {
    unsigned long long frames=0;
    unsigned long cases=0;
    for (unsigned t=0;t<120;t++) {
        drum808_init(&a);trial_drum808_init(&b);
        for(unsigned j=0;j<194;j++){
            if(j%7==0){
                int v=rand_u()%D8_NUM, p=rand_u()%drum808_nparams(v), k=rand_u()&127;
                drum808_set(&a,v,p,k);trial_drum808_set(&b,v,p,k);
            }
            if(j<158 && (j%3)!=2){
                int v=rand_u()%D8_NUM;float vel=(rand_u()&127)/127.f;
                drum808_trigger(&a,v,vel);trial_drum808_trigger(&b,v,vel);
            }
            if(j==166 && (t&1)){ drum808_all_off(&a);trial_drum808_all_off(&b); }
            int n=(rand_u()&255)+1;
            uint16_t mask=j%5==0?(rand_u()&0x7ffu):0x7ffu;
            if (j%17 == 0) { drum808_pan_settle(&a); trial_drum808_pan_settle(&b); }
            for (int i=0; i < n; ++i) for (int k=0;k<4;k++)
                aout[k][i]=bout[k][i]=i%3==0?-0.0f:0.001f*(float)(i-96+k);
            if (j%7==0) {
                drum808_render(&a,aout[0],aout[2],aout[3],n);
                trial_drum808_render(&b,bout[0],bout[2],bout[3],n);
            } else if (j%3==0) {
                static const uint32_t subset[]={D8_LANES_BODY,D8_LANES_MID,D8_LANES_METAL,
                 D8_LANES_BODY|D8_LANES_METAL,D8_LANES_BODY|D8_LANES_MID,0x03u,0x1c00u,0x7ffu};
                uint32_t lanes=subset[(j+t)%8];
                drum808_render_st_lanes(&a,aout[0],aout[1],aout[2],aout[3],n,mask,lanes);
                trial_drum808_render_st_lanes(&b,bout[0],bout[1],bout[2],bout[3],n,mask,lanes);
            } else {
                drum808_render_st_masked(&a,aout[0],aout[1],aout[2],aout[3],n,mask);
                trial_drum808_render_st_masked(&b,bout[0],bout[1],bout[2],bout[3],n,mask);
            }
            compare_canonical();
            assert(memcmp(aout,bout,sizeof aout)==0);
            cases++; frames+=n;
        }
    }
    static const int lanes[]={D8_BD,D8_LT,D8_MT,D8_HT};
    for (int trial=0;trial<64;trial++) {
        int track=lanes[trial % 4], sound=(trial/4)%2;
        drum808_init(&a);trial_drum808_init(&b);
        for (int p=0;p<drum808_nparams(track);p++) {
            const x0x_param_t *def=drum808_param(track,p);
            int v=!strcmp(def->name,"Decay")?127:(!strcmp(def->name,"Sound")?sound:
                (!strcmp(def->name,"Tune") ? (trial*23)%128 : def->def));
            drum808_set(&a,track,p,v); trial_drum808_set(&b,track,p,v);
        }
        for (int span=0;span<680;span++) {
            if (span==0 || span==211) {
                const float vel=span ? 0.75f : 1.0f;
                drum808_trigger(&a,track,vel);trial_drum808_trigger(&b,track,vel);
            }
            memset(aout,0,sizeof aout);memset(bout,0,sizeof bout);
            const int n=(span%5==0)?127:256;
            drum808_render_st_masked(&a,aout[0],aout[1],aout[2],aout[3],n,0x7ffu);
            trial_drum808_render_st_masked(&b,bout[0],bout[1],bout[2],bout[3],n,0x7ffu);
            compare_canonical();
            assert(memcmp(aout,bout,sizeof aout)==0);
            cases++;frames+=n;
        }
    }
    assert(trial_bp_hits[0]+trial_bp_hits[1]>1000);
    printf("Key reuse: kick %u/%u and toms %u/%u\n",
           trial_bp_hits[0],trial_bp_req[0],trial_bp_hits[1],trial_bp_req[1]);
    printf("PASS %lu blocks, %llu frames across 4 buses and %zu state bytes\n",cases,frames,sizeof a);
}
