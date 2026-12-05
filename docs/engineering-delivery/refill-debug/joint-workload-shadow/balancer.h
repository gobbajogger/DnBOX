#ifndef DNBOX_PREDICTIVE_BALANCER_H
#define DNBOX_PREDICTIVE_BALANCER_H
#include <stdint.h>
enum { PB_A=6, PB_B=10, PB_DEADLINE=259416, PB_MARGIN=2400, PB_OVERHEAD=480 };
/* Durations are 24 MHz ticks. Each arm supplies validated route-specific
 * upper bounds for this span and its commit/ACK cost, plus a lower bound for
 * the complete refill. following_upper covers future spans and the output
 * tail outside this span. Unknown inputs must clear supported. */
struct pb_bound {
    uint32_t core_start[2], render[5], mix[5], tail, lower;
    uint8_t repeats;
};
struct pb_input {
    struct pb_bound arm[2];
    uint32_t spent, following_upper, frame_generation, bound_generation;
    uint8_t stock, allowed, active, supported, guard;
};
static inline uint32_t pb_upper_mask(const struct pb_input *in, unsigned index, unsigned mask)
{
    const struct pb_bound *b = &in->arm[index];
    uint32_t t[2] = { b->core_start[0], b->core_start[1] }, commit = 0;
    if (b->repeats < 3 || !b->lower || b->lower > PB_DEADLINE ||
        b->tail > PB_DEADLINE || t[0] > PB_DEADLINE || t[1] > PB_DEADLINE)
        return UINT32_MAX;
    for (unsigned j = 0; j < 5; ++j) {
        if (b->render[j] > PB_DEADLINE || b->mix[j] > PB_DEADLINE)
            return UINT32_MAX;
        if (!(in->active & (1u << j)))
            continue;
        const unsigned k = (mask >> j) & 1u;
        uint32_t ready = t[k] + b->render[j];
        /* Local render overlaps the other core; ordered commit does not. */
        t[k] = (ready > commit ? ready : commit) + b->mix[j];
        commit = t[k];
    }
    const uint32_t full = (t[0] > t[1] ? t[0] : t[1]) + b->tail +
        in->spent + in->following_upper + PB_OVERHEAD;
    return b->lower <= full ? full : UINT32_MAX;
}
static inline uint32_t pb_upper(const struct pb_input *in, unsigned index)
{
    return pb_upper_mask(in,index,index == 0 ? PB_A : PB_B);
}
static inline unsigned pb_pick(const struct pb_input *in)
{
    const unsigned stock = in->stock;
    if (!in->supported || in->guard || (stock != PB_A && stock != PB_B) ||
        !in->frame_generation || in->frame_generation != in->bound_generation ||
        (in->active & 14u) != 14u || (in->allowed & 14u) != 14u ||
        in->spent > PB_DEADLINE || in->following_upper > PB_DEADLINE)
        return stock;
    const unsigned i = (stock == PB_A) ? 0u : 1u, k = i ^ 1u;
    const uint32_t current = pb_upper(in, i);
    if (current == UINT32_MAX || current <= PB_DEADLINE - PB_MARGIN)
        return stock;
    const uint32_t alternative = pb_upper(in, k);
    if (alternative >= PB_DEADLINE - PB_MARGIN ||
        16u * alternative >= 15u * in->arm[i].lower)
        return stock;
    return k == 0 ? PB_A : PB_B;
}
#endif
