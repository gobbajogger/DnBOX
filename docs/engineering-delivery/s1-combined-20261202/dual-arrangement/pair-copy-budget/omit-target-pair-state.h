/* Narrow, fail-closed dual-render state helper, not yet called by firmware. */
#pragma once
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "app/s1c_part.h"

#if !S1C_EXT || !S1C_RVB || !WAP_L0 || S1C_BUSFX || S1C_HFR
#error "Explicitly audited Synth One Room/delay layout only"
#endif
_Static_assert(S1C_ARENA_BYTES==4252u,"new arena sizes require a separate ownership proof");

static int pair_disjoint(const void *a,size_t an,const void *b,size_t bn)
{
    uintptr_t x=(uintptr_t)a,y=(uintptr_t)b;
    return x<y ? y-x>=an : x-y>=bn;
}
typedef struct {
    uint8_t *a, *b;
    const uint16_t *room_layout;
} pair_owner_scope;
static int pair_storage_shape(const s1_dry_part *p,const uint8_t *a,const uint16_t *off)
{
    const s1c *s=&p->e;
    if(!a || a!=p->arena || !off || s->rv.off!=off || off[4]!=1856u ||
       s->rv.m!=(const int8_t *)a || s->rv.e!=(const int8_t *)(a+1856) ||
       s->rv.st!=(const int16_t *)(a+1972) || s->wid.buf!=p->wbuf ||
       s->pool!=a+2100 || s->pool_bytes!=2152 || s->dfmt!=0) return 0;
#if S1C_LIVE_DELAY
    if(s->dly_dirty || s->dly_wait) return 0;
#endif
    for(unsigned i=0;i<4;i++) {
        const int16_t *v=i==2 ? NULL : (const int16_t *)(a+2100+(i==3?1664u:i*832u));
        if(s->dl[i].buf!=v || s->dl[i].m || s->dl[i].ex) return 0;
    }
    return pair_disjoint(p,sizeof *p,a,S1C_ARENA_BYTES);
}
/* The scope comes from the two owning allocations, not from arbitrary DSP
 * state: validate all embedded pointers against trusted storage first. */
static int pair_storage_ok(const s1_dry_part *a,const s1_dry_part *b,const pair_owner_scope *scope)
{
#if S1C_LIVE_DELAY
    if(a->delay_spare!=b->delay_spare || a->e.dly_spare!=b->e.dly_spare) return 0;
#endif
    return a!=b && a->e.wid.len==b->e.wid.len &&
        pair_storage_shape(a,scope->a,scope->room_layout) && pair_storage_shape(b,scope->b,scope->room_layout) &&
        pair_disjoint(a,sizeof *a,b,sizeof *b) &&
        pair_disjoint(a,sizeof *a,b->arena,S1C_ARENA_BYTES) &&
        pair_disjoint(b,sizeof *b,a->arena,S1C_ARENA_BYTES) &&
        pair_disjoint(a->arena,S1C_ARENA_BYTES,b->arena,S1C_ARENA_BYTES);
}
#define P_OFFSET(member) offsetof(s1_dry_part,member)
static const size_t pair_location_fields[]={
    P_OFFSET(e.rv.m), P_OFFSET(e.rv.e), P_OFFSET(e.rv.st),
    P_OFFSET(e.wid.buf),P_OFFSET(e.dl[0].buf),P_OFFSET(e.dl[1].buf),
    P_OFFSET(e.dl[3].buf),P_OFFSET(e.pool),
#if S1C_LIVE_DELAY
    /* Keep both loan pointers immutable even when both lanes have the same
     * owner, and reject a live delay retime. */
    P_OFFSET(e.dly_spare), P_OFFSET(delay_spare),
#endif
    P_OFFSET(arena)
};
#undef P_OFFSET
static int pair_equal(const s1_dry_part *a,const s1_dry_part *b,const pair_owner_scope *scope)
{
    if(!pair_storage_ok(a,b,scope))return 0;
    const unsigned char *x=(const unsigned char *)a,*y=(const unsigned char *)b;
    size_t start=0;
    for(unsigned i=0;i<sizeof pair_location_fields/sizeof pair_location_fields[0];i++){
        const size_t stop=pair_location_fields[i];
        if(stop<start || stop+sizeof(void *)>sizeof *a || memcmp(x+start,y+start,stop-start)) return 0;
        start=stop+sizeof(void *);
    }
    return !memcmp(x+start,y+start,sizeof *a-start) && !memcmp(a->arena,b->arena,S1C_ARENA_BYTES);
}
/* Reference helper: caller must have sealed an exact pre-render match and
 * validated the independent event streams. Refuse changed storage geometry.
 * No writes to caller's ARP/note routing objects or source lane. */
static int pair_publish_post(s1_dry_part *dst,const s1_dry_part *src,const pair_owner_scope *scope)
{
    if(!pair_storage_ok(src,dst,scope))return 0;
    unsigned char *out=(unsigned char *)dst;
    const unsigned char *in=(const unsigned char *)src;
    size_t start=0;
    for(unsigned i=0;i<sizeof pair_location_fields/sizeof pair_location_fields[0];i++){
        const size_t stop=pair_location_fields[i];
        if(stop<start || stop+sizeof(void *)>sizeof *src) return 0;
        start=stop+sizeof(void *);
    }
    start=0;
    for(unsigned i=0;i<sizeof pair_location_fields/sizeof pair_location_fields[0];i++){
        const size_t stop=pair_location_fields[i];
        if (i==0) {
            const size_t t0=offsetof(s1_dry_part,e.t);
            const size_t t1=t0+sizeof src->e.t;
            /* Matched control targets are read-only inside the admitted
             * backend. This isolated publisher excludes that array only. */
            memcpy(out,in,t0);
            memcpy(out+t1,in+t1,stop-t1);
        } else memcpy(out+start,in+start,stop-start);
        start=stop+sizeof(void *);
    }
    memcpy(out+start,in+start,sizeof *src-start);
    /* diagnostic lower bound: zero backing arena words written */
    return 1;
}
