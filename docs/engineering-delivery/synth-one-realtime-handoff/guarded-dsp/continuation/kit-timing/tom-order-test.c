#include "drum808.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static uint32_t rng=2574;
static uint32_t next(void){return rng=rng*1664525u+1013904223u;}
int main(void){
    unsigned long frames=0;
    for(int pass=0;pass<12;pass++){
        drum808_t a,b;
        memset(&a,0,sizeof a); memset(&b,0,sizeof b);
        drum808_init(&a);drum808_init(&b);
        for(unsigned k=0;k<650;k++){
            if(k%31==0 || (k%47==0 && pass>=3))
                for(int v=0;v<D8_NUM;v++){
                    float g=(float)(next()%1025u)/1024.0f;
                    drum808_trigger(&a,v,g);drum808_trigger(&b,v,g);
                }
            if(k%113==0 && pass>=3)
                for(int v=0;v<=D8_KIT;v++)for(int p=0;p<drum808_nparams(v);p++){
                    int val=(int)(next()%128u);
                    drum808_set(&a,v,p,val);drum808_set(&b,v,p,val);
                }
            float x[4][256]={0},y[4][256]={0};
            int n=(int)(next()%257u);
            uint16_t mask=(k%11==0 && pass>=4)?next()&0x7ffu:0x7ffu;
            const uint16_t a_prefix = D8_LANES_BODY;
            const uint16_t b_prefix = D8_LANES_BODY | (((1u<<(1+pass%3))-1u)<<2);
            drum808_render_st_lanes(&a,x[0],x[1],x[2],x[3],n,mask,a_prefix);
            drum808_render_st_lanes(&b,y[0],y[1],y[2],y[3],n,mask,b_prefix);
            drum808_render_st_lanes(&a,x[0],x[1],x[2],x[3],n,mask,D8_LANES_ALL^a_prefix);
            drum808_render_st_lanes(&b,y[0],y[1],y[2],y[3],n,mask,D8_LANES_ALL^b_prefix);
            if(memcmp(x,y,sizeof x)||memcmp(&a,&b,sizeof a)){
                fprintf(stderr,"FAIL: kit output or state mismatch pass %d block %u\n",pass,k);
                return EXIT_FAILURE;
            }
            frames+=n;
        }
    }
    printf("PASS: %lu full-kit frames; four buses and complete 808 state identical\n",frames);
}
