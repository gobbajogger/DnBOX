/* SPDX-License-Identifier: GPL-3.0-only */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>

/* Hardware seams only. The included MIDI FIFO and link-end code are
 * extracted verbatim from firmware/src/usb.c by the fixture runner. */
#define FM1_IRQ_TIMER5 123u
#define RING_PUBLISH() ((void)0)
static unsigned masks;
static uint32_t fm1_irq_mask_save(uint32_t irq)
{
    assert(irq == FM1_IRQ_TIMER5);
    return masks++;
}
static void fm1_irq_mask_restore(uint32_t irq, uint32_t saved)
{
    assert(irq == FM1_IRQ_TIMER5 && saved + 1u == masks);
    masks = saved;
}
#include "dnbox_production_usb.inc"

/* Native radio and display/control side effects are observed, not emulated. */
#define X0X_REMOTE_DNR3 1
#define REMOTE_DNR3_FDATA 1
static unsigned retired, apc_events, apc_notify, seen, generic;
static unsigned mmc, dnr_body, dnr_end, dnr_abort, link_seen, link_notify;
static struct { unsigned sysex_drops; } ble_r;
static unsigned smc_ble_role_get(void) { return 0; }
void smk_apc_ble_host_seen(void) { seen++; }
void smk_apc_host_generic(uint8_t ble) { generic += ble; }
void smk_apc_ble_link(uint8_t up, uint8_t notify) {
    link_seen = up;
    link_notify = notify;
}
uint8_t smk_apc_ble_event(uint32_t pkt, uint8_t notify) {
    assert(!(pkt & 0xf0u));
    apc_events++;
    apc_notify = notify;
    return 0;
}
static void smc_mmc_host(uint8_t cmd, uint8_t ble) {
    assert(cmd==1u && ble==1u);
    mmc++;
}
static uint32_t remote_dnr3_call(uint32_t op, uint32_t ptr, uint32_t chunk)
{
    assert(op == 5u);
    (void)ptr; /* PI32 pointer width differs from the test host. */
    uint32_t end=chunk >> 16;
    dnr_body += chunk & 65535u;
    if (end == 65535u) dnr_abort++;
    if (end == 1u) dnr_end++;
    return 0;
}
#include "dnbox_production_ble_sysex.inc"
#include "dnbox_native_ble_app.h"

#ifdef DNBOX_TEST_UPSTREAM_CODEC
#include "ble_midi.h"
static void radio_sink(void *ctx,uint32_t pkt,uint16_t ts)
{
    assert(dnbox_native_rx_put(ctx,pkt,0,ts,ts));
}
static void native_att_sysex(dnbox_native_rx_stage_t *stage,uint32_t first,uint32_t end)
{
    uint8_t bytes[32];
    struct ble_midi_enc enc={0};
    struct ble_midi_dec dec={0};
    ble_midi_enc_begin(&enc,bytes,sizeof bytes);
    assert(ble_midi_enc_add(&enc,first,0)==1);
    assert(ble_midi_enc_add(&enc,end,0)==1);
    assert(ble_midi_dec(&dec,bytes,ble_midi_enc_len(&enc),radio_sink,stage));
}
#endif

#define NOTE1 UINT32_C(0x563c9009)
#define START UINT32_C(0x0000fa0f)
#define STAGED(p) assert(dnbox_native_rx_put(&stage,(p),0,0,0))
#define SERVICE() dnbox_native_ble_app_tick(&app,&stage,8u,1u)
#define BLE_END UINT32_C(0x10)

static void tx_retire(void *ctx)
{
    assert(ctx == &retired);
    retired++;
}
static uint32_t consume(void)
{
    assert(mi_w != mi_r);
    return midi_in_q[mi_r++ % MQ];
}
static void fill(uint32_t seed)
{
    while (mi_w-mi_r < MQ)
        assert(midi_in_put(seed));
}
static void flush(void)
{
    while (mi_w != mi_r)
        (void)consume();
}
int main(void)
{
    struct dnbox_native_ble_app app;
    dnbox_native_rx_stage_t stage;
    dnbox_native_rx_init(&stage);
    dnbox_native_ble_app_init(&app,tx_retire,&retired);
    dnbox_native_rx_state(&stage,1);
    assert(SERVICE()==0 && retired==1u && link_seen && link_notify);
    fill(0x2020b00bu); /* USB CCs */
    STAGED(START);
    assert(SERVICE()==1 && mi_w-mi_r==MQ);  /* protected Start displaces CC */
    for (unsigned i=0;i<MQ-1u;i++)
        assert(consume()==0x2020b00bu);
    assert(consume()==(START|0x10u));

    /* Ordinary Bluetooth Note On cannot displace USB notes. Its APC call
     * happens once, then production FIFO admission is retried. */
    fill(0x50309009u);
    STAGED(NOTE1);
    assert(!SERVICE() && !SERVICE() && apc_events==1u && apc_notify);
    assert(consume()==0x50309009u);
    assert(SERVICE()==1 && apc_events==1u && mi_w-mi_r==MQ);
    assert(midi_in_q[(mi_w-1u)%MQ]==(NOTE1|0x10u));
    flush();

    /* Real SysEx switch parses device inquiry and MMC, and forwards framing
     * to the DNR3 bridge once. A link cut retires a partial frame and reply. */
#ifdef DNBOX_TEST_UPSTREAM_CODEC
    native_att_sysex(&stage,0x7f7ef004u,0xf7010607u);
#else
    STAGED(0x7f7ef004u); STAGED(0xf7010607u);
#endif
    assert(SERVICE()==2 && ble_sx_reply==1u && seen==1u && dnr_body==4u && dnr_end==1u);
#ifdef DNBOX_TEST_UPSTREAM_CODEC
    native_att_sysex(&stage,0x7f7ff004u,0xf7010607u);
#else
    STAGED(0x7f7ff004u); STAGED(0xf7010607u);
#endif
    assert(SERVICE()==2 && mmc==1u && dnr_body==8u && dnr_end==2u);
    STAGED(0x007ef004u);
    assert(SERVICE()==1 && ble_sx_n==2u && dnr_body==10u);
    fill(0x40318008u); /* only protected USB releases */
    STAGED(NOTE1);
    assert(!SERVICE() && apc_events==2u);
    dnbox_native_rx_state(&stage,0);
    dnbox_native_rx_state(&stage,1);
    STAGED(START);
    assert(!SERVICE() && !SERVICE() && !link_seen && retired==2u);
    assert(dnr_abort==1u && ble_sx_reply==0u && ble_sx_n==0u);
    assert(consume()==0x40318008u);
    assert(!SERVICE()); /* only slot admits the link end; Start now waits */
    assert(midi_in_q[(mi_w-1u)%MQ]==BLE_END && link_seen);
    assert(consume()==0x40318008u);
    assert(SERVICE()==1 && apc_events==2u);
    for (unsigned i=0;i<MQ-2u;i++)
        assert(consume()==0x40318008u);
    assert(consume()==BLE_END && consume()==(START|0x10u));
    assert(mi_w==mi_r && masks==0u && !generic);
    assert(ble_sx_ch==0x7fu && mi_epoch==1u && !midi_out_q[0] && !mo_w && !mo_r);
    puts("production MIDI FIFO and BLE SysEx: protected transport, cached retry, reconnect order, DNR3, inquiry and MMC pass");
}
