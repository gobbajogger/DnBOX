/* SPDX-License-Identifier: GPL-3.0-only */
#define main simulator_main
#include "../../host/x0x_host.c"
#undef main
#include <assert.h>
#include "app/s1c_part.h"

static void blocks(unsigned n)
{
    int32_t pcm[512];
    while (n--) engine_render(pcm, 256);
}

static void settled(unsigned part, unsigned selector)
{
    for (unsigned i = 0; i < 2048 && engine_bass_preset_pending(part); ++i) blocks(1);
    assert(!engine_bass_preset_pending(part));
    assert(engine_bass_preset_index(part) == (int)selector);
    assert(original_sound_s1_program(proj.sound.v[T_303][part]) == selector);
    static s1_dry_part expected;
    assert(s1_part_program(&expected, selector ? selector - 1u : S1_PART_INIT));
    for (unsigned i = 0; i < S1_PATCH_COUNT; ++i) {
        s1_patch_value v;
        assert(engine_s1_patch_read(part, s1_patch_at(i)->factory_id, &v));
        assert(v.physical == s1_part_patch_value(&expected, i));
    }
}

static void request(unsigned part, unsigned selector)
{
    assert(!engine_bass_select_preset(part, ORIGINAL_SOUND_SYNTHONE, selector, &proj.sound));
}

static int interrupt_armed, interrupted_preset;

/* The build inserts this call immediately after the production gate store. */
void s1_test_interrupt_after_gate_store(void)
{
    if (!interrupt_armed) return;
    interrupt_armed = 0;
    blocks(1);
    interrupted_preset = engine_bass_preset_index(0);
}

static int replace_gated_request(int gated, unsigned deferred, unsigned replacement)
{
    int current = seq.ppat[TRK_BASS0];
    int other = (current + 1) % NPAT;
    int committed = engine_bass_preset_index(0);
    assert(!engine_bass_select_preset_at(0, ORIGINAL_SOUND_SYNTHONE, deferred, &proj.sound, other));
    blocks(8);
    assert(engine_bass_preset_index(0) == committed);
    assert(engine_bass_preset_pending(0) == 1 && engine_bass_preset_gate(0) == other);

    interrupt_armed = 1;
    if (gated)
        assert(!engine_bass_select_preset_at(0, ORIGINAL_SOUND_SYNTHONE, replacement, &proj.sound, current));
    else
        request(0, replacement);
    assert(!interrupt_armed);
    assert(engine_bass_preset_gate(0) == (gated ? current : -1));
    settled(0, replacement);

    int ok = interrupted_preset == committed;
    printf("%s %s replacement, ISR saw preset %d with %d active and %u deferred\n",
        ok ? "PASS" : "FAIL", gated ? "pattern-gated" : "ungated",
        interrupted_preset, committed, deferred);
    return ok;
}

/* Replay the former cold sequence and the foreground-prepared copy using
 * the same target addresses so pointers, signed zeros and every state byte
 * can be compared directly. The effect arena starts dirty both times. */
static void compare_programs(unsigned count)
{
    static s1_dry_part part, prepared, expected;
    static union { uint32_t align; uint8_t bytes[S1C_ARENA_BYTES]; } arena, history;
    for (unsigned k = 0; k <= count; ++k) {
        unsigned program = k ? k - 1u : S1_PART_INIT;
        memset(arena.bytes, 0xa5, sizeof arena.bytes);
        s1_part_init(&part);
        s1_part_bind(&part, arena.bytes);
        if (k) assert(s1_part_program(&part, program));
        memcpy(&expected, &part, sizeof part);
        memcpy(&history, &arena, sizeof arena);

        memset(&prepared, 0, sizeof prepared);
        assert(s1_part_program(&prepared, program));
        memset(arena.bytes, 0xa5, sizeof arena.bytes);
        part = prepared;
        s1_part_bind(&part, arena.bytes);
        assert(!memcmp(&expected, &part, sizeof part));
        assert(!memcmp(&history, &arena, sizeof arena));
    }
    printf("PASS INIT and %u programs, all engine and arena bytes match former adoption\n", count);
}

int main(int argc, char **argv)
{
    assert(argc == 2);
    FILE *f = fopen(argv[1], "rb");
    assert(f);
    static uint8_t pack[61440];
    unsigned n = (unsigned)fread(pack, 1, sizeof pack, f);
    fclose(f);
    boot();
    assert(s1_part_set_pack(pack, n) > 32);
    compare_programs(s1_part_programs());
    engine_bass_edit_hold(1);
    request(0, 17);
    request(1, 23);
    request(0, 18);                    /* replaces A while B remains queued */
    blocks(4);
    engine_bass_edit_hold(0);
    settled(0, 18);
    settled(1, 23);
    engine_bass_on(0, 60, 100, 0);
    blocks(2);
    int gate = seq.ppat[TRK_BASS0];
    assert(!engine_bass_select_preset_at(0, ORIGINAL_SOUND_SYNTHONE, 31, &proj.sound, gate));
    blocks(4);
    assert(engine_bass_preset_pending(0) == 2 && engine_bass_preset_index(0) == 18);
    engine_bass_cancel_preset(0);
    assert(engine_bass_preset_gate(0) == gate);
    engine_bass_off(0);
    blocks(32);
    settled(0, 18);
    request(0, 0);
    request(1, 32);
    settled(0, 0);
    settled(1, 32);
    puts("PASS independent owners, superseded request, held gate, cancellation, INIT, and committed targets");
    int gated = replace_gated_request(1, 41, 42);
    int ungated = replace_gated_request(0, 43, 44);
    return gated && ungated ? 0 : 1;
}
