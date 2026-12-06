/* SPDX-License-Identifier: GPL-3.0-only */
/* Create regular project_save() payloads using the shipping selector and sequencer format. */
#define main simulator_main
#include "host/x0x_host.c"
#undef main
#include <assert.h>
#include "app/original_runtime.h"
#include "chicago_fx2_compact.h"
#ifdef NDEBUG
#error "This fixture requires assertions"
#endif

int main(int argc, char **argv)
{
    assert(argc == 8 || argc == 9);
    const unsigned kind[2] = {(unsigned)atoi(argv[1]), (unsigned)atoi(argv[2])};
    const int kit = atoi(argv[3]); /* -1 bass/BREAK, 0/1 isolated kit, 2 all parts. */
    assert(kit >= -1 && kit <= 2);
    const int notes = kit < 0 || kit == 2;
    const int six_held = atoi(argv[6]);
    const int preset = atoi(argv[7]);
    assert(preset > 0 && preset <= 906);
    const char *preset_b_input = getenv("DNBOX_FIXTURE_PRESET_B");
    const int preset_b = preset_b_input ? atoi(preset_b_input) : preset;
    assert(preset_b > 0 && preset_b <= 906);
    const char *arp_input = getenv("DNBOX_FIXTURE_AUTHORED_ARP");
    const int own_arp = arp_input && !strcmp(arp_input, "1");
    assert(!own_arp || six_held); /* Leave sequencer roots empty; feed both lanes by MIDI. */

    FILE *pack_file = fopen(argv[5], "rb");
    assert(pack_file);
    static uint8_t pack[85380];
    assert(fread(pack, 1, sizeof pack, pack_file) == sizeof pack);
    assert(fgetc(pack_file) == EOF && fclose(pack_file) == 0);
    boot();
    assert(s1_part_set_pack(pack, sizeof pack) == 906);
    uint8_t wet_cell[ORIGINAL_SOUND_BYTES];
    static original_runtime_part wet_reference;
    static original_chicago_fx2_compact arena;
    assert(original_chicago_fx2_compact_init(&arena));
    original_chicago_fx2_cold_owner arena_owner = original_chicago_fx2_compact_owner(&arena);
    assert(original_sound_init(wet_cell, ORIGINAL_SOUND_SYNTHONE, preset));
    assert(original_runtime_init(&wet_reference, wet_cell, 120, NULL, &arena_owner) == ORIGINAL_RUNTIME_OK);
    unsigned program = wet_reference.dsp.synthone.program;
    const float *parameters = wet_reference.dsp.synthone.e.t;
    engine_arp_cfg authored_arp;
    engine_arp_cfg_default(&authored_arp);
    for (unsigned parameter = 60; parameter <= 114; ++parameter)
        (void)engine_arp_from_s1(&authored_arp, parameter, parameters[parameter]);
    authored_arp.on = !six_held; /* The six-voice scene holds direct MIDI keys. */
    if (!own_arp) printf("stored preset %d, factory pack index %u, name %s, ARP on=%u, delay=%g mix=%g, Room=%g mix=%g\n",
        preset, program, s1_part_program_name(program), authored_arp.on,
        parameters[S1C_P_DLON], parameters[S1C_P_DLMIX], parameters[S1C_P_RVON], parameters[S1C_P_RVMIX]);
    assert(authored_arp.on == !six_held);
    pattern_t *pat = &proj.pat[0];
    for (int voice = 0; voice < 2; ++voice) {
        int32_t buffer[512];
        const int synthone = kind[voice] == ORIGINAL_SOUND_SYNTHONE;
        const unsigned first_note = synthone ? 48u : 60u;
        const int selected = voice ? preset_b : preset;
        assert(engine_bass_select_preset(voice, kind[voice], synthone ? selected : 0, &proj.sound) == 0);
        for (int i = 0; i < 1000 && engine_bass_preset_pending(voice); ++i)
            engine_render(buffer, 256);
        assert(!engine_bass_preset_pending(voice));
        assert(engine_bass_bank(voice) == (int)kind[voice]);
        if (synthone) {
            assert(engine_bass_preset_index(voice) == selected);
            engine_arp_cfg settings = authored_arp;
            if (own_arp) {
                /* Read each live-ARP patch's own stored route and settings. */
                assert(original_sound_init(wet_cell, ORIGINAL_SOUND_SYNTHONE, selected));
                assert(original_runtime_init(&wet_reference, wet_cell, 120, NULL, &arena_owner) == ORIGINAL_RUNTIME_OK);
                const float *stored = wet_reference.dsp.synthone.e.t;
                engine_arp_cfg_default(&settings);
                for (unsigned parameter = 60; parameter <= 114; ++parameter)
                    (void)engine_arp_from_s1(&settings, parameter, stored[parameter]);
                assert(settings.on && stored[S1C_P_DLON] > 0 && stored[S1C_P_DLMIX] > 0);
                assert(stored[S1C_P_RVON] > 0 && stored[S1C_P_RVMIX] > 0);
                printf("lane %d preset %d, authored ARP/SEQ, name %s\n",
                       voice, selected, s1_part_program_name(wet_reference.dsp.synthone.program));
            }
            assert(engine_arp_preset(voice, &settings) == S1_EDIT_QUEUED);
            engine_render(buffer, 256);
            engine_arp_settings arp;
            assert(engine_arp_settings_read(voice, &arp) && arp.on == settings.on);
        }

        bpart_t *part = &pat->bass[voice];
        part->len = 16;
        for (int i = 0; i < part->len; ++i) {
            part->step[i] = (bstep_t){
                .note = (uint8_t)(first_note + (i % 3) * 3),
                .flags = notes && !(six_held && synthone) ? G_NOTE : G_REST, .velocity = 100,
            };
        }
        memset(pat->drum[voice].hit, 0, sizeof pat->drum[voice].hit);
    }
    for (int k = 0; k < 2; ++k) {
        if (k != kit && kit != 2) continue;
        dpart_t *drum = &pat->drum[k];
        drum->len = 16;
        for (int step = 0; step < drum->len; ++step) {
            sm_set(drum->hit[step % NDRUM], step);
            sm_set(drum->hit[(step + 5) % NDRUM], step);
        }
    }
    pat->brk.steps = notes ? 0xffff : 0;
    pat->brk.slot_a = pat->brk.slot_b = 0;
    pat->brk.set[BRK_COMPLEX] = 0;
    if (argc == 9) {
        const int delay_send = atoi(argv[8]);
        assert(delay_send >= 0 && delay_send <= 127);
        proj.sound.v[T_MIX][PART_909][MX_DLY] = (uint8_t)delay_send;
    }
    assert(kind[0] == ORIGINAL_SOUND_SYNTHONE);
    const unsigned lane = preset == 627 ? 0u : 1u;
    assert(lane == 0 || preset_b == 627);
    const unsigned peer = lane ^ 1u;
    s1_patch_value peer_on[4];
    static const unsigned peer_parameters[4] = {
        S1C_P_DLON, S1C_P_DLMIX, S1C_P_RVON, S1C_P_RVMIX
    };
    if (kind[peer] == ORIGINAL_SOUND_SYNTHONE) {
        assert((lane ? preset : preset_b) == 827);
        for (unsigned i=0;i<4;++i)
            assert(engine_s1_patch_read(peer, peer_parameters[i], &peer_on[i]) &&
                   peer_on[i].preset == 827 && peer_on[i].physical > 0);
    } else assert(lane == 0 && kind[1] == ORIGINAL_SOUND_CHICAGO);

    s1_patch_value on, mix, time, fb, room, roommix;
    assert(engine_s1_patch_read(lane, S1C_P_DLON, &on) && on.preset == 627);
    assert(engine_s1_patch_read(lane, S1C_P_DLMIX, &mix));
    assert(engine_s1_patch_read(lane, S1C_P_DLT, &time));
    assert(engine_s1_patch_read(lane, S1C_P_DLFB, &fb));
    assert(engine_s1_patch_read(lane, S1C_P_RVON, &room));
    assert(engine_s1_patch_read(lane, S1C_P_RVMIX, &roommix));
    fprintf(stderr, "before: on=%g mix=%g time=%g fb=%g room=%g roommix=%g\n",
        on.physical, mix.physical, time.physical, fb.physical, room.physical, roommix.physical);
    assert(mix.physical > 0 && time.physical > 0 && room.physical > 0 && roommix.physical > 0);
    assert(on.physical == 0.0f);
    const unsigned position = s1_extra_steps(S1C_P_DLON);
    assert(position == 1);
    assert(engine_s1_patch_set(lane, on.revision, S1C_P_DLON, position) == S1_EDIT_QUEUED);
    int32_t render[512];
    for (unsigned attempt = 0; attempt < 16 && engine_s1_patch_pending(); ++attempt)
        engine_render(render, 256);
    assert(!engine_s1_patch_pending());
    assert(engine_s1_patch_read(lane, S1C_P_DLON, &on) && on.preset == 627 && on.physical == 1);
    assert(project_save() == 0);

    assert(project_load() == 0 && project_storage_unsupported() == 0);
    engine_apply_sound(&proj.sound);
    engine_render(render, 256);
    assert(engine_s1_patch_read(lane, S1C_P_DLON, &on) && on.preset == 627 && on.physical == 1.0f);
    s1_patch_value value;
    assert(engine_s1_patch_read(lane, S1C_P_DLMIX, &value) && value.physical == mix.physical);
    assert(engine_s1_patch_read(lane, S1C_P_DLT, &value) && value.physical == time.physical);
    assert(engine_s1_patch_read(lane, S1C_P_DLFB, &value) && value.physical == fb.physical);
    assert(engine_s1_patch_read(lane, S1C_P_RVON, &value) && value.physical == room.physical);
    assert(engine_s1_patch_read(lane, S1C_P_RVMIX, &value) && value.physical == roommix.physical);
    fprintf(stderr, "after reload: on=%g mix=%g time=%g fb=%g room=%g roommix=%g\n",
        on.physical, mix.physical, time.physical, fb.physical, room.physical, roommix.physical);

    if (kind[peer] == ORIGINAL_SOUND_SYNTHONE) {
        for (unsigned i=0;i<4;++i)
            assert(engine_s1_patch_read(peer, peer_parameters[i], &value) &&
                   value.preset == 827 && value.physical == peer_on[i].physical);
        fprintf(stderr, "peer #827 unchanged: delay=%g mix=%g room=%g mix=%g\n",
                peer_on[0].physical, peer_on[1].physical, peer_on[2].physical, peer_on[3].physical);
    }
    FILE *f = fopen(argv[4], "wbx");
    assert(f);
    for (int i = 0; i < OBJ_NOBJ; ++i) {
        uint32_t size = store_len[i] < 0 ? 0 : (uint32_t)store_len[i];
        const uint8_t length_le[4] = {
            (uint8_t)size, (uint8_t)(size >> 8), (uint8_t)(size >> 16), (uint8_t)(size >> 24)
        };
        assert(fwrite(length_le, 1, sizeof length_le, f) == sizeof length_le);
        assert(fwrite(store[i], 1, size, f) == size);
    }
    assert(fclose(f) == 0);
    return 0;
}
