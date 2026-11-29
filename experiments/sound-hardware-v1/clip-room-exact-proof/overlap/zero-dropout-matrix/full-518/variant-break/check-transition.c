#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include "breaks.h"
#include "ima_adpcm.h"
extern int32_t brk_ima_test_leaf(const uint8_t *,uint32_t,int32_t *,int32_t *);
static breaks_t brk;
int main(void) {
    unsigned long n=0;
    breaks_init(&brk);
    for (int half=0; half<2; half++)
    for (int s=0; s<89; s++)
    for (int c=0; c<16; c++)
    for (int p=-32768; p<32768; p++) {
        const uint8_t d = (uint8_t)(half ? (c<<4)|(p&15) : c|((p&15)<<4));
        int32_t pa=p,pb=p,sa=s,sb=s;
        int32_t a=ima_decode(&d,(unsigned)half,&pa,&sa);
        int32_t b=brk_ima_test_leaf(&d,(unsigned)half,&pb,&sb);
        assert(a==b && pa==pb && sa==sb);
        n++;
    }
    printf("PASS %lu exact IMA forward transitions (all predictors, steps, codes and nibble positions)\n",n);
}
