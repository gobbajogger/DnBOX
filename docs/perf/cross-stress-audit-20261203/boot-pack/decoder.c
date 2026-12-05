#include <stddef.h>
#include <stdint.h>
/* Boot codec proof only. The caller must provide nonoverlapping source and
 * output regions within the existing linker-owned mandatory copy ranges. */
int decode(const uint8_t *src, size_t n, uint8_t *dst, size_t bytes)
{
    size_t p=0, q=0;
    while(p<n){
        unsigned t=src[p++];
        size_t count=(t&127u)+1u;
        if(t&128u){
            count+=2u;
            if(n-p<2 || bytes-q<count)return 0;
            size_t back=(size_t)src[p]|((size_t)src[p+1]<<8);
            p+=2;
            if(!back || back>q)return 0;
            for(size_t i=0;i<count;++i){dst[q]=dst[q-back];++q;}
        }else{
            if(n-p<count || bytes-q<count)return 0;
            for(size_t i=0;i<count;++i)dst[q++]=src[p++];
        }
    }
    return q==bytes;
}
