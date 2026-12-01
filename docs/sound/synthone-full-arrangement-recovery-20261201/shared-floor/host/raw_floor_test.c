#include <float.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

_Static_assert(sizeof(float)==4 && FLT_MANT_DIG==24 && FLT_MAX_EXP==128 && FLT_RADIX==2,"binary32");
_Static_assert(sizeof(uint32_t)==4 && sizeof(int32_t)==4 && sizeof(uint64_t)==8,"exact word sizes");
extern uint32_t original(uint32_t), candidate(uint32_t);
static uint64_t checked;
static uint32_t oracle(uint32_t w)
{
    uint32_t mag=w&UINT32_C(0x7fffffff),sign=w>>31,exp=mag>>23;
    if(!mag) return 0;
    if(exp<127) return sign?UINT32_C(0xbf800000):0;
    if(exp>=150) return w;
    uint32_t step=UINT32_C(1)<<(150-exp),mask=step-1;
    return (w&~mask) + ((sign && (w&mask)) ? step : 0);
}
static void check(uint32_t w)
{
    uint32_t mag=w&UINT32_C(0x7fffffff);
    if(mag>=UINT32_C(0x4f000000) && w!=UINT32_C(0xcf000000))return;
    uint32_t want=oracle(w),ref=original(w),got=candidate(w);
    if(want!=ref || ref!=got){
        fprintf(stderr,"input=%08"PRIx32" oracle=%08"PRIx32" old=%08"PRIx32" new=%08"PRIx32"\n",w,want,ref,got);
        exit(1);
    }
    ++checked;
}
int main(int argc,char **argv)
{
    check(0x80000000u);
    if(argc==2 && !strcmp(argv[1],"--exhaustive")){
        checked=0;
        for(uint64_t m=0;m<UINT64_C(0x4f000000);++m){
            check((uint32_t)m);check((uint32_t)m|UINT32_C(0x80000000));
        }
        check(UINT32_C(0xcf000000));
        if(checked!=UINT64_C(2650800129))return 2;
    }else{
        for(uint32_t e=0;e<=158;++e){
            uint32_t b=e<<23;
            for(uint32_t f=0;f<0x800000;f+=4093){
                uint32_t m=b+f;
                for(int d=-1;d<=1;++d){check(m+(uint32_t)d);check((m+(uint32_t)d)|0x80000000u);}
            }
            for(unsigned j=0;j<=24;++j){
                uint32_t pivot=b+(1u<<j);
                for(int d=-2;d<=2;++d){check(pivot+(uint32_t)d);check((pivot+(uint32_t)d)|0x80000000u);}
            }
        }
        uint32_t n=1;
        for(unsigned j=0;j<1000000;j++){n=n*1664525u+1013904223u;check(n);}
        check(0x4effffff);check(0xceffffff);check(0xcf000000);
    }
    printf("raw binary32 comparisons: %"PRIu64"\n",checked);
}
