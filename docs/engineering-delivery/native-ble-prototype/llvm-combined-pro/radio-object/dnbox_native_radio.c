/* SPDX-License-Identifier: GPL-3.0-only */
#include <stdint.h>
#define BLE_API static
#define BLE_DEVICE_NAME "DnBOX"
#define BLE_CENTRAL 0
#define BLE_DIAG 0
#define BLE_LL_MAX_OCTETS 27u
#define BLE_BARRIER() __asm__ volatile("" ::: "memory")
#define RING_PUBLISH() BLE_BARRIER()
#define BLE_DMA_MEMORY __attribute__((section(".pool"), aligned(4)))
#define FM1_RF_CAL_MEMORY __attribute__((section(".pool")))
#define BLE_RF_RES __attribute__((section(".native_ble_rf")))
/* Force the current attributed BSP's raw program into this section without
 * changing bytes. ChoralRoot captures the same 5,795-byte format-3 table. */
#include "ble/ble_stack.c"

extern int dnbox_native_radio_tx_peek(uint32_t *packet, uint32_t *at_ms);
extern void dnbox_native_radio_tx_pop(void);
extern void dnbox_native_radio_rx(uint32_t packet, uint16_t ts, uint16_t last);
extern void dnbox_native_radio_state(int connected, int notifying);
BLE_API int ble_app_midi_peek(uint32_t *packet, uint32_t *at_ms)
{ return dnbox_native_radio_tx_peek(packet, at_ms); }
BLE_API void ble_app_midi_pop(void) { dnbox_native_radio_tx_pop(); }
BLE_API void ble_app_midi_in(uint32_t packet, uint16_t ts, uint16_t last)
{ dnbox_native_radio_rx(packet, ts, last); }
BLE_API void ble_app_state(void)
{ dnbox_native_radio_state(ble_connected(), ble_midi_ready()); }

/* Both calls are boot-only: before TIMER5/audio start and before vector RAM
 * protection. DnBOX owns board supplies, TIMER4 start and boot-loop guard.
 * Safe Mode and a failed power/trim gate must never call start. */
void dnbox_native_radio_attach(void)
{
    ble_hw_wl82_attach();
    fm1_ble_crumb_boot();
}
void dnbox_native_radio_start(const uint8_t addr[6], uint8_t random)
{
    static const struct ble_rf_trims trim = {{0x0B,0x0B},{1,7,4,7,11,1,7},{0},{0}};
    uint32_t saved = fm1_icfg();
    fm1_irq_off();
    fm1_rf_cal_on = 1;
    ble_hw_wl82_start(&trim);
    ble_init(addr, random);
    ble_enable(1);
    fm1_ble_irqs_hold(0);
    fm1_icfg_set(saved);
}
/* Main owns calls, with radio's two same-priority IRQs held locally until
 * the LL update is done. Disabling leaves vectors, remote radio driver and
 * ISR storage installed so asynchronous termination can finish. */
void dnbox_native_radio_enable(int enabled)
{
    uint32_t saved = fm1_icfg();
    fm1_irq_off();
    fm1_ble_irqs_hold(1);
    fm1_icfg_set(saved);
    ble_enable(enabled);
    fm1_irq_off();
    fm1_ble_irqs_hold(0);
    fm1_icfg_set(saved);
}
