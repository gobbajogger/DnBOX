/* SPDX-License-Identifier: GPL-3.0-only */
#include <stdio.h>
#include "smk_contact_pending.h"
#include "s1_idle_peer_route.h"
int main(void)
{
    volatile uint8_t states[37];
    unsigned n=0, failed=0;
    for (unsigned index=0; index<37; ++index)
        for (unsigned state=0; state<4; ++state)
            for (unsigned bg=0; bg<4; ++bg)
                for (unsigned len=0; len<=37; ++len) {
                    for (unsigned k=0;k<37;++k) states[k]=(uint8_t)bg;
                    states[index]=(uint8_t)state;
                    const int expected=(index<len && state==1) || (bg==1 && len>(index<len?1u:0u));
                    const int got=smk_contact_pending(states,len);
                    if (got!=expected) {if (failed<4) fprintf(stderr,"i=%u state=%u bg=%u len=%u: got %d expected %d\n",index,state,bg,len,got,expected); ++failed;}
                    ++n;
                }
    for (unsigned jobs=0; jobs<32; ++jobs)
        for (unsigned facts=0; facts<16; ++facts)
            for (unsigned frames=0; frames<=257; ++frames) {
                unsigned expected=(jobs==4 || jobs==8) && frames==256 && facts==S1_PEER_ALL_FACTS ? 0u : jobs;
                unsigned got=s1_idle_peer_route(jobs,12u,frames,facts);
                if (got!=expected) {
                    if (failed<4) fprintf(stderr,"mask=%u frames=%u facts=%u got=%u expected=%u\n",jobs,frames,facts,got,expected);
                    ++failed;
                }
                ++n;
            }
    printf("%u cases, %u failures\n",n,failed);
    return failed?1:0;
}
