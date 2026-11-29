#include "drum909.h"
#include <stdint.h>
#include <stdio.h>
#include <string.h>
extern void ref_drum909_render_st_masked(drum909_t *,float *,float *,float *,float *,int,uint16_t);
extern int broad(void);
__attribute__((weak)) volatile uint32_t d9_test_sweep_one_frames;
int main(void)
{
    int frames = 0;
    for(int v=DR_LT; v<=DR_HT; v++) {
        drum909_t a={0}, b;
        drum909_init(&a);
        drum909_trigger(&a,v,1.0f);
        memcpy(&b,&a,sizeof a);
        for(int i=0;i<140;i++) {
            float x[4][256]={{0}}, y[4][256]={{0}};
            const int n=(i%5==0) ? 256 : (i*41)%255+1;
            drum909_render_st_masked(&a,x[0],x[1],x[2],x[3],n,0x7ff);
            ref_drum909_render_st_masked(&b,y[0],y[1],y[2],y[3],n,0x7ff);
            if(memcmp(&a,&b,sizeof a) || memcmp(x,y,sizeof x)) {
                fprintf(stderr,"output or state mismatch v=%d block=%d\n",v,i);
                return 1;
            }
            frames+=n;
        }
    }
    if (!d9_test_sweep_one_frames) {
        fputs("FAIL: no single-partial sweep frames admitted\n",stderr);
        return 1;
    }
    printf("PASS: %d native-graph host samples, %u admitted swept frames; all PCM buses and kit state exact\n",frames,(unsigned)d9_test_sweep_one_frames);
    return broad();
}
