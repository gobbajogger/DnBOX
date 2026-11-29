#include <assert.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "drum808.h"

void bank_oracle(d8_bank_t *,float *,float *,int,int);
void bank_tune(d8_bank_t *,float);
void trial_bank_oracle(d8_bank_t *,float *,float *,int,int);
void trial_bank_tune(d8_bank_t *,float);
extern unsigned long long trial_plateau_total, trial_plateau_admitted;
static uint32_t rng = 0x31415a92u;
static uint32_t rng32(void) { rng^=rng<<13; rng^=rng>>17; rng^=rng<<5; return rng; }
static const uint32_t duty = 2060725309u;
int main(void)
{
    static drum808_t sample;
    unsigned long long frames = 0;
    drum808_init(&sample);
    for (unsigned j=0;j<8000;j++) {
        d8_bank_t a=sample.bank, b;
        float r = j%2==0 ? 1.0f : 0.25f + (float)(rng32() & 1023u) * (3.75f / 1023.0f);
        bank_tune(&a,r);
        for (unsigned k=0;k<6;k++) {
            uint32_t phase=rng32();
            // Includes exactly five steps from the edge and both neighboring values.
            if ((j%4)==1) phase = duty - 5u*a.inc[k] + (j%3)-1u;
            if ((j%4)==3) phase = 0u - 5u*a.inc[k] + (j%3)-1u;
            a.ph[k]=phase;
        }
        a.pend_wrap = j%7==4 ? rng32() & 63u : 0u;
        a.drift_cnt = (j%3)==0 ? 12 : 3;
        b=a;
        for (unsigned c=0;c<32;c++) {
            float xa[32]={0}, xb[32]={0}, pa[32]={0}, pb[32]={0};
            int n= (rng32()&31u)+1, pair=c%3!=0;
            bank_oracle(&a,xa,pa,n,pair);
            trial_bank_oracle(&b,xb,pb,n,pair);
            assert(memcmp(&a,&b,sizeof a)==0);
            assert(memcmp(xa,xb,sizeof xa)==0);
            assert(memcmp(pa,pb,sizeof pa)==0);
            frames+=n;
        }
    }
    printf("PASS %llu samples, whole bank state + mix and cowbell inputs; plateau %llu/%llu frames\n",
           frames,trial_plateau_admitted,trial_plateau_total);
    assert(trial_plateau_admitted > 1000 && trial_plateau_total==frames);
}
