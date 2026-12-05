#pragma once
#include <stdint.h>
#include <string.h>
typedef struct {
    uint16_t room_w[4],delay_w[3];
    uint16_t rk,dk,dd;
} arena_cursor;
static const uint16_t room_offs[5]={0,448,896,1344,1856};
static const uint16_t delay_offset[3]={2100,2932,3764};
static const uint16_t delay_count[3]={416,416,208};
static void arena_ring_copy(uint8_t *dst,const uint8_t *src,unsigned base,
        unsigned len,unsigned start,unsigned count)
{
    if(!count) return;
    if(count>=len){memcpy(dst+base,src+base,len);return;}
    unsigned first=len-start;
    if(first>count) first=count;
    memcpy(dst+base+start,src+base+start,first);
    if(first!=count)memcpy(dst+base,src+base,count-first);
}
/* Only the immutable fixture's layout, no dly_retime/repartition/mono/lease.
 * Caller owns a validated pre-render equal pair; use the pre-render cursors. */
static __attribute__((noinline)) void arena_window_copy(uint8_t *dst,const uint8_t *src,
        const arena_cursor *c,unsigned n)
{
    const unsigned rt=(c->rk+n)>>1, dt=(c->dk+n)/c->dd;
    for(unsigned i=0;i<4;++i){
        const unsigned r=room_offs[i],len=room_offs[i+1]-r, w=c->room_w[i];
        const unsigned commits=((w&15u)+rt)>>4, block=w>>4;
        arena_ring_copy(dst,src,r,len,block<<4,commits<<4);
        arena_ring_copy(dst,src,1856+(r>>4),len>>4,block,commits);
    }
    memcpy(dst+1972,src+1972,128);
    for(unsigned i=0;i<3;++i)
        arena_ring_copy(dst,src,delay_offset[i],delay_count[i]*2u,c->delay_w[i]*2u,dt*2u);
}
