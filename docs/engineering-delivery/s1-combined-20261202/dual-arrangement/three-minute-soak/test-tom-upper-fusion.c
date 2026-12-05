#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include D9_INPUT
static uint32_t rng=0x9fe1287bu;
static uint32_t next(void) { rng ^= rng<<13; rng ^= rng>>17; rng ^= rng<<5; return rng; }
static float unit(void) { return (next()>>8) * (1.0f/16777216.0f); }
int main(void) {
    const int sizes[]={1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,12,244,188,68,256};
    unsigned samples=0, tiles=0;
    for (unsigned j=0;j<4096;j++) {
        float pa[2]={25.f+unit()*3500.f,0.f}, pb[2]={pa[0],0.f};
        const float fr=0.994f+unit()*0.006f;
        const float r[]={0.98f+unit()*0.02f,0.98f+unit()*0.02f,0.98f+unit()*0.02f};
        d9_tom_partial_state_t a[3]={{unit(),unit(),next()},{unit(),unit(),next()},{unit(),unit(),next()}}, b[3];
        memcpy(b,a,sizeof a);
        for(unsigned i=0;i<sizeof sizes/sizeof *sizes;i++) for(int off=0;off<sizes[i];off+=16) {
            const int n=sizes[i]-off<16?sizes[i]-off:16;
            float ma[16],mb[16],fa=pa[0],fb=pb[0];
            d9_tom_seed_partial(ma,n,fr,r[0],&a[0],pa);
            d9_tom_seed_partial(mb,n,fr,r[0],&b[0],pb);
            d9_tom_add_partial(ma,n,fa,fr,r[1],1.50f,&a[1]);
            d9_tom_add_partial(ma,n,fa,fr,r[2],2.75f,&a[2]);
            d9_tom_add_upper_pair(mb,n,fb,fr,r[1],r[2],&b[1]);
            if (memcmp(ma,mb,n*sizeof(float)) || memcmp(a,b,sizeof a) || memcmp(pa,pb,sizeof pa)) {
                fprintf(stderr,"mismatch at seed %u phase %u tile %d\n",j,i,off);
                return 1;
            }
            samples+=n; tiles++;
        }
    }
    printf("%u samples across %u tiles, all mix and states bit-exact\n",samples,tiles);
}
