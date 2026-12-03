#include "transfer.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define N(a) (sizeof(a)/sizeof(*(a)))
static const unsigned holes[]={2340,2344,2348,2508,2528,2596,2732,2836,3332};
typedef struct { uint32_t pre, runtime[TWIN_RUNTIME/4], mid1, room[TWIN_ROOM/4], mid2, delay[TWIN_DELAY/4],
                          mid3, left[TWIN_PCM/4], mid4, right[TWIN_PCM/4], post; } Storage;
typedef struct { Storage lane[2]; TwinPair pair; unsigned calls; } Fixture;
#define REG(s,x) ((TwinRegion){(s)->x,sizeof ((s)->x)})
static void owners(Storage *s) {
    const void *p[]={s->room,(char *)s->room+1856,(char *)s->room+1972,(char *)s->runtime+2856,
                     s->delay,(char *)s->delay+832,(char *)s->delay+1664,s->delay,s->room};
    for (unsigned i=0;i<N(holes);i++) s->runtime[holes[i]/4]=(uint32_t)(uintptr_t)p[i];
    s->runtime[2840/4]=TWIN_DELAY;
    s->runtime[2664/4]=0;
}
static void init(Fixture *f,unsigned n) {
    memset(f,0,sizeof *f);
    f->pair.frames=n;
    for (unsigned i=0;i<2;i++) {
        Storage *s=&f->lane[i];
        s->pre=s->mid1=s->mid2=s->mid3=s->mid4=s->post=0xcafe0123;
        for(unsigned j=0;j<N(s->runtime);j++)s->runtime[j]=(0x80000000u+j)^0x123u;
        for(unsigned j=0;j<N(s->room);j++)s->room[j]=j+33;
        for(unsigned j=0;j<N(s->delay);j++)s->delay[j]=j+99;
        for(unsigned j=0;j<N(s->left);j++)s->left[j]=s->right[j]=0xfedcba01;
        owners(s);
        f->pair.lane[i]=(TwinLane){REG(s,runtime),REG(s,room),REG(s,delay),REG(s,left),REG(s,right),TWIN_REQUIRED};
    }
}
static int render(const TwinLane *s,unsigned n,void *v) {
    Fixture *f=v; f->calls++;
    assert(s->runtime.base==f->lane[0].runtime);
    for (unsigned j=0;j<N(f->lane[0].runtime);j++) {
        unsigned keep=(j==2840/4 || j==2664/4);
        for(unsigned k=0;k<N(holes);k++)keep|=(j==holes[k]/4);
        if(!keep)f->lane[0].runtime[j]^=0xFFFF1234;
    }
    for(unsigned j=0;j<N(f->lane[0].room);j++) f->lane[0].room[j]*=123;
    for(unsigned j=0;j<N(f->lane[0].delay);j++) f->lane[0].delay[j]^=321;
    for(unsigned j=0;j<n;j++) { f->lane[0].left[j]=j|0x7fa00000u; f->lane[0].right[j]=j|0x80000000u; }
    return 1;
}
static void success(unsigned n) {
    Fixture f; init(&f,n);
    Storage expected=f.lane[1];
    assert(twin_try(&f.pair,render,&f)==TWIN_COPIED);
    assert(f.calls==1);
    for(unsigned j=0;j<N(expected.runtime);j++) {
        unsigned keep=0; for(unsigned k=0;k<N(holes);k++)keep|=(j==holes[k]/4);
        if(!keep)expected.runtime[j]=f.lane[0].runtime[j];
    }
    memcpy(expected.room,f.lane[0].room,TWIN_ROOM);
    memcpy(expected.delay,f.lane[0].delay,TWIN_DELAY);
    memcpy(expected.left,f.lane[0].left,n*4); memcpy(expected.right,f.lane[0].right,n*4);
    assert(!memcmp(&expected,&f.lane[1],sizeof expected));
}
static void reject(Fixture *f,TwinResult want) {
    Storage a=f->lane[0], b=f->lane[1];
    assert(twin_try(&f->pair,render,f)==want);
    assert(!f->calls);
    assert(!memcmp(&a,&f->lane[0],sizeof a));
    assert(!memcmp(&b,&f->lane[1],sizeof b));
}
static TwinRegion *reg(Fixture *f,unsigned i) {
    TwinLane *l=&f->pair.lane[i/5];
    switch(i%5) {
    case 0:return &l->runtime;
    case 1:return &l->room;
    case 2:return &l->delay;
    case 3:return &l->left;
    default:return &l->right;
    }
}
static int fail_a(const TwinLane *l,unsigned n,void *v) { (void)render(l,n,v); return 0; }
static int lost_a(const TwinLane *l,unsigned n,void *v) {
    (void)render(l,n,v);
    ((Fixture *)v)->lane[0].runtime[holes[0]/4]=0;
    return 1;
}
static void rejects(void) {
    Fixture f;
    for(unsigned i=0;i<10;i++)for(unsigned j=0;j<i;j++) {
        init(&f,1);
        reg(&f,i)->base=(char *)reg(&f,j)->base +reg(&f,j)->bytes-4;
        reject(&f,TWIN_INVALID);       /* last-word partial overlap, including PCM outside 1-frame prefix */
        init(&f,256);
        reg(&f,j)->base=reg(&f,i)->base;
        reject(&f,TWIN_INVALID);       /* exact alias */
    }
    for(unsigned i=0;i<10;i++) {
        init(&f,1); reg(&f,i)->bytes-=4; reject(&f,TWIN_INVALID);
        init(&f,1); reg(&f,i)->base=(char *)reg(&f,i)->base+1; reject(&f,TWIN_INVALID);
        init(&f,1); reg(&f,i)->base=NULL; reject(&f,TWIN_INVALID);
    }
    for(unsigned i=0;i<2;i++)for(unsigned bit=1;bit<=TWIN_QUIESCENT;bit*=2) {
        init(&f,1); f.pair.lane[i].prerequisites &= ~bit; reject(&f,TWIN_INVALID);
    }
    for(unsigned i=0;i<2;i++)for(unsigned j=0;j<N(holes);j++) {
        init(&f,8); f.lane[i].runtime[holes[j]/4]^=4; reject(&f,TWIN_INVALID);
    }
    init(&f,8); f.lane[1].runtime[2840/4]--; reject(&f,TWIN_INVALID);
    init(&f,8); f.lane[0].runtime[2664/4]++; reject(&f,TWIN_INVALID);
    init(&f,0); reject(&f,TWIN_INVALID);
    init(&f,257); reject(&f,TWIN_INVALID);
    init(&f,~0u); reject(&f,TWIN_INVALID);
    init(&f,1); f.pair.lane[1].left.base=(void *)(UINTPTR_MAX&~(uintptr_t)3); reject(&f,TWIN_INVALID);
    init(&f,1); f.pair.lane[1].left.base=&f.pair; reject(&f,TWIN_INVALID);
    static const unsigned boundaries[]={0,2336,2352,2504,2512,2524,2532,2592,2600,2728,2736,2832,2844,3328,3336,TWIN_RUNTIME-4};
    for(unsigned i=0;i<N(boundaries);i++) {
        init(&f,8); f.lane[1].runtime[boundaries[i]/4]^=1; reject(&f,TWIN_MISMATCH);
    }
    init(&f,8); f.lane[1].room[TWIN_ROOM/4-1]^=3; reject(&f,TWIN_MISMATCH);
    init(&f,8); f.lane[0].delay[TWIN_DELAY/4-1]^=7; reject(&f,TWIN_MISMATCH);
    init(&f,8); 
    assert(twin_try(NULL,render,&f)==TWIN_INVALID);
    assert(twin_try(&f.pair,NULL,&f)==TWIN_INVALID);
    TwinRenderA callbacks[]={fail_a,lost_a};
    for(unsigned i=0;i<N(callbacks);i++) {
        init(&f,8); Storage b=f.lane[1];
        assert(twin_try(&f.pair,callbacks[i],&f)==TWIN_B_FALLBACK);
        assert(f.calls==1 && !memcmp(&b,&f.lane[1],sizeof b));
    }
}
int main(void) {
    success(1); success(255); success(256); rejects();
    puts("PASS aligned twin transfer; exact bytes, ten-way disjointness, prerequisite gates, fallback and sentinels");
}
