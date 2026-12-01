#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "functions.inc"
static uint32_t bits(float x) { uint32_t u; memcpy(&u,&x,4); return u; }
static uint32_t state=0x1a2b3c4d;
static uint32_t rnd(void) { state^=state<<13; state^=state>>17; return state^=state<<5; }
int main(void) {
    for(unsigned i=0;i<1000000;i++) {
        float t=(float)(rnd()>>8)*0x1p-24f;
        float dt=(float)((rnd()>>8)+1)*0x1p-25f;
        float a=base_shape_morph(2,1.f,t,dt),b=candidate_shape_morph(2,1.f,t,dt);
        if(bits(a)!=bits(b)) {
            printf("finite mutant counterexample k=2 f=3f800000 t=%08x dt=%08x baseline=%08x shortcut=%08x case=%u\n",bits(t),bits(dt),bits(a),bits(b),i+1);
            return 0;
        }
    }
    return 1;
}
