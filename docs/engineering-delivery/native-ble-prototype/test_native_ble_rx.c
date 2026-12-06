#include <assert.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include "dnbox_native_ble_rx.h"
#include "dnbox_native_ble_sysex_tx.h"
#include "ble_midi.h"

static uint32_t midi[8];
static uint16_t times[8];
static unsigned count, complete, aborted, len;
static uint8_t body[32];

static void put(void *ctx, uint32_t pkt, uint16_t ts)
{
    (void)ctx;
    assert(count < 8);
    midi[count] = pkt;
    times[count++] = ts;
}

static void sysex(void *ctx, const uint8_t *p, unsigned n, int end)
{
    (void)ctx;
    if (end < 0) { ++aborted; len = 0; return; }
    assert(len + n <= sizeof body);
    memcpy(body + len, p, n);
    len += n;
    if (end) ++complete;
}

static void wire(struct dnbox_native_ble_rx *rx, struct ble_midi_dec *dec,
                 struct ble_midi_enc *enc, const uint32_t *packets, unsigned count, uint32_t start)
{
    uint8_t wire[20];
    ble_midi_enc_begin(enc, wire, sizeof wire);
    for (unsigned i = 0; i < count; ++i)
        assert(ble_midi_enc_add(enc, packets[i], start + i) == 1);
    assert(ble_midi_dec(dec, wire, ble_midi_enc_len(enc), dnbox_native_ble_rx_feed, rx) == 1);
}

int main(void)
{
    struct dnbox_native_ble_rx rx = {.midi=put,.sysex=sysex};
    struct ble_midi_dec dec = {0};
    struct ble_midi_enc enc = {0};
    /* DNR3-shaped SysEx prefix spans two BLE packets; a clock at 8191
     * must not cut it, nor replace the timestamp of the following note. */
    const uint32_t first[] = {0x447df004u, 0x0000f80fu};
    const uint32_t second[] = {0x11034e04u, 0x00f72206u, 0x583c9009u};
    wire(&rx, &dec, &enc, first, 2, 8190);
    wire(&rx, &dec, &enc, second, 3, 0);
    const uint8_t expected[] = {0x7d,0x44,0x4e,0x03,0x11,0x22};
    assert(complete==1 && !aborted && len==sizeof expected && !memcmp(body,expected,len));
    assert(count==2 && midi[0]==0x0000f81fu && times[0]==8191 &&
           midi[1]==0x583c9019u && times[1]==2);
    len=0;
    dnbox_native_ble_rx_feed(&rx, first[0],0);
    dnbox_native_ble_rx_reset(&rx);
    dnbox_native_ble_rx_feed(&rx, second[1],0);  /* continuation from stale epoch */
    assert(aborted==1 && complete==1 && len==0);
    dnbox_native_ble_rx_feed(&rx, first[0],0);
    dnbox_native_ble_rx_feed(&rx, 0x00f13306u,0);  /* malformed tail */
    assert(aborted==2 && complete==1 && len==0);
    dnbox_native_ble_rx_feed(&rx, 0x0000f605u,1);  /* Tune Request is not a SysEx tail */
    assert(count==3 && midi[2]==0x0000f615u);
    struct dnbox_native_ble_sysex_tx tx = {0};
    const uint8_t invalid[] = {0xf7};
    assert(!dnbox_native_ble_sysex_tx_begin(&tx,invalid,1));
    for (unsigned n=0;n<=sizeof expected;n++) {
        uint32_t a,b; unsigned segments=0;
        len=0;
        assert(dnbox_native_ble_sysex_tx_begin(&tx,expected,n));
        assert(!dnbox_native_ble_sysex_tx_begin(&tx,expected,n));
        while (dnbox_native_ble_sysex_tx_peek(&tx,&a)) {
            assert(dnbox_native_ble_sysex_tx_peek(&tx,&b)&&a==b);
            wire(&rx,&dec,&enc,&a,1,13u+segments++);
            dnbox_native_ble_sysex_tx_pop(&tx);
        }
        assert(len==n && !memcmp(body,expected,n) && complete==2+n);
    }
    puts("Native codec ingress/egress: DNR3 SysEx round trips, timestamp wrap, clock, notes, backpressure, disconnect and malformed-tail guards passed");
}
