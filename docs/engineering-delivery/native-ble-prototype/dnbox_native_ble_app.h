/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include "dnbox_native_ble_timer5.h"

/* Experimental RX binding, included only after the owning usb.c/ble.c
 * definitions. Do not enable beside the legacy BLE writer; the normal
 * USB/TRS queue is still written only in Timer5. The central mode and
 * native radio/notification transport are deliberately not supplied here. */
struct dnbox_native_ble_app {
    struct dnbox_native_ble_timer5 t5;
    void (*retire_tx)(void *);
    void *tx_ctx;
    uint8_t link;
    uint8_t notify;
};
static int dnbox_app_put(void *ctx, uint32_t packet)
{
    (void)ctx;
    return midi_in_put(packet);
}
static int dnbox_app_apc(void *ctx, uint32_t packet)
{
    struct dnbox_native_ble_app *a=ctx;
    return smk_apc_ble_event(packet,a->notify);
}
static void dnbox_app_sysex(void *ctx,const uint8_t *body,unsigned n,int end)
{
    (void)ctx;
    /* The legacy stream parser only appends bodies on end==0. The native
     * codec supplies the last data bytes together with a positive end. */
    if (n && end >= 0)
        ble_sysex_in(body,n,0,0);
    if (end)
        ble_sysex_in(0,0,end,0);
}
static int dnbox_app_link(void *ctx,int up)
{
    struct dnbox_native_ble_app *a=ctx;
    midi_link_check(&a->link,(uint32_t)!!up,1u);
    return !(a->link & 2u);
}
static void dnbox_app_retire(void *ctx)
{
    struct dnbox_native_ble_app *a=ctx;
    ble_sx_reply=ble_sx_n=ble_sx_over=0;
    smk_apc_ble_link(0,0);
    a->retire_tx(a->tx_ctx);
}
static const struct dnbox_native_ble_timer5_ops dnbox_app_ops = {
    dnbox_app_put, dnbox_app_apc, dnbox_app_sysex, dnbox_app_retire, dnbox_app_link
};
static void dnbox_native_ble_app_init(struct dnbox_native_ble_app *a,
                                     void (*retire_tx)(void *), void *tx_ctx)
{
    *a=(struct dnbox_native_ble_app){0};
    a->retire_tx=retire_tx;
    a->tx_ctx=tx_ctx;
    dnbox_native_ble_timer5_init(&a->t5,&dnbox_app_ops,a);
}
/* Notify is the current native subscription, sampled by the Timer5 caller. */
static unsigned dnbox_native_ble_app_tick(struct dnbox_native_ble_app *a,
                                          dnbox_native_rx_stage_t *stage,
                                          unsigned budget,uint8_t notify)
{
    a->notify=!!notify;
    unsigned n=dnbox_native_ble_timer5_service(&a->t5,stage,budget);
    uint8_t up=(uint8_t)(a->link & 1u);
    smk_apc_ble_link(up, (uint8_t)(up && a->notify));
    return n;
}
