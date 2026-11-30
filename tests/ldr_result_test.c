/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 Leo Kuroshita (@kurogedelic), Hügelton Instruments */
/* The loader's terminal result uses the real ota.c wire encoder. No hardware.
 * cc -std=c11 -O2 tests/ldr_result_test.c -o /tmp/ldr-result-test
 * /tmp/ldr-result-test
 * LDR_RESULT_LEGACY builds the previous, silent-error call for the RED check. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define FELUCCA_ID "ota-SMK-37 Pro_900"
#define FELUCCA_OTA_DRYRUN 0
static uint8_t wire[64];
static uint32_t wire_len, wire_calls, session_calls, session_finished;
static int session_rc, send_rc, sent_too_early;

static int ota_wire_send(const uint8_t *p, uint32_t n)
{
    wire_calls++;
    if (!session_finished) sent_too_early = 1;
    if (n > sizeof wire) return -1;
    memcpy(wire, p, n);
    wire_len = n;
    return send_rc;
}
static int ota_frame_get(const uint8_t **p, uint32_t *n) { (void)p; (void)n; return 0; }
static void ota_frame_done(void) {}
static uint32_t ota_now_ms(void) { return 0; }
static void ota_idle(void) {}
static int ota_erase(uint32_t off) { (void)off; return -1; }
static int ota_prog(uint32_t off, const void *p, uint32_t n) { (void)off; (void)p; (void)n; return -1; }
static int ota_fread(uint32_t off, void *p, uint32_t n) { (void)off; (void)p; (void)n; return -1; }
static void ota_show(uint32_t step, int32_t code) { (void)step; (void)code; }
static void ota_commit(const uint8_t *parm) { (void)parm; }
#include "../firmware/src/ota.c"

static int ldr_session(void)
{
    session_calls++;
    session_finished = 1;
    return session_rc;
}
#ifdef LDR_RESULT_LEGACY
#define ldr_session_reported ldr_session
#else
#include "../firmware/loader/ldr_result.h"
#endif

/* Decode independently of ota_unpack7, including the unused last padding bits. */
static int decode_result(int32_t expected)
{
    uint8_t decoded[12] = {0};
    uint32_t i, bit, sum = 0, rc;
    if (wire_len != 16u || wire[0] != 0xF0u || wire[15] != 0xF7u) return 0;
    for (i = 0; i < 14u; i++) {
        if (wire[i + 1u] & 0x80u) return 0;
        for (bit = 0; bit < 7u; bit++) {
            uint32_t at = i * 7u + bit;
            if (at >= sizeof decoded * 8u) {
                if (wire[i + 1u] & (1u << bit)) return 0;
            } else if (wire[i + 1u] & (1u << bit)) {
                decoded[at / 8u] |= (uint8_t)(1u << (at % 8u));
            }
        }
    }
    if (memcmp(decoded, "\x00\x59\x31\x05\x00\x00\x01", 7u)) return 0;
    for (i = 6; i < 11u; i++) sum += decoded[i];
    if ((uint8_t)~sum != decoded[11]) return 0;
    rc = (uint32_t)decoded[7] | (uint32_t)decoded[8] << 8 |
         (uint32_t)decoded[9] << 16 | (uint32_t)decoded[10] << 24;
    return rc == (uint32_t)expected;
}

static int run_case(int rc, int wire_rc)
{
    int result;
    wire_len = wire_calls = session_calls = session_finished = 0;
    sent_too_early = 0;
    session_rc = rc;
    send_rc = wire_rc;
    result = ldr_session_reported();
    return result == rc && session_calls == 1u && !sent_too_early &&
           (rc ? wire_calls == 1u && decode_result(rc) : wire_calls == 0u);
}

int main(void)
{
    static const int failures[] = {-1, -7, -15, -20, -21, -44, INT32_MIN};
    static const uint8_t refused[] = {
        0xF0, 0x00, 0x32, 0x45, 0x29, 0x00, 0x00, 0x40,
        0x00, 0x6C, 0x7F, 0x7F, 0x7F, 0x5F, 0x02, 0xF7
    };
    unsigned i, bad = 0;
    int ok = run_case(0, 0);
    printf("success emits no terminal error: %s\n", ok ? "PASS" : "FAIL");
    bad += !ok;
    for (i = 0; i < sizeof failures / sizeof failures[0]; i++) {
        ok = run_case(failures[i], 0);
        printf("rc %d emits one canonical signed result: %s\n", failures[i], ok ? "PASS" : "FAIL");
        bad += !ok;
    }
    ok = run_case(-20, 0) && wire_len == sizeof refused && !memcmp(wire, refused, sizeof refused);
    printf("sample refusal matches golden 16-byte SysEx: %s\n", ok ? "PASS" : "FAIL");
    bad += !ok;
    ok = run_case(-20, -1);
    printf("failed notification is not retried and preserves session rc: %s\n", ok ? "PASS" : "FAIL");
    bad += !ok;
    printf("loader result: %u failed\n", bad);
    return bad ? 1 : 0;
}
