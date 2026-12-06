#include <assert.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include "dsp/fastmath.h"
static uint32_t bits(float v) { fm_bits_t q; q.f=v; return q.u; }
static float value(uint32_t u) { fm_bits_t q; q.u=u; return q.f; }
static float bounded(float x)
{
    if (bits(x)-0x00800000u<=0x3f490fdau) return fm_sin_pi(x+0.5f*FM_PI);
    return fm_cosf(x);
}
int main(void)
{
    const uint32_t directed[] = {0x00000000,0x80000000,0x007fffff,0x00800000,0x00800001,
       0x3fc90fd8,0x3fc90fd9,0x3fc90fda,0x3fc90fdb,0x3fc90fdc,0x40490fdb,0x7f800000,
       0xff800000,0x7fc20416,0xffc2ffc1,0xbf800000};
    uint32_t state=0x36a8c202u;
    unsigned admitted=0;
    for(unsigned i=0;i<1000000;i++) {
        state=1664525u*state+1013904223u;
        uint32_t u = i < sizeof directed/sizeof directed[0]?directed[i]:
          (i&1) ? state : 0x00800000u + state%(0x3f490fdbu);
        float x=value(u);
        assert(bits(bounded(x))==bits(fm_cosf(x)));
        admitted += u-0x00800000u<=0x3f490fdau;
    }
    assert(bits(value(0x3fc90fda)+0.5f*FM_PI)<bits(FM_PI));
    assert(bits(value(0x3fc90fdb)+0.5f*FM_PI)==bits(FM_PI));
    printf("1000000 exact cosine words; %u admitted, boundary neighbor falls back\n",admitted);
}
