#include <stdint.h>
#include <string.h>
typedef uint32_t alias_word __attribute__((may_alias));
static __attribute__((noinline)) int pair_wordcmp(const void *a,const void *b,size_t n)
{
    const uint8_t *p=a,*q=b;
    if(!(((uintptr_t)p|(uintptr_t)q)&3)) {
        while(n>=16) {
            const alias_word *x=(const alias_word*)p,*y=(const alias_word*)q;
            const uint32_t d=(x[0]^y[0])|(x[1]^y[1])|(x[2]^y[2])|(x[3]^y[3]);
            if(d) return 1;
            p+=16;q+=16;n-=16;
        }
        while(n>=4){
            if(*(const alias_word *)p!=*(const alias_word *)q) return 1;
            p+=4;q+=4;n-=4;
        }
    }
    while(n--) if(*p++!=*q++) return 1;
    return 0;
}
#if PAIR_FAST
#define memcmp pair_wordcmp
#endif
#include "pair-state.h"
#undef memcmp
#include "probe.h"
#include "fm1_time.h"
static _Alignas(16) s1_dry_part a,b;
static _Alignas(16) uint8_t pa[S1C_ARENA_BYTES],pb[S1C_ARENA_BYTES];
static _Alignas(16) float l[256],r[256],l1[256],r1[256];
static const uint16_t room[5]={0,448,896,1344,1856};
static void bind(s1_dry_part *s,uint8_t *p)
{
    s->arena=p; s->e.rv.m=(int8_t *)p; s->e.rv.e=(int8_t *)(p+1856);
    s->e.rv.st=(int16_t *)(p+1972); s->e.rv.off=room;
    s->e.wid.buf=s->wbuf; s->e.pool=p+2100; s->e.pool_bytes=2152;
    s->e.dl[0].buf=(int16_t *)(p+2100);
    s->e.dl[1].buf=(int16_t *)(p+2932);
    s->e.dl[3].buf=(int16_t *)(p+3764);
}
static __attribute__((noinline)) unsigned eval(const pair_owner_scope *scope)
{
    return pair_equal(&a,&b,scope);
}
static __attribute__((noinline)) unsigned move(const pair_owner_scope *scope,unsigned frames)
{
    if(!pair_publish_post(&b,&a,scope)) return 0;
    memcpy(l1,l,frames*4); memcpy(r1,r,frames*4);
    return 1;
}
static void try_n(const pair_owner_scope *scope,unsigned n,unsigned out)
{
    uint32_t t0=fm1_ticks();
    const unsigned match=eval(scope);
    uint32_t t1=fm1_ticks();
    const unsigned ok=move(scope,n);
    uint32_t t2=fm1_ticks();
    RESULTS[out]=t1-t0; RESULTS[out+1]=t2-t1;
    p_check(match,1);p_check(ok,1);p_check((t2!=t0),1);
}
int main(void)
{
    const pair_owner_scope scope={pa,pb,room}; bind(&a,pa);bind(&b,pb);
    for(unsigned i=0;i<sizeof pa;i++) pa[i]=pb[i]=(uint8_t)(i*31u+i/4);
    for(unsigned i=0;i<256;i++) {l[i]=(float)(i*31u);r[i]=(float)(i*3u);}
    fm1_time_init();
    const uint32_t t=fm1_ticks(); RESULTS[49]=fm1_ticks()-t;
    try_n(&scope,184,51);try_n(&scope,72,53);try_n(&scope,256,55);
    p_check(l1[255]==l[255] && r1[255]==r[255],1);
    pb[4250]^=1; p_check(eval(&scope),0);pb[4250]^=1;
    b.e.v[5].ph[1]^=0x00001000u;p_check(eval(&scope),0);
    p_check(move(&scope,256),1);p_check(eval(&scope),1);
    p_done(); return 0;
}
