#ifndef DNBOX_ROUTE_909_TRIAL_H
#define DNBOX_ROUTE_909_TRIAL_H
#include <stdint.h>
static inline int dnbox_trial_909(uint32_t cur, uint32_t best,
    uint32_t current, uint32_t next, unsigned frames, unsigned active, unsigned allowed,
    unsigned two_s1, unsigned arp_mask, unsigned guard)
{
    const unsigned pair = cur & ~1u;
    /* Diagnostic release rules are outside this helper. The measured class
     * admits a 909-only move under a live single-ARP workload, not all plans.
     * With stock already selecting a route, don't count a second decision. */
    if (!two_s1 || guard || (arp_mask!=1u && arp_mask!=2u) || frames!=256 ||
        (pair!=6u && pair!=10u) || (cur ^ best)!=1u ||
        (active & 15u)!=15u || ((cur | best) & ~allowed)!=0 ||
        !current || current>259416u || !next || next>=current)
        return 0;
    return 32u*next < 31u*current && 16u*next >= 15u*current;
}
#endif
