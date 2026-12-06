#include <stdio.h>
#include "../firmware/src/app/s1_idle_peer_route.h"
int main(void)
{
    /* Symmetric in lane identity; preserve previously selected routes on every reject. */
    unsigned cases=0;
    for (unsigned m=0;m<32;m++)
        for (unsigned idle=0;idle<2;idle++)
            for (unsigned n=1;n<=256;n++)
                for (unsigned facts=0;facts<8;facts++) {
                    unsigned idle_bit=4u<<idle;
                    unsigned actual=s1_idle_peer_route(m,idle_bit,n,facts);
                    unsigned expected=(m==idle_bit && n==256 && facts==7)?0:m;
                    if(actual!=expected){
                        fprintf(stderr,"mask=%u idle=%u span=%u facts=%u expected=%u actual=%u\n",m,idle,n,facts,expected,actual);
                        return 1;
                    }
                    cases++;
                }
    printf("PASS %u exact route and fallback cases\n",cases);
    return 0;
}
