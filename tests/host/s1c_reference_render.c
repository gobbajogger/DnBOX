/* SPDX-License-Identifier: GPL-3.0-only */
/* Render the production part with the pinned source reference's three-second tape. */
#include "app/original_runtime.h"
#include "app/plat.h"
#include "chicago_fx2_compact.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#if DNBOX_S1_WORK_SPLIT
/* Render the release kernels on one host thread with no worker armed. */
int plat_cpu2_run(void (*fn)(uint32_t), uint32_t arg) { (void)fn; (void)arg; return 0; }
int plat_cpu2_wait(void) { return 0; }
int plat_cpu2_busy(void) { return 0; }
void plat_cpu2_sync(void) {}
uint32_t plat_ticks24(void) { return 0; }
#endif

int main(int argc, char **argv)
{
    assert(argc == 4);
    unsigned program = (unsigned)strtoul(argv[2], NULL, 10);
    float bpm = strtof(argv[3], NULL);
    static uint8_t bytes[84u * 1024u];
    const unsigned head = 68u * 1024u;
    FILE *file = fopen(argv[1], "rb");
    assert(file);
    memset(bytes, 255, sizeof bytes);
    assert(fread(bytes, 1, sizeof bytes, file) == 85380 && !ferror(file));
    assert(fclose(file) == 0);
    assert(s1_part_set_split_pack(bytes, head, bytes + head, sizeof bytes - head) == 906);

    uint8_t cell[ORIGINAL_SOUND_BYTES];
    static original_runtime_part part;
    static original_runtime_workspace work;
    static original_chicago_fx2_compact arena;
    assert(original_chicago_fx2_compact_init(&arena));
    original_chicago_fx2_cold_owner owner = original_chicago_fx2_compact_owner(&arena);
    assert(original_sound_init(cell, ORIGINAL_SOUND_SYNTHONE, program));
    assert(original_runtime_init(&part, cell, bpm, NULL, &owner) == ORIGINAL_RUNTIME_OK);
    assert(part.dsp.synthone.program + 1u == program);

    if (getenv("S1_SETTLED")) {
        float left, right;
        assert(original_runtime_render(&part, &work, &left, &right, 1) == ORIGINAL_RUNTIME_OK);
    }

    for (unsigned at = 0; at < 132300;) {
        if (at == 0) assert(original_runtime_key(&part, ORIGINAL_INPUT_KEYS, 54, 100) == ORIGINAL_RUNTIME_OK);
        if (at == 22050) assert(original_runtime_key(&part, ORIGINAL_INPUT_KEYS, 61, 93) == ORIGINAL_RUNTIME_OK);
        if (at == 44100) {
            assert(original_runtime_key(&part, ORIGINAL_INPUT_KEYS, 54, 0) == ORIGINAL_RUNTIME_OK);
            assert(original_runtime_key(&part, ORIGINAL_INPUT_KEYS, 61, 0) == ORIGINAL_RUNTIME_OK);
            assert(original_runtime_key(&part, ORIGINAL_INPUT_KEYS, 66, 116) == ORIGINAL_RUNTIME_OK);
        }
        if (at == 66150) assert(original_runtime_key(&part, ORIGINAL_INPUT_KEYS, 66, 0) == ORIGINAL_RUNTIME_OK);
        unsigned frames = 22050 - at % 22050;
        if (frames > 128) frames = 128;
        float left[128], right[128], stereo[256];
        assert(original_runtime_render(&part, &work, left, right, frames) == ORIGINAL_RUNTIME_OK);
        for (unsigned i = 0; i < frames; i++) {
            stereo[2u * i] = left[i];
            stereo[2u * i + 1u] = right[i];
        }
        assert(fwrite(stereo, sizeof(float), 2u * frames, stdout) == 2u * frames);
        at += frames;
    }
    return 0;
}
