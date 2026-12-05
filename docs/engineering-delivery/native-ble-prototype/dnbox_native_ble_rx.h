/* SPDX-License-Identifier: GPL-3.0-only
 * Host-checked candidate ingress for the native BLE-MIDI packet codec.
 * Call from the DnBOX MIDI service, NOT a radio IRQ. The IRQ-to-service
 * mailbox, hardware initialization and transmit side are separate requirements.
 */
#pragma once
#include <stdint.h>

struct dnbox_native_ble_rx {
    uint8_t sysex_open;
    void (*midi)(void *ctx, uint32_t cable1, uint16_t remote_ms);
    void (*sysex)(void *ctx, const uint8_t *body, unsigned count, int end);
    void *ctx;
};

/* Abort before a role change, disconnect, or observable RX queue drop. */
static void dnbox_native_ble_rx_reset(struct dnbox_native_ble_rx *r)
{
    if (r->sysex_open) {
        r->sysex_open = 0;
        r->sysex(r->ctx, 0, 0, -1);
    }
}

/* The upstream BLE codec calls its sink with USB-MIDI event packets on
 * cable 0. Keep real time in-band, but pass SysEx framing to DnBOX's
 * existing stream parser as body bytes plus end/abort, not MIDI queue data. */
static void dnbox_native_ble_rx_feed(void *ctx, uint32_t pkt, uint16_t ts)
{
    struct dnbox_native_ble_rx *r = ctx;
    unsigned cin = pkt & 15u;
    uint8_t b[3] = {(uint8_t)(pkt >> 8), (uint8_t)(pkt >> 16), (uint8_t)(pkt >> 24)};
    unsigned n = cin == 4u ? 3u : (cin >= 5u && cin <= 7u ? cin - 4u : 0u);
    unsigned first = 0, end = cin != 4u;
    if (cin == 15u && b[0] >= 0xf8u) {
        r->midi(r->ctx, (pkt & ~0xf0u) | 0x10u, ts & 0x1fffu);
        return;
    }
    if (n && !(cin == 5u && b[0] == 0xf6u)) {
        if (b[0] == 0xf0u) {
            dnbox_native_ble_rx_reset(r);
            r->sysex_open = 1;
            first = 1;
        }
        if (!r->sysex_open)
            return;
        if (end) {
            if (b[n - 1u] != 0xf7u) {
                dnbox_native_ble_rx_reset(r);
                return;
            }
            --n;
        }
        for (unsigned i = first; i < n; ++i) {
            if (b[i] & 0x80u) {
                dnbox_native_ble_rx_reset(r);
                return;
            }
        }
        if (end) r->sysex_open = 0;
        if (n > first || end) r->sysex(r->ctx, b + first, n - first, end ? 1 : 0);
        return;
    }
    dnbox_native_ble_rx_reset(r);
    if ((cin >= 8u && cin <= 14u && (b[0] >> 4) == cin) ||
        (cin == 2u && (b[0] == 0xf1u || b[0] == 0xf3u)) ||
        (cin == 3u && b[0] == 0xf2u) || (cin == 5u && b[0] == 0xf6u))
        r->midi(r->ctx, (pkt & ~0xf0u) | 0x10u, ts & 0x1fffu);
}
