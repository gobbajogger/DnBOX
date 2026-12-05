/* SPDX-License-Identifier: GPL-3.0-only */
#include "native_rx_stage.h"
#include "dnbox_native_ble_rx.h"
#include <assert.h>
#include <stdio.h>

struct fixture {
    struct dnbox_native_ble_rx rx;
    unsigned resets, n, aborts, releases;
    int block_reset, block_midi, connected, held;
    uint32_t pkt, at, remote;
};
static void got_midi(void *ctx, uint32_t pkt, uint16_t remote)
{
    struct fixture *f = ctx;
    assert(f->connected && (pkt & 0xf0u) == 0x10u);
    f->n++;
    f->pkt = pkt;
    f->remote = remote;
    if ((pkt & 15) == 9) f->held = 1;
}
static void got_sysex(void *ctx, const uint8_t *body, unsigned n, int end)
{
    struct fixture *f = ctx;
    (void)body;
    (void)n;
    if (end == -1) f->aborts++;
}
static int reset(void *ctx, int connected)
{
    struct fixture *f = ctx;
    f->resets++;
    dnbox_native_ble_rx_reset(&f->rx);
    if (f->block_reset) return 0;
    if (f->held) {
        f->held = 0;
        f->releases++;
    }
    f->connected = connected;
    return 1;
}
static int midi(void *ctx, const dnbox_native_rx_event_t *e)
{
    struct fixture *f = ctx;
    if (f->block_midi) return 0;
    dnbox_native_ble_rx_feed(&f->rx, e->packet, e->remote_ms);
    f->at = e->at_ms;
    return 1;
}
#define NOTE 0x563c9009u
#define RT 0x0000f80fu
#define SX 0x0001f004u
#define DRAIN(n) dnbox_native_rx_drain(&s,(n),&f,reset,midi)
#define PUT(pkt) dnbox_native_rx_put(&s,(pkt),2u,8191u,1u)
int main(void)
{
    dnbox_native_rx_stage_t s;
    struct fixture f = {0};
    f.rx.ctx = &f;
    f.rx.midi = got_midi;
    f.rx.sysex = got_sysex;
    dnbox_native_rx_init(&s);
    assert(!PUT(NOTE) && !DRAIN(1) && !f.resets);
    dnbox_native_rx_state(&s, 1);
    assert(PUT(NOTE) && PUT(SX));
    f.block_midi = 1;
    assert(!DRAIN(2) && !f.n && f.connected);
    f.block_midi = 0;
    assert(DRAIN(1) == 1 && f.n == 1 && f.held);
    assert(f.pkt == (NOTE|0x10u) && f.remote == 8191u && f.at == 0u);
    assert(DRAIN(1) == 1 && f.rx.sysex_open);
    assert(PUT(NOTE)); /* stale packet from the old link */
    dnbox_native_rx_state(&s, 0);
    assert(!PUT(NOTE));
    dnbox_native_rx_state(&s, 1);
    assert(PUT(RT));
    f.block_reset = 1;
    assert(!DRAIN(10) && f.aborts == 1 && f.n == 1 && f.held);
    f.block_reset = 0;
    assert(DRAIN(1) == 1 && f.n == 2 && f.pkt == (RT|0x10u));
    assert(f.releases == 1 && !f.held);
    assert(PUT(NOTE) && DRAIN(1) == 1 && f.held);
    for (unsigned i=0; i<DNBOX_NATIVE_RX_CAP; ++i) assert(PUT(NOTE));
    assert(!PUT(RT)); /* overflow revokes epoch, no queued notes may survive */
    assert(!DRAIN(1) && !f.held && f.releases == 2);
    assert(PUT(RT)); /* fresh packet remains valid after stale backlog */
    assert(!DRAIN(DNBOX_NATIVE_RX_CAP - 1) && f.n == 3);
    assert(DRAIN(1) == 1 && f.pkt == (RT|0x10u));
    dnbox_native_rx_state(&s,0);
    assert(!DRAIN(0) && !f.connected);
    atomic_store(&s.head, UINT32_MAX);
    atomic_store(&s.tail, UINT32_MAX);
    atomic_store(&s.link, UINT32_MAX - 1u);
    s.applied = UINT32_MAX - 1u;
    dnbox_native_rx_state(&s,1);
    assert(PUT(NOTE) && DRAIN(1) == 1 && f.held);
    assert(atomic_load(&s.head) == 0 && atomic_load(&s.tail) == 0);
    puts("native BLE staging: backpressure, stale epochs, disconnect, overflow, SysEx abort, held-note release and wraps pass");
}
