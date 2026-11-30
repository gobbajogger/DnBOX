/* SPDX-License-Identifier: GPL-3.0-only */
#include <stdint.h>
#include <stdio.h>

#include "../../firmware/hal/fm_mac.h"

/* Stock 512 stereo frames, each 544 cycles of TIMER4's 24 MHz clock. */
enum { HALF_PERIOD = 278528, FM1_AUDIO_HALF = 0x80 };
#define X0X_DEBUG 1
static int32_t abuf[2048];
static struct { unsigned late; } x0x_dbg;
static struct { unsigned late_in; } x0x_worst;
static unsigned audio_xruns;

static uint32_t tick, render_ticks, bank;
static unsigned flips, renders, acks, correct_bank;
static uint8_t pending;

static inline uint32_t fm1_ticks(void) { return tick; }
static uint8_t fm1_audio_pending(void) { return pending; }
static void fm1_audio_ack_aux(uint8_t p) { (void)p; }
static uint32_t fm1_audio_free_half(void) { return bank; }
static void fm1_audio_ack_half(void) { ++acks; }
static void render_block(int32_t *out)
{
    correct_bank = out == &abuf[bank * 1024];
    ++renders;
    tick += render_ticks;
    bank ^= flips & 1u;
}

#include "alnk_irq.inc"

int main(void)
{
    static const struct {
        const char *name;
        uint32_t start, render_ticks;
        unsigned flips, late;
        uint8_t pending;
    } cases[] = {
        {"one tick before deadline", 123, HALF_PERIOD - 1, 0, 0, FM1_AUDIO_HALF},
        {"one flip before deadline", 123, 1000, 1, 1, FM1_AUDIO_HALF},
        {"two flips at full-period boundary", 123, HALF_PERIOD, 2, 1, FM1_AUDIO_HALF},
        {"two flips above boundary", 123, HALF_PERIOD + 500, 2, 1, FM1_AUDIO_HALF},
        {"two flips crossing TIMER4 rollover", UINT32_MAX - 1000, HALF_PERIOD, 2, 1, FM1_AUDIO_HALF},
        {"under budget crossing TIMER4 rollover", UINT32_MAX - 1000, HALF_PERIOD - 1, 0, 0, FM1_AUDIO_HALF},
        {"auxiliary interrupt only", 123, HALF_PERIOD, 2, 0, 0x10},
    };
    unsigned failures = 0;
    for (unsigned i = 0; i < sizeof cases / sizeof cases[0]; ++i) {
        const unsigned should_render = !!(cases[i].pending & FM1_AUDIO_HALF);
        tick = cases[i].start;
        render_ticks = cases[i].render_ticks;
        flips = cases[i].flips;
        pending = cases[i].pending;
        bank = 1;
        renders = acks = correct_bank = 0;
        x0x_dbg.late = x0x_worst.late_in = audio_xruns = 0;
        fm1_alnk0_irq();
        if (renders != should_render || acks != should_render || correct_bank != should_render ||
            x0x_dbg.late != cases[i].late || x0x_worst.late_in != cases[i].late ||
            audio_xruns != cases[i].late) {
            fprintf(stderr, "FAIL %s, wanted late=%u, got late=%u xrun=%u debug=%u (renders=%u, acks=%u)\n",
                    cases[i].name, cases[i].late, x0x_dbg.late, audio_xruns, x0x_worst.late_in,
                    renders, acks);
            ++failures;
        }
    }
    if (failures)
        return 1;
    puts("PASS ALNK DMA timing, half parity, TIMER4 rollover and one increment per late callback");
    return 0;
}
