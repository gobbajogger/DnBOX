#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#include <string.h>
#include "dsp/s1c/s1u.c"
int main(void)
{
    const fm_bits_t lo = {.f=600.0f}, hi = {.f=5200.0f};
    const float stage[4] = {1.5f, 2.25f, 3.375f, 5.0625f};
    for (uint32_t u=lo.u; u<=hi.u; ++u) {
        const fm_bits_t w={.u=u};
        for (int j=0; j<4; ++j) {
            const float a=stage[j]*w.f/44100.0f;
            assert(a>=1.0f/64.0f && a<=1.0f);
            const float x=phaser_stage_cos(a), y=fm_sin_pi(a+0.5f*FM_PI);
            assert(memcmp(&x,&y,sizeof x)==0);
        }
    }
    printf("%u exact certified phaser-stage comparisons\n",4u*(hi.u-lo.u+1));
}
