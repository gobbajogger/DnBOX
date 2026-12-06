/* SPDX-License-Identifier: GPL-3.0-only
 * Scratch native peripheral binding: does not authorize RF start. */
#include "app/plat.h"
#include "fm1_ble.h"
extern int smc_ble_role_get(void);
extern void smc_mmc_host(uint8_t cmd,uint8_t src);
extern void dnbox_native_radio_attach(void);
extern void dnbox_native_radio_start(const uint8_t addr[6],uint8_t random);
extern uint32_t _dnbox_native_ram_start[],_dnbox_native_ram_end[];
#define NB_RAM __attribute__((section(".native_ble_app")))
#define NB_TX 32u
static struct { uint8_t blocked; } ble_guard NB_RAM;
static struct {
    uint32_t sysex_drops;
} ble_r NB_RAM; /* same diagnostic field consumed by the shared parser */
static dnbox_native_rx_stage_t native_stage NB_RAM;
static volatile uint8_t nb_notifying NB_RAM, nb_connected NB_RAM, nb_want NB_RAM, nb_ready NB_RAM;
static uint16_t nb_epoch NB_RAM;
static volatile uint32_t nb_w NB_RAM, nb_r NB_RAM;
static struct { uint32_t packet, at; } nb_queue[NB_TX] NB_RAM;
#if DNBOX_DIAG_NATIVE_BLE_VIRTUAL
static volatile uint8_t nb_emulator_peripheral NB_RAM;
#endif
static __attribute__((noinline)) int nb_central_role(void)
{
#if DNBOX_DIAG_NATIVE_BLE_VIRTUAL
    if (nb_emulator_peripheral)
        return 0;
#endif
    return smc_ble_role_get();
}
static volatile uint8_t nb_rf_authorized; /* no writer in this ELF; RF start is locked out */
void dnbox_native_radio_irq_attach(uint32_t n,void (*h)(void),uint32_t prio)
{
    fm1_irq_attach(n,h,prio);
}
void dnbox_native_radio_rx(uint32_t packet,uint16_t ts,uint16_t last)
{
    (void)dnbox_native_rx_put(&native_stage,packet,fm1_ms,ts,last);
}
void dnbox_native_radio_state(int connected,int notifying)
{
    if (nb_connected != !!connected)
        nb_epoch++;
    nb_connected=!!connected;
    nb_notifying=!!notifying && nb_connected;
    dnbox_native_rx_state(&native_stage,connected);
}
