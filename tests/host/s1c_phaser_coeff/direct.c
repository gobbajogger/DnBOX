/* SPDX-License-Identifier: GPL-3.0-only */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "s1u.h"

extern uint8_t candidate_s1u_phaser_factors(float [8], float *, float, float);
extern void candidate_s1u_phaser_apply(s1u_phaser *, float *, float *, float, float, float,
                                       float, float, s1u_phaser_width *, const float [8], unsigned);

int main(void)
{
    const float rates[] = {44100.f,48000.f,1000.f,800.f};
    const float phases[] = {0.f,-0.f,1.f,3.1415927f,6.2831855f};
    unsigned n=0;
    for(unsigned si=0;si<sizeof rates/sizeof *rates;si++)
        for(unsigned pi=0;pi<sizeof phases/sizeof *phases;pi++)
            for(unsigned signs=0;signs<256;signs++) {
                float sr=rates[si], private_phase=phases[pi];
                s1u_phaser a={0},b;
                a.ph=private_phase;
                for(unsigned i=0;i<8;i++)a.rec[i/4][i%4][1]=(signs&(1u<<i))?-0.f:0.f;
                b=a;
                s1u_phaser_width ac={__builtin_nanf("")},bc=ac;
                for(unsigned f=0;f<16;f++) {
                    float l=(f%3==0)?-.5f:0.f,r=(f%3==2)?.25f:-0.f,cl=l,cr=r;
                    float pm=(f%5==0)?-0.f:.7f,rate=(f&1)?2.f:3.5f,w=(f/4)*90.f;
                    s1u_phaser_block(&a,&l,&r,pm,rate,w,.75f,sr,&ac);
                    if(pm!=0.f) {
                        float coeff[8];
                        unsigned mask=candidate_s1u_phaser_factors(coeff,&private_phase,rate,sr);
                        candidate_s1u_phaser_apply(&b,&cl,&cr,pm,rate,w,.75f,sr,&bc,coeff,mask);
                    }
                    assert(!memcmp(&l,&cl,4) && !memcmp(&r,&cr,4));
                    assert(!memcmp(&a,&b,sizeof a) && !memcmp(&ac,&bc,sizeof ac));
                    assert(!memcmp(&a.ph,&private_phase,4));
                    n++;
                }
            }
    printf("%u phase, stereo, history and width-cache comparisons passed\n",n);
}
