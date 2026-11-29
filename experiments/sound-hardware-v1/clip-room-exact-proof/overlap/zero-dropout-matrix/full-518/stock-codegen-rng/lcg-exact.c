#include <stdint.h>
#include <string.h>
#include <assert.h>
#include <stdio.h>
#define DNBOX_S1_RNG_JUMP24 1
#define DNBOX_S1_SPLIT_START 2
#define S1C_VOICES 6
#define P(x) (s->noise)
typedef struct { uint32_t rnd;float noise;struct {unsigned stage;} v[6]; } s1c;
static inline void base(s1c *s, unsigned lo, unsigned hi)
{
    if (P(NOISEV) != 0.0f)
        for (unsigned j=lo; j<hi; ++j)
            if (s->v[j].stage) s->rnd=s->rnd*1664525u+1013904223u;
}
static inline void candidate(s1c *s, unsigned lo, unsigned hi)
{
    if (P(NOISEV) == 0.0f) return;
#if DNBOX_S1_RNG_JUMP24 && DNBOX_S1_SPLIT_START == 2 && S1C_VOICES == 6
    if (lo == 0 && hi == 2 && s->v[0].stage && s->v[1].stage) {
        s->rnd=389569705u*s->rnd+1196435762u;
        return;
    }
    if (lo == 2 && hi == 6 && s->v[2].stage && s->v[3].stage &&
        s->v[4].stage && s->v[5].stage) {
        s->rnd=158984081u*s->rnd+2868466484u;
        return;
    }
#endif
    for (unsigned j=lo; j<hi; ++j)
        if (s->v[j].stage) s->rnd=s->rnd*1664525u+1013904223u;
}
int main(void){
  uint32_t seed=0x9356b17cu;
  unsigned long n=0;
  for(unsigned k=0;k<384;++k)for(unsigned mask=0;mask<64;++mask)
    for(unsigned a=0;a<7;++a)for(unsigned b=a;b<7;++b) {
      seed=seed*1664525u+1013904223u;
      s1c s={.rnd=seed,.noise=(k&3)==0?0.0f:((k&3)==1?-0.0f:((k&3)==2?1.0f:-0.01f))};
      for(unsigned j=0;j<6;++j)s.v[j].stage=(mask>>j&1u)?1u+(k&1u):0u;
      s1c t=s;
      base(&s,a,b);candidate(&t,a,b);assert(s.rnd==t.rnd);++n;
    }
  printf("PASS %lu branch/sparse/zero routing comparisons on the actual extracted function\n",n);
}
