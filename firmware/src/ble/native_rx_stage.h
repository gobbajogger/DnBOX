/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef DNBOX_NATIVE_RX_STAGE_H
#define DNBOX_NATIVE_RX_STAGE_H

#include <stdatomic.h>
#include <stdint.h>

/* Native BLE RX IRQ -> TIMER5, on core 0. Only the radio IRQ owner may call
 * state/put; it must not nest itself. TIMER5 may preempt that owner, never
 * the reverse. Initialize before enabling either IRQ. No caller may mutate
 * the queue from main, audio, or a different core. */
#define DNBOX_NATIVE_RX_CAP 16u
_Static_assert((DNBOX_NATIVE_RX_CAP & (DNBOX_NATIVE_RX_CAP - 1u)) == 0u,
               "native BLE ring capacity must be a power of two");
_Static_assert(sizeof(unsigned) == sizeof(uint32_t) && ATOMIC_INT_LOCK_FREE == 2,
               "native BLE staging needs lock-free 32-bit atomics");

typedef struct {
    uint32_t packet, at_ms, link;
    uint16_t remote_ms;
} dnbox_native_rx_event_t;

typedef struct {
    _Atomic unsigned head, tail, link;
    unsigned applied;  /* TIMER5-only. Packed link: generation in bits 31:1, connected in bit 0. */
    dnbox_native_rx_event_t event[DNBOX_NATIVE_RX_CAP];
} dnbox_native_rx_stage_t;

static inline void dnbox_native_rx_init(dnbox_native_rx_stage_t *s)
{
    atomic_init(&s->head, 0);
    atomic_init(&s->tail, 0);
    atomic_init(&s->link, 0);
    s->applied = 0;
}

static inline void dnbox_native_rx_state(dnbox_native_rx_stage_t *s, int connected)
{
    unsigned link = atomic_load_explicit(&s->link, memory_order_relaxed);
    unsigned up = !!connected;
    if ((link & 1u) != up)
        atomic_store_explicit(&s->link, ((link + 2u) & ~1u) | up, memory_order_release);
}

static inline int dnbox_native_rx_put(dnbox_native_rx_stage_t *s, uint32_t packet,
                                      uint32_t now_ms, uint16_t ts, uint16_t last_ts)
{
    unsigned link = atomic_load_explicit(&s->link, memory_order_relaxed);
    if (!(link & 1u)) return 0;
    unsigned w = atomic_load_explicit(&s->head, memory_order_relaxed);
    unsigned r = atomic_load_explicit(&s->tail, memory_order_acquire);
    if (w - r == DNBOX_NATIVE_RX_CAP) {
        /* MIDI ingress may have missed a note-off. Invalidate staged data and
         * ask TIMER5 to release old held notes before accepting this link again. */
        atomic_store_explicit(&s->link, link + 2u, memory_order_release);
        return 0;
    }
    uint32_t back = ((uint32_t)last_ts - ts) & 0x1fffu;
    s->event[w & (DNBOX_NATIVE_RX_CAP - 1u)] =
        (dnbox_native_rx_event_t){packet, now_ms - (back < 1000u ? back : 0u), link, (uint16_t)(ts & 0x1fffu)};
    atomic_store_explicit(&s->head, w + 1u, memory_order_release);
    return 1;
}

/* RESET must retire old-link state (notes, feedback and SysEx) before exposing
 * the final connected state. Return 0 while old-note release is backpressured;
 * even disconnect/reconnect between ticks cannot bypass this fence. DROP
 * stale events without waiting for RESET; MIDI rejection leaves the head in
 * order to retry. Budget bounds inspected packets, including stale packets. */
static inline unsigned dnbox_native_rx_drain(
    dnbox_native_rx_stage_t *s, unsigned budget, void *ctx,
    int (*reset)(void *, int), int (*midi)(void *, const dnbox_native_rx_event_t *))
{
    unsigned link = atomic_load_explicit(&s->link, memory_order_acquire);
    unsigned r = atomic_load_explicit(&s->tail, memory_order_relaxed);
    unsigned w = atomic_load_explicit(&s->head, memory_order_acquire);
    unsigned sent = 0;
    if (s->applied != link && reset(ctx, !!(link & 1u)))
        s->applied = link;
    for (; r != w && budget; --budget, ++r) {
        const dnbox_native_rx_event_t *e = &s->event[r & (DNBOX_NATIVE_RX_CAP - 1u)];
        if (e->link != link || !(link & 1u)) continue;
        if (s->applied != link || !midi(ctx, e)) break;
        ++sent;
    }
    atomic_store_explicit(&s->tail, r, memory_order_release);
    return sent;
}
#endif
