/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
enum {
    S1_PEER_IDLE_LANE_PROVEN = 1u,
    S1_PEER_SINGLE_ACTIVE_S1 = 2u,
    S1_PEER_QUIET_ARRANGEMENT = 4u,
    S1_PEER_ALL_FACTS = 7u
};
/* A well-matched 256-frame live span can keep the ordered lane state
 * updates on C0 and make C1 available for the existing nested voice worker.
 * Mirror accepts either bass bit but never changes independent kit/BREAK jobs. */
static inline unsigned s1_idle_peer_route(unsigned mask, unsigned bass_bits,
                                          unsigned frames, unsigned facts)
{
    return mask && !(mask & (mask - 1u)) && !(mask & ~bass_bits) &&
        frames == 256u && facts == S1_PEER_ALL_FACTS
        ? 0u : mask;
}
