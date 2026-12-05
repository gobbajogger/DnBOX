#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#include "phase-helper.inc"
int main(void) {
    union {float f; uint32_t u;} lo={.f=1.f}, hi={.f=22050.f}, h;
    unsigned bad=0, masked_test=0;
    for(h.u=lo.u;h.u<=hi.u;h.u++) {
        uint32_t fm=ph_inc_bounded(h.f/44100.0f);
        uint32_t sub=ph_inc_bounded((h.f/2.0f)/44100.0f);
        assert(sub==reuse_sub_step(fm));
        bad+=sub!=(fm>>1);
        ++masked_test;
    }
    assert(bad==35006291u);
    printf("%u exact; %u caught by negative control\n",masked_test,bad);
}
