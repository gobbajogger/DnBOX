/* Exercise exact PCM/send buses and complete 808 state across tom/conga edges. */
#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#include "drum808.h"
static drum808_t kit;
int main(void)
{
    static const int frames[] = {1,7,15,16,17,24,31,32,43,44,45,64,208,255,256};
    unsigned spans=0;
    for (int mode=0; mode<2; ++mode) for (int cross=0; cross<8; ++cross) {
        drum808_init(&kit);
        for (int j=D8_LT; j<=D8_HT; ++j) kit.sw[j]=(uint8_t)mode;
        for (unsigned b=0; b<2100; ++b) {
            const int n=frames[(b+cross)% (sizeof frames/sizeof frames[0])];
            float l[256]={0},r[256]={0},v[256]={0},d[256]={0};
            if (b==2 || b==293 || b==1573 || b==2011) {
                drum808_trigger(&kit,D8_LT,0.31f+(float)cross*0.08f);
                drum808_trigger(&kit,D8_MT,0.91f);
                drum808_trigger(&kit,D8_HT,0.66f);
                drum808_trigger(&kit,D8_OH,0.87f);
            }
            if (b==2 || b==1570) for (int t=0;t<D8_NUM;++t) drum808_trigger(&kit,t,0.65f);
            if (b==2 || b==292) drum808_trigger(&kit,D8_BD,1.0f);
            if (b==38 || b==1570) drum808_trigger(&kit,D8_CY,0.8f);
            if (cross&1) {
                const unsigned lanes = (cross&2) ? (D8_LANES_BODY | (7u<<2)) : D8_LANES_BODY;
                drum808_render_st_lanes(&kit,l,r,v,d,n,0x7ffu,lanes);
                drum808_render_st_lanes(&kit,l,r,v,d,n,0x7ffu,D8_LANES_ALL^lanes);
            } else {
                drum808_render_st_masked(&kit,l,r,v,d,n,(cross&2)? 0x1ffu:0x7ffu);
            }
            assert(fwrite(l,sizeof(float),n,stdout)==(size_t)n);
            assert(fwrite(r,sizeof(float),n,stdout)==(size_t)n);
            assert(fwrite(v,sizeof(float),n,stdout)==(size_t)n);
            assert(fwrite(d,sizeof(float),n,stdout)==(size_t)n);
            assert(fwrite(&kit,sizeof kit,1,stdout)==1);
            ++spans;
        }
    }
    fprintf(stderr,"%u spans: sends, PCM and complete state\n",spans);
    return fflush(stdout)!=0;
}
