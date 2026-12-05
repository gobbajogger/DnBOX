#include "fxbus.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static fxbus_t a,b;
static uint32_t rnd=0x8bef21dbu;
static uint32_t next(void) {rnd^=rnd<<13; rnd^=rnd>>17; rnd^=rnd<<5; return rnd;}
void reference_render(fxbus_t*,const float*,float*,float*,int);
void stack_render(fxbus_t*,const float*,float*,float*,int);
int main(void)
{
    size_t tested=0;
    for(int stereo=0;stereo<2;stereo++)
    for(int mute=0;mute<2;mute++)
    for(int k=0;k<8;k++) {
        memset(&a,0,sizeof a);
        a.rv_damp=(float)(k+1)/16.0f;
        a.rv_decay=0.25f+(float)k/16.0f;
        a.rv_level=0.75f;
        a.rv_hp.b0=0.75f;
        a.rv_hp.b1=-0.5f;
        a.rv_hp.b2=0.125f;
        a.muted=mute;
        for(size_t j=0;j<sizeof a.comb/sizeof a.comb[0];j++)
            a.comb[j]=(int16_t)((next()&4095u)-2048u);
        b=a;
        for(int block=0;block<768;block++) {
            float in[256],al[256],ar[256],bl[256],br[256];
            const int lens[]={0,1,3,7,31,127,255,256};
            int n=lens[block%8];
            for(int j=0;j<256;j++) {
                in[j]=block%191<17 ? (float)((int32_t)(next()&255)-128)/512.0f : ((j&1)?0.0f:-0.0f);
                al[j]=bl[j]=(j&1)?0.25f:-0.0f;
                ar[j]=br[j]=(j&1)?-0.25f:-0.0f;
            }
            reference_render(&a,in,al,stereo?ar:NULL,n);
            stack_render(&b,in,bl,stereo?br:NULL,n);
            assert(!memcmp(&a,&b,sizeof a) && !memcmp(al,bl,sizeof al) && !memcmp(ar,br,sizeof ar));
            tested++;
        }
    }
    printf("%zu reverb blocks: bit-exact stereo, mono and complete state\n",tested);
}
