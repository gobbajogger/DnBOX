#include <assert.h>
#include <stdint.h>
#include <stdio.h>

static unsigned reference(uint32_t p,uint32_t s)
{
    if (s>UINT32_C(0x10000000)) return 0;
    uint32_t r=s+1024u,w=2u*r;
    return p+r>w && p+r-UINT32_C(0x20000000)>w;
}
unsigned analytical_quiet(uint32_t p,uint32_t s)
{
    if (s>UINT32_C(0x10000000)) return 0;
    const uint32_t r=s+1024u;
    const uint32_t nearest=((UINT32_C(0x0fffffff)-p)>>31)<<29;
    return p+r-nearest>2u*r;
}
int main(void)
{
    assert(analytical_quiet(UINT32_C(0x40000000),123456u)==1);
    const uint32_t edges[]={0u,UINT32_C(0x20000000),UINT32_C(0x10000000),UINT32_C(0x90000000)};
    uint64_t count=0;
    for(uint32_t s=0;s<UINT32_C(0x10000000);s+=521)
        for(unsigned j=0;j<sizeof edges/sizeof *edges;j++)
            for(int off=-4;off<=4;off++)
                for(int side=-1;side<=1;side++){
                    uint32_t p=edges[j]+(uint32_t)(side*(int)(s+1024))+(uint32_t)off;
                    assert(reference(p,s)==analytical_quiet(p,s));++count;
                }
    uint32_t rng=UINT32_C(0x10a3ef09);
    for(unsigned i=0;i<8000000u;i++){
        rng=rng*UINT32_C(1664525)+UINT32_C(1013904223);uint32_t p=rng;
        rng=rng*UINT32_C(1664525)+UINT32_C(1013904223);
        uint32_t s=i%2==0 ? rng & UINT32_C(0x1fffffff) : rng;
        assert(reference(p,s)==analytical_quiet(p,s));++count;
    }
    for(uint32_t s=UINT32_C(0x0fffffc0);s<=UINT32_C(0x10000040);++s)
      for(unsigned j=0;j<sizeof edges/sizeof *edges;j++)
        for(int off=-8;off<=8;off++)
          for(int side=-1;side<=1;side++){
            uint32_t p=edges[j]+(uint32_t)(side*(int)(s+1024))+(uint32_t)off;
            assert(reference(p,s)==analytical_quiet(p,s));++count;
          }
    printf("exact K2 quiet predicate comparisons: %llu\n",(unsigned long long)count);
}
