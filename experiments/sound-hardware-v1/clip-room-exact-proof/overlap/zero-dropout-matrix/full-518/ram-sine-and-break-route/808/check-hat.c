#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "drum808.h"

void hat_direct_init(d8_hat_t *,int);
void hat_direct_hit(d8_hat_t *,float,float);
void hat_direct_choke(d8_hat_t *);
int hat_direct_run(d8_hat_t *,float *,const float *,int);
void trial_hat_direct_init(d8_hat_t *,int);
void trial_hat_direct_hit(d8_hat_t *,float,float);
void trial_hat_direct_choke(d8_hat_t *);
int trial_hat_direct_run(d8_hat_t *,float *,const float *,int);

static uint32_t rng = 0xab7416e5;
static uint32_t rnd(void) { rng^=rng<<13; rng^=rng>>17; return rng^=rng<<5; }

int main(void)
{
    unsigned long long frames=0,blocks=0,exits=0;
    for (int mode=0;mode<2;mode++) for(int i=0;i<230;i++) {
        d8_hat_t a={0},b={0};
        hat_direct_init(&a,mode);
        trial_hat_direct_init(&b,mode);
        for(int j=0;j<700;j++) {
            float x[32],u[32]={0},v[32]={0};
            int n=1+(rnd()&31u);
            if ((j<440 && (j==0 || rnd()%65u==0))) {
                float decay=0.010f+(float)(rnd()&65535u)*(1.3f/65535.0f);
                float accent=0.05f+(float)(rnd()&65535u)*(7.95f/65535.0f);
                hat_direct_hit(&a,decay,accent);
                trial_hat_direct_hit(&b,decay,accent);
            }
            if ((j==430 && (i&1)) || (j==682 && !(i&1))) {
                hat_direct_choke(&a);
                trial_hat_direct_choke(&b);
            }
            for(int k=0;k<n;k++) {
                float r=(float)(int32_t)(rnd()&65535u)-32768.0f;
                x[k]=j<520 ? r*(1.f/32768.0f) : 0.0f;
            }
            if (a.active) {
                assert(a.mode==mode && a.linear==mode);
                int q=hat_direct_run(&a,u,x,n), p=trial_hat_direct_run(&b,v,x,n);
                assert(q==p && memcmp(u,v,sizeof u)==0);
                frames+=p;
                exits+=!a.active;
                blocks++;
            }
            assert(memcmp(&a,&b,sizeof a)==0);
        }
    }
    assert(exits>40);
    printf("PASS %llu processed hat frames over %llu spans, %llu real tail exits, both owned topology/state kinds\n",frames,blocks,exits);
}
