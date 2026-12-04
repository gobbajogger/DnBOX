/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include <stdint.h>
#include "dnbox_native_ble_rx.h"

/* Only TIMER5 calls these hooks. No radio ISR may call MIDI/APC/SysEx hooks. */
struct dnbox_native_ble_timer5_ops {
    int (*put)(void *ctx, uint32_t pkt);  /* midi_in_put: actual FIFO admission */
    int (*apc)(void *ctx, uint32_t pkt);  /* CIN 8/9/B feedback, true if consumed */
    void (*sysex)(void *ctx, const uint8_t *body, unsigned n, int end);
    void (*retire)(void *ctx);            /* clear BLE-only APC state and old TX */
    /* midi_link_check(&ble_link_st, up, 1); true when no marker is pending. */
    int (*link)(void *ctx, int up);
};

struct dnbox_native_ble_timer5 {
    struct dnbox_native_ble_rx codec;
    const struct dnbox_native_ble_timer5_ops *ops;
    void *ctx;
    uint32_t pending_packet;  /* 0 is not a valid output of the MIDI codec */
    uint8_t resetting;
};

static void dnbox_native_ble_timer5_midi(void *ctx, uint32_t pkt, uint16_t ts)
{
    struct dnbox_native_ble_timer5 *t = ctx;
    unsigned cin = pkt & 15u;
    (void)ts; /* DnBOX's existing MIDI FIFO does not store remote time. */
    /* Match legacy APC dispatch: USB-form packet, without source cable bits. */
    if ((cin == 8u || cin == 9u || cin == 11u) &&
        t->ops->apc(t->ctx, pkt & ~0xf0u))
        return;
    t->pending_packet = pkt;
}
static void dnbox_native_ble_timer5_sysex(void *ctx, const uint8_t *p, unsigned n, int end)
{
    struct dnbox_native_ble_timer5 *t = ctx;
    t->ops->sysex(t->ctx, p, n, end);
}
static void dnbox_native_ble_timer5_init(struct dnbox_native_ble_timer5 *t,
                                      const struct dnbox_native_ble_timer5_ops *ops,
                                      void *ctx)
{
    *t = (struct dnbox_native_ble_timer5){0};
    t->ops = ops;
    t->ctx = ctx;
    t->codec.midi = dnbox_native_ble_timer5_midi;
    t->codec.sysex = dnbox_native_ble_timer5_sysex;
    t->codec.ctx = t;
}

/* Called by staging for each epoch change, including overflow with no visible
 * disconnect. Retry the marker, not APC retirement, while the FIFO is full. */
static int dnbox_native_ble_timer5_reset(void *ctx, int connected)
{
    struct dnbox_native_ble_timer5 *t = ctx;
    if (!t->resetting) {
        t->pending_packet = 0;
        dnbox_native_ble_rx_reset(&t->codec);
        t->ops->retire(t->ctx);
        t->resetting = 1;
    }
    if (!t->ops->link(t->ctx, 0))
        return 0;
    if (connected)
        (void)t->ops->link(t->ctx, 1); /* no preceding marker remains pending */
    t->resetting = 0;
    return 1;
}

/* Staging keeps the same head on a false return. Classify once, including
 * codec/APC mutations; only MIDI FIFO admission may be retried. */
static int dnbox_native_ble_timer5_feed(struct dnbox_native_ble_timer5 *t,
                                      uint32_t pkt, uint16_t ts)
{
    if (t->resetting)
        return 0;
    if (!t->pending_packet)
        dnbox_native_ble_rx_feed(&t->codec, pkt, ts);
    if (t->pending_packet && !t->ops->put(t->ctx, t->pending_packet))
        return 0;
    t->pending_packet = 0;
    return 1;
}

#include "native_rx_stage.h"
static int dnbox_native_ble_timer5_event(void *ctx, const dnbox_native_rx_event_t *event)
{
    return dnbox_native_ble_timer5_feed(ctx, event->packet, event->remote_ms);
}
static unsigned dnbox_native_ble_timer5_service(struct dnbox_native_ble_timer5 *t,
                                              dnbox_native_rx_stage_t *stage,
                                              unsigned budget)
{
    return dnbox_native_rx_drain(stage, budget, t, dnbox_native_ble_timer5_reset,
                                dnbox_native_ble_timer5_event);
}
