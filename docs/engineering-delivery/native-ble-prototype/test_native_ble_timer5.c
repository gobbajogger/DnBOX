/* SPDX-License-Identifier: GPL-3.0-only */
#include "dnbox_native_ble_timer5.h"
#include <assert.h>
#include <stdio.h>

#define NOTE 0x563c9009u
#define RT 0x0000f80fu
#define SX 0x0201f004u
#define SX_END 0x0000f705u
#define BLE_END 0x10u

struct test {
    unsigned attempts, apc, orders, aborts, bodies, eoms, retires, state;
    int full, consume_apc;
    uint32_t order[16];
};
static int put(void *ctx, uint32_t pkt)
{
    struct test *f = ctx;
    f->attempts++;
    if (f->full) return 0;
    assert(f->orders < 16);
    f->order[f->orders++] = pkt;
    return 1;
}
static int apc(void *ctx, uint32_t pkt)
{
    struct test *f = ctx;
    assert(!(pkt & 0xf0u));
    f->apc++;
    return f->consume_apc;
}
static void sysex(void *ctx, const uint8_t *body, unsigned n, int end)
{
    struct test *f = ctx;
    f->bodies += n;
    if (n) assert(body[0] == 1u && body[1] == 2u && n == 2u);
    if (end == -1) f->aborts++;
    if (end == 1) f->eoms++;
}
static void retire(void *ctx) { ((struct test *)ctx)->retires++; }
/* The same pending-bit and free-space contract as usb.c midi_link_check.
 * Distinct mock hook: no production USB or render code is linked. */
static int link(void *ctx, int up)
{
    struct test *f = ctx;
    unsigned v = (f->state & 2u) | (((f->state & 1u) && !up) ? 2u : 0u);
    if ((v & 2u) && !f->full) {
        f->order[f->orders++] = BLE_END;
        v = 0;
    }
    f->state = v | !!up;
    return !(v & 2u);
}
static const struct dnbox_native_ble_timer5_ops ops = {
    put, apc, sysex, retire, link
};
#define FEED(p) dnbox_native_ble_timer5_feed(&t,(p),0)
#define RESET(up) dnbox_native_ble_timer5_reset(&t,(up))
int main(void)
{
    struct dnbox_native_ble_timer5 t;
    struct test f = {0};
    dnbox_native_ble_timer5_init(&t,&ops,&f);
    assert(RESET(1) && f.state == 1 && f.orders == 0);
    f.full = 1;
    assert(!FEED(NOTE) && !FEED(NOTE) && f.apc == 1 && f.attempts == 2);
    f.full = 0;
    assert(FEED(NOTE) && f.apc == 1 && f.attempts == 3 && f.order[0] == (NOTE|0x10u));
    f.consume_apc = 1;
    assert(FEED(NOTE) && f.apc == 2 && f.attempts == 3);
    f.consume_apc = 0;
    assert(FEED(SX) && f.bodies == 2);
    f.full = 1;
    assert(!FEED(RT) && !FEED(RT) && f.aborts == 0 && f.bodies == 2);
    assert(!RESET(1) && f.state == 2 && f.aborts == 1 && f.retires == 2);
    assert(!RESET(1) && !FEED(NOTE) && f.retires == 2 && f.aborts == 1);
    f.full = 0;
    assert(RESET(1) && f.state == 1 && f.order[1] == BLE_END);
    assert(FEED(SX_END) && !f.eoms); /* old fragment must not be resumed */
    assert(FEED(NOTE) && f.order[2] == (NOTE|0x10u)); /* no old cached RT */
    assert(FEED(SX) && FEED(RT) && FEED(SX_END) && f.eoms == 1);
    assert(f.order[3] == (RT|0x10u));
    assert(RESET(0) && f.state == 0 && f.orders == 5 && f.order[4] == BLE_END);
    /* Actual IRQ staging: old blocked NOTE may never replay APC or cross
     * the BLE end marker into the new epoch. Cross the epoch while FIFO full. */
    f = (struct test){0};
    dnbox_native_ble_timer5_init(&t,&ops,&f);
    dnbox_native_rx_stage_t stage;
    dnbox_native_rx_init(&stage);
    dnbox_native_rx_state(&stage,1);
    assert(dnbox_native_rx_put(&stage,NOTE,12,8,8));
    f.full = 1;
    assert(!dnbox_native_ble_timer5_service(&t,&stage,4) && f.apc == 1);
    assert(!dnbox_native_ble_timer5_service(&t,&stage,4) && f.apc == 1);
    dnbox_native_rx_state(&stage,0);
    dnbox_native_rx_state(&stage,1);
    assert(dnbox_native_rx_put(&stage,RT,12,8,8));
    assert(!dnbox_native_ble_timer5_service(&t,&stage,4) && f.state == 2 && !f.orders);
    f.full = 0;
    assert(dnbox_native_ble_timer5_service(&t,&stage,4) == 1 && f.apc == 1);
    assert(f.orders == 2 && f.order[0] == BLE_END && f.order[1] == (RT|0x10u));
    puts("native BLE Timer5: APC once, cached retries, exactly-once SysEx, BLE-only FIFO marker and reconnect pass");
}
