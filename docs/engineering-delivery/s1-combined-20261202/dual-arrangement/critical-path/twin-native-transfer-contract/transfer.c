#include "transfer.h"
#include <string.h>

static const uint16_t hole[] = {2340,2344,2348,2508,2528,2596,2732,2836,3332,TWIN_RUNTIME};
static const size_t capacity[] = {TWIN_RUNTIME,TWIN_ROOM,TWIN_DELAY,TWIN_PCM,TWIN_PCM};

static const TwinRegion *region(const TwinLane *s, unsigned i)
{
    switch (i) {
    case 0: return &s->runtime;
    case 1: return &s->room;
    case 2: return &s->delay;
    case 3: return &s->left;
    default: return &s->right;
    }
}
static int overlaps(uintptr_t a, size_t an, uintptr_t b, size_t bn)
{
    return a <= b ? b-a < an : a-b < bn; /* no endpoint addition */
}
static int topology(const TwinPair *p)
{
    const uintptr_t desc = (uintptr_t)p;
    if (p->frames-1u >= TWIN_PCM/4u) return 0;
    for (unsigned i=0; i<10; ++i) {
        const TwinLane *s = &p->lane[i/5];
        const TwinRegion *r = region(s,i%5);
        const uintptr_t a = (uintptr_t)r->base;
        if (s->prerequisites != TWIN_REQUIRED || r->bytes != capacity[i%5] ||
            !a || (a&3u) || r->bytes > UINTPTR_MAX-a ||
            overlaps(a,r->bytes,desc,sizeof *p))
            return 0;
        for (unsigned j=0; j<i; ++j) {
            const TwinRegion *q = region(&p->lane[j/5],j%5);
            if (overlaps(a,r->bytes,(uintptr_t)q->base,q->bytes)) return 0;
        }
    }
    return 1;
}
static inline uint32_t load_word(const unsigned char *p)
{
    uint32_t word;
    memcpy(&word,p,sizeof word);       /* inspect representations, not typed float reads */
    return word;
}
static uint32_t address(const TwinRegion *r, unsigned offset)
{
    /* For the 32-bit target this is the actual pointer. In the host fixture
       it is the low 32 bits of the already validated storage address. */
    return (uint32_t)((uintptr_t)r->base + offset);
}
static int owned(const TwinLane *s)
{
    const unsigned char *r = s->runtime.base;
    return load_word(r+2340)==address(&s->room,0) &&
           load_word(r+2344)==address(&s->room,1856) &&
           load_word(r+2348)==address(&s->room,1972) &&
           load_word(r+2508)==address(&s->runtime,2856) &&
           load_word(r+2528)==address(&s->delay,0) &&
           load_word(r+2596)==address(&s->delay,832) &&
           load_word(r+2732)==address(&s->delay,1664) &&
           load_word(r+2836)==address(&s->delay,0) &&
           load_word(r+3332)==address(&s->room,0) &&
           load_word(r+2840)==TWIN_DELAY &&
           load_word(r+2664)==0;       /* no transient/shared delay bank */
}
static int same_words(const unsigned char *a, const unsigned char *b, unsigned n)
{
    while (n>=16) {
        if (((load_word(a)^load_word(b)) | (load_word(a+4)^load_word(b+4)) |
             (load_word(a+8)^load_word(b+8)) | (load_word(a+12)^load_word(b+12))) != 0) return 0;
        a+=16; b+=16; n-=16;
    }
    for (;n;n-=4,a+=4,b+=4)
        if (load_word(a)!=load_word(b)) return 0;
    return 1;
}
static int transfer_runtime(const TwinLane *a,const TwinLane *b,int copy)
{
    const unsigned char *src=a->runtime.base;
    unsigned char *dst=b->runtime.base;
    unsigned start=0;
    for (unsigned i=0;i<sizeof hole/sizeof *hole;i++) {
        unsigned n=hole[i]-start;
        if (n) {
            if (copy) memcpy(dst+start,src+start,n);
            else if (!same_words(src+start,dst+start,n)) return 0;
        }
        start=hole[i]+4;
    }
    return 1;
}
TwinResult twin_try(const TwinPair *p, TwinRenderA render, void *context)
{
    if (!p || !render || !topology(p)) return TWIN_INVALID;
    const TwinLane *a=&p->lane[0], *b=&p->lane[1];
    if (!owned(a) || !owned(b)) return TWIN_INVALID;
    if (!transfer_runtime(a,b,0) || !same_words(a->room.base,b->room.base,TWIN_ROOM) ||
        !same_words(a->delay.base,b->delay.base,TWIN_DELAY)) return TWIN_MISMATCH;
    if (!render(a,p->frames,context) || !owned(a)) return TWIN_B_FALLBACK;
    (void)transfer_runtime(a,b,1);
    memcpy(b->room.base,a->room.base,TWIN_ROOM);
    memcpy(b->delay.base,a->delay.base,TWIN_DELAY);
    memcpy(b->left.base,a->left.base,p->frames*4u);
    memcpy(b->right.base,a->right.base,p->frames*4u);
    return TWIN_COPIED;
}
