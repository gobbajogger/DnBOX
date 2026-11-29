/* SPDX-License-Identifier: GPL-3.0-only */
#include "drum909.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int ref_drum909_nparams(int);
const x0x_param_t *ref_drum909_param(int, int);
int ref_drum909_param_si(int, int, int, float *);
void ref_drum909_init(drum909_t *);
void ref_drum909_set(drum909_t *,int,int,int);
int main(void) {
    unsigned coords=0;
    for(int voice=-1;voice<=DR_KIT+1;++voice) {
        int n=drum909_nparams(voice);
        assert(n==ref_drum909_nparams(voice));
        for(int index=-1; index<=n;++index) {
            const x0x_param_t *a=drum909_param(voice,index), *b=ref_drum909_param(voice,index);
            assert(!!a==!!b);
            if(!a)continue;
            assert(!strcmp(a->name,b->name) && a->max==b->max && a->def==b->def && !!a->names==!!b->names);
            for(int p=0;p<=a->max;++p) {
                if(a->names) assert(!strcmp(a->names[p],b->names[p]));
                float av=-32.0f,bv=-32.0f;
                assert(drum909_param_si(voice,index,p,&av)==ref_drum909_param_si(voice,index,p,&bv));
                assert(!memcmp(&av, &bv, sizeof av));
                drum909_t ac={0}, bc={0};
                drum909_init(&ac);ref_drum909_init(&bc);
                for(int s=0;s<4;++s)bc.smp[s].adpcm=ac.smp[s].adpcm;
                drum909_set(&ac,voice,index,p);ref_drum909_set(&bc,voice,index,p);
                assert(!memcmp(&ac, &bc, sizeof ac));
                ++coords;
            }
        }
    }
    printf("PASS %u public parameter coordinates, exact metadata and resulting initialized kit state\n",coords);
}
