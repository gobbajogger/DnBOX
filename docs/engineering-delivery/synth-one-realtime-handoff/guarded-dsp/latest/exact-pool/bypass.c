#include "chicago_fx2_compact.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void) {
    static original_chicago_fx2_compact s;
    static int16_t a[6][256];
    original_chicago_fx2_wrapper w;
    assert(original_chicago_fx2_compact_init(&s));
    original_chicago_fx2_cold_owner owner=original_chicago_fx2_compact_owner(&s);
    assert(original_chicago_fx2_wrapper_init_cold(&w,&owner));
    original_chicago_fx2_workspace ws={a[2],a[3],a[4],a[5],256};
    unsigned order[]={3,0,4,0,5,0,10,0,12,0,13,0,15,0,16,0,18,0,22,0,24,0};
    unsigned total=0;
    for(unsigned j=0;j<sizeof order/sizeof order[0];++j) {
        unsigned type=order[j];
        assert(original_chicago_fx2_wrapper_set(&w,0,type));
        assert(w.type_dirty);
        assert(original_chicago_fx2_wrapper_process(&w,&ws,a[0],a[1],256));
        assert(!w.type_dirty&&!w.transitioning);
        assert(!!original_chicago_fx2_compact_active_bypass(&w)==(type==0));
        if(type) continue;
        for(unsigned i=1;i<=256;++i) {
            for(unsigned n=0;n<i;++n){a[0][n]=(int16_t)(n*43u);a[1][n]=(int16_t)(n*73u);}
            original_chicago_fx2_compact before;
            memcpy(&before,&s,sizeof s);
            assert(original_chicago_fx2_wrapper_tempo(&w,200+(i*64u)%3801u));
            assert(original_chicago_fx2_wrapper_set(&w,1,i&1));
            assert(original_chicago_fx2_wrapper_set(&w,2,i&127));
            assert(original_chicago_fx2_wrapper_set(&w,3,(i*7u)&127));
            if(i%3u==0) original_chicago_fx2_wrapper_reset(&w);
            int16_t kernel[2],mixed[2];
            if(i%5u==0) (void)original_chicago_fx2_wrapper_advance_zero(&w,i,kernel,mixed);
            assert(original_chicago_fx2_wrapper_process(&w,&ws,a[0],a[1],i));
            int32_t tempo=s.tempo_times10;
            s.tempo_times10=before.tempo_times10;
            assert(!memcmp(&s,&before,sizeof s));
            s.tempo_times10=tempo;
            total+=i;
        }
    }
    printf("all 12 compact policies classified; %u varied bypass frames restored byte-exact including prior insert histories\n",total);
    return 0;
}
