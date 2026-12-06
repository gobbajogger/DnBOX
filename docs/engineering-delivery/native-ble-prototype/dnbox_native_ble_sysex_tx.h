/* SPDX-License-Identifier: GPL-3.0-only
 * Nonblocking SysEx packet framing for the candidate native BLE transport.
 * The caller owns body until the final pop or disconnect. Peek is replayable
 * until a slot is accepted by the codec. Transport queue/epoch are separate.
 */
#pragma once
#include <stdint.h>

struct dnbox_native_ble_sysex_tx {
    const uint8_t *body;
    uint16_t length, offset;
};

static int dnbox_native_ble_sysex_tx_begin(struct dnbox_native_ble_sysex_tx *tx,
                                           const uint8_t *body, unsigned length)
{
    if (tx->length || (length && !body) || length > UINT16_MAX - 2u)
        return 0;
    for (unsigned i = 0; i < length; ++i)
        if (body[i] & 0x80u) return 0;
    tx->body = body;
    tx->length = (uint16_t)(length + 2u);
    tx->offset = 0;
    return 1;
}

static int dnbox_native_ble_sysex_tx_peek(const struct dnbox_native_ble_sysex_tx *tx, uint32_t *pkt)
{
    unsigned left = tx->length - tx->offset;
    if (!left) return 0;
    const unsigned n = left > 3u ? 3u : left;
    *pkt = left > 3u ? 4u : 4u + n;
    for (unsigned i = 0; i < n; ++i) {
        const unsigned j = tx->offset + i;
        const unsigned byte = j == 0u ? 0xf0u : j == tx->length - 1u ? 0xf7u : tx->body[j - 1u];
        *pkt |= (uint32_t)byte << (8u + 8u * i);
    }
    return 1;
}

static void dnbox_native_ble_sysex_tx_abort(struct dnbox_native_ble_sysex_tx *tx)
{
    tx->body = 0;
    tx->length = tx->offset = 0;
}

static void dnbox_native_ble_sysex_tx_pop(struct dnbox_native_ble_sysex_tx *tx)
{
    if (tx->length - tx->offset <= 3)
        dnbox_native_ble_sysex_tx_abort(tx);
    else
        tx->offset += 3u;
}
