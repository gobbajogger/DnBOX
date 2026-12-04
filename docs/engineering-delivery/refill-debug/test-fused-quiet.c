#include <assert.h>
#include <stdint.h>
#include <stdio.h>
static int archived(uint32_t phase,uint32_t step)
{
    if (step > (UINT32_C(1)<<28)) return 0;
    const uint32_t radius=(step+1024u)<<1;
    return ((phase<<1)+radius)>(radius<<1);
}
static int fused(uint32_t phase,uint32_t step)
{
    if (step > (UINT32_C(1)<<28)) return 0;
    const uint32_t rad=step+1024u;
    return ((phase+rad)&UINT32_C(0x7fffffff))>rad*2u;
}
int main(void)
{
 uint32_t x=0xae7d0273u; unsigned long long n=0;
 for(uint32_t step=0;step<1050000u;++step){
   const uint32_t r=step+1024u;
   const uint32_t edges[]={0u,0x80000000u,r,0u-r,r+0x80000000u,0x80000000u-r};
   for(unsigned j=0;j<sizeof edges/sizeof edges[0];++j)
     for(int e=-3;e<=3;++e){ uint32_t ph=edges[j]+(uint32_t)e; assert(archived(ph,step)==fused(ph,step)); ++n; }
 }
 for(unsigned j=0;j<8000000;++j){
   x=x*1664525u+1013904223u; uint32_t step=x&0x1fffffffu;
   x=x*1664525u+1013904223u;
   assert(archived(x,step)==fused(x,step));++n;
 }
 printf("%llu exact archived/fused guard comparisons\n",n);
}
