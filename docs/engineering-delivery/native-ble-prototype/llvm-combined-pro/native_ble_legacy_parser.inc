extern uint8_t smk_apc_usb_event(uint32_t pkt);
extern void smk_apc_ble_host_seen(void);
extern void smk_apc_host_generic(uint8_t ble);
extern void smk_apc_ble_link(uint8_t connected, uint8_t notifying);
extern uint8_t smk_apc_ble_event(uint32_t pkt, uint8_t notifying);
#include "app/smk_inlog_profile.h"
static uint8_t ble_sx[16], ble_sx_n, ble_sx_over, ble_sx_reply, ble_sx_ch;
static void ble_sysex_in(const uint8_t *p, uint32_t n, int end, void *ctx)
{
    (void)ctx;
    if (smc_ble_role_get()) {
        ble_sx_n = ble_sx_over = ble_sx_reply = 0;
        return;                                 /* discard the old device link during a role change */
    }
#if X0X_REMOTE_DNR3 && REMOTE_DNR3_FDATA
    /* DNR3 over Bluetooth: every piece and the end go to the DNR3 code in FL_FDATA (remote_dnr3.c
     * rd_ble_in), which gathers the same frame as USB; nothing here when the blob is missing (-1). */
    (void)remote_dnr3_call(5, (uint32_t)(uintptr_t)p, (uint32_t)end << 16 | n);
#endif
    if (!end) {
        while (n--) {
            if (ble_sx_n < sizeof ble_sx) ble_sx[ble_sx_n++] = *p++;
            else ble_sx_over = 1;
        }
        return;
    }
    if (end > 0 && !ble_sx_over && ble_sx_n == 4u && ble_sx[0] == 0x7Eu && ble_sx[2] == 0x06u &&
        ble_sx[3] == 0x01u && (ble_sx[1] <= 0x0Fu || ble_sx[1] == 0x7Fu)) {
        ble_sx_ch = ble_sx[1];                    /* Universal Device Inquiry */
        ble_sx_reply = 1;
        smk_apc_ble_host_seen();
    } else if (end > 0 && !ble_sx_over && ble_sx_n == 10u && ble_sx[0] == 0x47u && ble_sx[1] == 0x7Fu &&
               ble_sx[2] == 0x29u && ble_sx[3] == 0x60u && ble_sx[4] == 0x00u && ble_sx[5] == 0x04u &&
               (ble_sx[6] == 0x40u || ble_sx[6] == 0x41u || ble_sx[6] == 0x42u)) {
        ble_sx_reply = 2;                         /* the APC40 mkII introduction */
        smk_apc_ble_host_seen();
        if (ble_sx[6] == 0x40u)
            smk_apc_host_generic(1u);             /* CLP-18: generic mode: the Bluetooth host feedback ends */
    } else if (end > 0 && !ble_sx_over && ble_sx_n == 4u && ble_sx[0] == 0x7Fu && ble_sx[1] == 0x7Fu &&
               ble_sx[2] == 0x06u && ble_sx[3] >= 1u && ble_sx[3] <= 43u) {
        smc_mmc_host(ble_sx[3], 1u);
    } else if (end)
        ble_r.sysex_drops++;
    ble_sx_n = 0;
    ble_sx_over = 0;
}
