#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#define NB_TX 32u
#define FM1_IRQ_TIMER5 63u
#define RING_PUBLISH() ((void)0)
#include "dnbox_native_ble_sysex_tx.h"
static struct dnbox_native_ble_sysex_tx native_sx;
static volatile unsigned nb_which;
static uint32_t nb_sx_at;
static volatile uint8_t nb_notifying=1;
static volatile uint32_t nb_w,nb_r;
static struct {uint32_t packet,at;} nb_queue[NB_TX];
static unsigned mask_depth;
static uint32_t fm1_irq_mask_save(uint32_t n) {
    assert(n==63u);
    return mask_depth++;
}
static void fm1_irq_mask_restore(uint32_t n,uint32_t saved) {
    assert(n==63u && mask_depth==saved+1u);
    mask_depth=saved;
}
#include "tx-excerpt.inc"
static void push(uint32_t packet) {
    nb_queue[nb_w%NB_TX].packet=packet;
    nb_queue[nb_w%NB_TX].at=nb_w;
    nb_w++;
}
int main(void) {
    uint32_t packet,at;
    (void)fm1_irq_mask_save; (void)fm1_irq_mask_restore;
    push(0x12345678);
    assert(dnbox_native_radio_tx_peek(&packet,&at) && packet==0x12345678);
    nb_tx_retire(0); /* Timer5 preempts the lower IRQ between peek and pop */
    push(0x44332211);
    dnbox_native_radio_tx_pop(); /* old transaction must not eat this packet */
    assert(nb_w-nb_r==1u);
    assert(dnbox_native_radio_tx_peek(&packet,&at) && packet==0x44332211);
    dnbox_native_radio_tx_pop();
    assert(!dnbox_native_radio_tx_peek(&packet,&at));
    const uint8_t oldmsg[]={1,2,3,4,5},newmsg[]={9,8,7,6,5};
    assert(dnbox_native_ble_sysex_tx_begin(&native_sx,oldmsg,sizeof oldmsg));
    assert(dnbox_native_radio_tx_peek(&packet,&at) && packet==0x0201f004u);
    nb_tx_retire(0);
    assert(dnbox_native_ble_sysex_tx_begin(&native_sx,newmsg,sizeof newmsg));
    dnbox_native_radio_tx_pop();
    assert(!native_sx.offset && dnbox_native_radio_tx_peek(&packet,&at) && packet==0x0809f004u);
    assert(!mask_depth);
    puts("native TX reconnect: stale pop cannot consume a fresh MIDI packet or SysEx fragment");
}
