/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 Leo Kuroshita (@kurogedelic), Hügelton Instruments */
/* Include after ota.c and ldr_core.c. Terminal failure only: existing cmd 0x30
 * completion and all flash admission/write/cleanup behavior stay unchanged.
 * cmd 0x31 body: version 1, signed session rc as little-endian 32 bits.
 * Send once, without an acknowledgement or retry; old hosts ignore it. */
static int ldr_session_reported(void)
{
    int rc = ldr_session();
    if (rc) {
        uint8_t result[5];
        result[0] = 1u;
        ota_wr32(result + 1, (uint32_t)(int32_t)rc);
        (void)ota_send_msg(0x31u, result, sizeof result);
    }
    return rc;
}
