/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
enum {
    S1_PEER_IDLE_LANE_PROVEN = 1u,
    S1_PEER_SINGLE_ACTIVE_S1 = 2u,
    S1_PEER_QUIET_ARRANGEMENT = 4u,
    S1_PEER_ALL_FACTS = 7u
};
/* A well-matched 256-frame live span can keep the idle lane's ordered state
 * update on C0 and make C1 available for the existing nested voice worker.
 * Mirror accepts either bass bit but never changes independent kit/BREAK jobs. */
static inline unsigned s1_idle_peer_route(unsigned mask, unsigned idle_bit,
                                          unsigned frames, unsigned facts)
{
    return mask && mask == idle_bit && frames == 256u && facts == S1_PEER_ALL_FACTS
        ? 0u : mask;
}
