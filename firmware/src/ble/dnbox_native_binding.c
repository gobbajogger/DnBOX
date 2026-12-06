/* SPDX-License-Identifier: GPL-3.0-only
 * Source-isolated native peripheral link probe; no shipping defaults. */
#include "ble/native_rx_stage.h"
#include "ble/native_ble_link.h"
#include "ble/native_ble_legacy_parser.inc"
#include "ble/dnbox_native_ble_app.h"
#include "ble/dnbox_native_ble_sysex_tx.h"
#if DNBOX_DIAG_NATIVE_BLE_VIRTUAL
#include "dnbox_native_emu_gate.h"
#endif
static struct dnbox_native_ble_app native_app NB_RAM;
static struct dnbox_native_ble_sysex_tx native_sx NB_RAM;
static volatile unsigned nb_which NB_RAM;
static uint32_t nb_sx_at NB_RAM;
static uint8_t nb_body[4100] NB_RAM;

int dnbox_native_radio_tx_peek(uint32_t *packet,uint32_t *at)
{
    const uint32_t irq=fm1_irq_mask_save(FM1_IRQ_TIMER5);
    nb_which=0;
    if (nb_notifying) {
        if (dnbox_native_ble_sysex_tx_peek(&native_sx,packet)) {
            *at=nb_sx_at;
            nb_which=1;
        } else if (nb_w!=nb_r) {
            RING_PUBLISH();
            *packet=nb_queue[nb_r%NB_TX].packet; *at=nb_queue[nb_r%NB_TX].at;
            nb_which=2;
        }
    }
    const int ready=nb_which!=0;
    fm1_irq_mask_restore(FM1_IRQ_TIMER5,irq);
    return ready;
}
void dnbox_native_radio_tx_pop(void)
{
    const uint32_t irq=fm1_irq_mask_save(FM1_IRQ_TIMER5);
    if (nb_which==1)
        dnbox_native_ble_sysex_tx_pop(&native_sx);
    else if (nb_which==2)
        nb_r++;
    nb_which=0;
    fm1_irq_mask_restore(FM1_IRQ_TIMER5,irq);
}
static void nb_tx_retire(void *ctx)
{
    (void)ctx;
    nb_which=0;
    nb_r=nb_w;
    dnbox_native_ble_sysex_tx_abort(&native_sx);
}
static int nb_tx_start(const uint8_t *m,unsigned n)
{
    if (!nb_notifying || n<2 || n>sizeof nb_body+2u || m[0]!=0xF0u || m[n-1]!=0xF7u || native_sx.length)
        return 0;
    /* Main disables interrupts for DNR3 reply; Timer5 can preempt both radio IRQs. */
    memcpy(nb_body,m+1,n-2u);
    nb_sx_at=fm1_ms;
    return dnbox_native_ble_sysex_tx_begin(&native_sx,nb_body,n-2u);
}
#include "ble/native_ble_legacy_reply.inc"

static void ble_out(uint32_t packet)
{
    uint32_t w=nb_w;
    if (!nb_notifying || nb_central_role() || w-nb_r>=NB_TX)
        return;
    nb_queue[w%NB_TX].packet=packet;
    nb_queue[w%NB_TX].at=fm1_ms;
    RING_PUBLISH();
    nb_w=w+1u;
}
static int ble_native_pulse_pair(uint32_t a,uint32_t b)
{
    if (!nb_notifying || nb_central_role() || nb_w-nb_r>NB_TX-2u)
        return 0;
    ble_out(a); ble_out(b);
    return 1;
}
static void ble_prepare(int on)
{
    (void)on;
    for (uint32_t *p=_dnbox_native_ram_start;p<_dnbox_native_ram_end;++p)
        *p=0;
    fm1_t5w_boot();
    dnbox_native_rx_init(&native_stage);
    dnbox_native_ble_app_init(&native_app,nb_tx_retire,0);
}
static void ble_start(void)
{
    /* No operation may set this in this ELF. A dedicated emulator backend
     * and qualified trim/power policy are required before enabling radio. */
    int allowed=nb_rf_authorized;
#if DNBOX_DIAG_NATIVE_BLE_VIRTUAL
    allowed=dnbox_native_emu_gate();
    nb_emulator_peripheral=(uint8_t)allowed;
#endif
    if (allowed) {
        static const uint8_t emu_addr[6]={1,2,3,4,5,0xC0};
        dnbox_native_radio_attach();
        dnbox_native_radio_start(emu_addr,1);
        nb_ready=1;
    }
}
extern void dnbox_native_radio_enable(int on);
static void ble_native_irqs_live(void)
{
    /* The USB start wait masks interrupts. Never advertise until the
     * peripheral can field a CONNECT_IND before its first window. */
    if (nb_ready && nb_want && !nb_central_role())
        dnbox_native_radio_enable(1);
}
static void ble_attach(void) {}
static void ble_service(void)
{
    if (nb_ready && nb_want && !nb_central_role()) {
        (void)dnbox_native_ble_app_tick(&native_app,&native_stage,8u,nb_notifying);
        ble_sx_answer();
    }
}
int plat_ble_state(void)
{
    if (!nb_want) return PLAT_BLE_OFF;
    if (!nb_ready || nb_central_role()) return PLAT_BLE_FAILED;
    return nb_connected ? PLAT_BLE_CONNECTED : PLAT_BLE_READY;
}
void plat_ble_set(int on)
{
#if DNBOX_DIAG_NATIVE_BLE_VIRTUAL
    nb_want=(uint8_t)(nb_ready && nb_emulator_peripheral ? 1 : !!on);
#else
    nb_want=!!on;
#endif
}
const char *plat_ble_name(void) { return "DnBOX Native"; }
unsigned plat_ble_peer_names(char names[PLAT_BLE_PEER_CAP][PLAT_BLE_PEER_NAME_MAX+1u])
{ (void)names; return 0; }
void plat_ble_peers(plat_ble_peers_t *p)
{ *p=(plat_ble_peers_t){.state=plat_ble_state()}; }
int plat_ble_smc_send_slot(unsigned slot,const uint8_t *m,uint8_t n)
{ (void)slot;(void)m;(void)n;return 0; }
int plat_ble_smc_send(const uint8_t *m,uint8_t n)
{ return plat_ble_smc_send_slot(0,m,n); }
static uint32_t ble_diag(uint32_t *w,uint32_t n)
{
    if (!n) return 0;
    *w=UINT32_C(0x4E425430);
    return 1;
}
#if X0X_REMOTE_DNR3 && REMOTE_DNR3_FDATA
__attribute__((section(".dnr3_text"))) static void remote_dnr3_ble_out(const uint8_t *m,uint32_t n,uint16_t conn)
{
    if (nb_connected && conn==nb_epoch)
        (void)nb_tx_start(m,n);
}
#endif
