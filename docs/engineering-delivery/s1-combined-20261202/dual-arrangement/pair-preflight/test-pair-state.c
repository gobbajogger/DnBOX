#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include "pair-state.h"

typedef struct { s1_dry_part audio; unsigned char arp[192]; } lane;
static lane a,b;
static _Alignas(16) uint8_t pa[S1C_ARENA_BYTES],pb[S1C_ARENA_BYTES];
static const uint16_t off[5]={0,448,896,1344,1856};
static const pair_owner_scope own={pa,pb,off};
static void bind(lane *l,uint8_t *p)
{
    s1_dry_part *s=&l->audio;
    s->arena=p;s->e.rv.m=(int8_t *)p;s->e.rv.e=(int8_t *)(p+1856);
    s->e.rv.st=(int16_t *)(p+1972);s->e.rv.off=off;
    s->e.wid.buf=s->wbuf;s->e.pool=p+2100;s->e.pool_bytes=2152;
    s->e.dl[0].buf=(int16_t *)(p+2100);s->e.dl[1].buf=(int16_t *)(p+2932);
    s->e.dl[3].buf=(int16_t *)(p+3764);
}
int main(void)
{
    bind(&a,pa);bind(&b,pb);
    memset(a.arp,0xa5,sizeof a.arp);
    memset(b.arp,0x5a,sizeof b.arp);
    assert(pair_equal(&a.audio,&b.audio,&own));
    a.audio.e.rnd=0x00a509c1; assert(!pair_equal(&a.audio,&b.audio,&own));a.audio.e.rnd=0;
    pa[1855]=0xff; assert(!pair_equal(&a.audio,&b.audio,&own));pa[1855]=0;
    pa[123]=42;assert(!pair_equal(&a.audio,&b.audio,&own));pa[123]=0;
    pa[4199]=42;assert(!pair_equal(&a.audio,&b.audio,&own));pa[4199]=0;
    b.audio.e.wid.buf=a.audio.wbuf;assert(!pair_equal(&a.audio,&b.audio,&own));bind(&b,pb);
    b.audio.e.rv.off=(const uint16_t *)(uintptr_t)1;
    assert(!pair_equal(&a.audio,&b.audio,&own));bind(&b,pb);
    b.audio.arena=(uint8_t *)(uintptr_t)1;
    assert(!pair_publish_post(&b.audio,&a.audio,&own));bind(&b,pb);

    bind(&b,pa);assert(!pair_equal(&a.audio,&b.audio,&own));assert(!pair_publish_post(&b.audio,&a.audio,&own));bind(&b,pb);
    assert(pair_equal(&a.audio,&b.audio,&own));
    /* Model nontrivial post-render work without modifying owner pointers. */
    a.audio.e.rnd=0x0176ac8e;
    a.audio.e.v[3].ph[1]=0x91e23ab1;
    a.audio.e.ph.ph=.8132f;
    a.audio.wbuf[42]=77;
    for(unsigned j=0;j<sizeof pa;j++) pa[j]=(uint8_t)(37u*j);
    assert(!pair_equal(&a.audio,&b.audio,&own));
    assert(pair_publish_post(&b.audio,&a.audio,&own));
    assert(pair_equal(&a.audio,&b.audio,&own));
    for(unsigned j=0;j<sizeof a.arp;j++) {assert(a.arp[j]==0xa5);assert(b.arp[j]==0x5a);}
    assert(a.audio.arena==pa && b.audio.arena==pb && b.audio.e.wid.buf==b.audio.wbuf);
    assert(b.audio.e.rv.m==(int8_t *)pb && b.audio.e.pool==pb+2100);
    pa[4199]^=0x08;assert(!pair_equal(&a.audio,&b.audio,&own));
    puts("exact state checks, geometry/alias negatives and independent publication PASS");
}
