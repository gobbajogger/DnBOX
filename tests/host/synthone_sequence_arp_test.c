/* SPDX-License-Identifier: GPL-3.0-only */
/* Real arrangement dispatcher, shared arp and compact Synth One voices. The
 * wrappers only observe production calls and forward every note and render. */
#define main simulator_main
#include "../../host/x0x_host.c"
#undef main
#include "app/original_runtime.h"

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "%s:%d: CHECK(%s) seq_arp_frame=%llu events=%u\n", __FILE__, __LINE__, #x, \
            (unsigned long long)seq_arp_frame, nevents); exit(1); } } while (0)

static uint64_t seq_arp_frame;
static unsigned nevents, registering = 2;
static original_runtime_part *parts[2];
static unsigned heard[2];
typedef struct { uint64_t seq_arp_frame; unsigned part, key, velocity; } note_event;
static note_event events[1024];

int __real_original_runtime_init(original_runtime_part *, const uint8_t[32], float,
    original_chicago_tuning *, const original_chicago_fx2_cold_owner *);
int __wrap_original_runtime_init(original_runtime_part *p, const uint8_t cell[32], float bpm,
    original_chicago_tuning *tuning, const original_chicago_fx2_cold_owner *fx)
{
    int rc = __real_original_runtime_init(p, cell, bpm, tuning, fx);
    if (registering < 2) parts[registering] = p;
    return rc;
}

static unsigned owner_index(const s1_dry_part *p)
{
    for (unsigned v = 0; v < 2; ++v) if (parts[v] && p == &parts[v]->dsp.synthone) return v;
    CHECK(0);
    return 0;
}

int __real_s1_part_note(s1_dry_part *, unsigned, unsigned);
int __wrap_s1_part_note(s1_dry_part *p, unsigned key, unsigned velocity)
{
    CHECK(nevents < sizeof events / sizeof *events);
    events[nevents++] = (note_event){seq_arp_frame, owner_index(p), key, velocity};
    return __real_s1_part_note(p, key, velocity);
}

static unsigned juno_owner(const juno6_t *p)
{
    for (unsigned v = 0; v < 2; ++v) if (parts[v] && p == &parts[v]->dsp.juno.synth) return v;
    CHECK(0);
    return 0;
}
int __real_juno6_note_on(juno6_t *, uint8_t, uint8_t);
int __wrap_juno6_note_on(juno6_t *p, uint8_t key, uint8_t velocity)
{
    CHECK(nevents < sizeof events / sizeof *events);
    events[nevents++] = (note_event){seq_arp_frame, juno_owner(p), key, velocity};
    return __real_juno6_note_on(p, key, velocity);
}
void __real_juno6_note_off(juno6_t *, uint8_t);
void __wrap_juno6_note_off(juno6_t *p, uint8_t key)
{
    CHECK(nevents < sizeof events / sizeof *events);
    events[nevents++] = (note_event){seq_arp_frame, juno_owner(p), key, 0};
    __real_juno6_note_off(p, key);
}

void __real_s1_part_render(s1_dry_part *, float *, float *, unsigned);
void __wrap_s1_part_render(s1_dry_part *p, float *left, float *right, unsigned n)
{
    unsigned v = owner_index(p);
    __real_s1_part_render(p, left, right, n);
    for (unsigned i = 0; i < n; ++i) {
        CHECK(isfinite(left[i]) && isfinite(right[i]));
        heard[v] |= left[i] != 0.0f || right[i] != 0.0f;
    }
}

static void render(unsigned n)
{
    int32_t out[2];
    while (n--) { engine_render(out, 1); ++seq_arp_frame; }
}

static void await_preset(unsigned v, unsigned kind)
{
    for (unsigned i = 0; i < 300000 && engine_bass_preset_pending(v); ++i) render(1);
    CHECK(!engine_bass_preset_pending(v) && parts[v] && parts[v]->kind == kind);
    registering = 2;
}

static void select_preset(unsigned v, unsigned kind, unsigned factory)
{
    registering = v;
    CHECK(engine_bass_select_preset(v, kind, factory, &proj.sound) == 0);
    await_preset(v, kind);
}

static void arp_config(unsigned v, unsigned mode, unsigned gate, int offset)
{
    engine_arp_cfg cfg;
    engine_arp_cfg_default(&cfg);
    cfg.on = 1;
    cfg.mode = (uint8_t)mode;
    cfg.gate = (uint8_t)gate;
    cfg.length = 4;
    for (unsigned i = 0; i < 4; ++i) cfg.offset[i] = (int8_t)(offset + (int)i);
    CHECK(engine_arp_preset(v, &cfg) == S1_EDIT_QUEUED);
    render(1);
}

static void usb_note(unsigned v, unsigned key, unsigned velocity)
{
    unsigned status = (velocity ? 0x90u : 0x80u) | seq.ch[TRK_BASS0 + v];
    host_midi_put((status >> 4) | (status << 8) | (key << 16) | (velocity << 24));
}

static void held_pattern(unsigned v, unsigned key)
{
    bpart_t *bp = &proj.pat[0].bass[v];
    bp->step[0] = (bstep_t){(uint8_t)key, G_NOTE, 103};
    for (unsigned i = 1; i < 8; ++i) bp->step[i] = (bstep_t){(uint8_t)key, G_TIE, 103};
}

static void released(unsigned v)
{
    CHECK(!parts[v]->arp.nheld && !parts[v]->arp.seq.sequencerLastNotesCount);
    CHECK(!parts[v]->dsp.synthone.e.nheld);
    for (unsigned k = 0; k < 128; ++k) CHECK(!parts[v]->keys[ORIGINAL_INPUT_SEQUENCE][k]);
    for (unsigned k = 0; k < S1C_VOICES; ++k) CHECK(!parts[v]->dsp.synthone.e.v[k].gate);
}

static unsigned ons(unsigned v, unsigned *keys, uint64_t *at, unsigned max)
{
    unsigned count = 0;
    for (unsigned i = 0; i < nevents && count < max; ++i)
        if (events[i].part == v && events[i].velocity) {
            keys[count] = events[i].key;
            if (at) at[count] = events[i].seq_arp_frame;
            ++count;
        }
    return count;
}

static void pattern_clear(void)
{
    seq_stop(&seq);
    render(1);
    seq.bpm = 120.0f;
    seq.clk_src = SEQ_CLK_INT;
    seq.mute = 0;
    for (unsigned p = 0; p < NPAT; ++p) {
        memset(&proj.pat[p], 0, sizeof proj.pat[p]);
        for (unsigned k = 0; k < NKIT; ++k) proj.pat[p].drum[k].len = 16;
        for (unsigned v = 0; v < 2; ++v) {
            proj.pat[p].bass[v].len = 16;
            proj.pat[p].bass[v].transpose = 24;
        }
    }
    for (unsigned t = 0; t < NTRACKS; ++t) seq.ppat[t] = 0;
    for (unsigned v = 0; v < 2; ++v)
        CHECK(seq_bass_chord_set(&seq, (int)v, 0, 0, NULL, 0));
    nevents = heard[0] = heard[1] = 0;
}

static void factory_sequence(unsigned v)
{
    pattern_clear();
    select_preset(v, ORIGINAL_SOUND_SYNTHONE, 1); /* Bank A: Synthwave 1974. */
    CHECK(parts[v]->dsp.synthone.program == 0 && parts[v]->arp.cfg.on);
    CHECK(parts[v]->arp.cfg.mode == ARP_SEQ);
    held_pattern(v, 48);
    for (unsigned pass = 0; pass < 2; ++pass) {
        nevents = heard[v] = 0;
        uint64_t start = seq_arp_frame;
        seq_start(&seq);
        render(17000);
        unsigned key[16]; uint64_t at[16];
        unsigned n = ons(v, key, at, 16);
        if (n < 3) fprintf(stderr, "factory sequence owner %c emitted %u note-ons, expected pattern 48,55,60\n", 'A' + v, n);
        CHECK(n >= 3 && key[0] == 48 && key[1] == 55 && key[2] == 60);
        CHECK(at[0] == start && at[1] == start + 5513 && at[2] == start + 11025);
        CHECK(heard[v]);
        seq_stop(&seq);
        render(1);
        released(v);
        unsigned ended = nevents;
        render(6000);
        CHECK(nevents == ended);
    }
    printf("PASS owner %c factory SEQ pattern, transport timing, stop and restart\n", 'A' + v);
}

static void factory_chord(unsigned v)
{
    pattern_clear();
    select_preset(v, ORIGINAL_SOUND_SYNTHONE, 6); /* Bank A: Synth Dream Piano. */
    CHECK(parts[v]->dsp.synthone.program == 5 && parts[v]->arp.cfg.on);
    CHECK(parts[v]->arp.cfg.mode == ARP_UP && parts[v]->arp.cfg.range == 3);
    held_pattern(v, 48);
    const uint8_t chord[] = {48, 55};
    CHECK(seq_bass_chord_set(&seq, (int)v, 0, 0, chord, 2));
    nevents = heard[v] = 0;
    seq_start(&seq);
    render(17000);
    unsigned key[8];
    CHECK(ons(v, key, NULL, 8) >= 4);
    CHECK(key[0] == 48 && key[1] == 55 && key[2] == 60 && key[3] == 67);
    CHECK(parts[v]->keys[ORIGINAL_INPUT_SEQUENCE][48] == 1);
    CHECK(parts[v]->keys[ORIGINAL_INPUT_SEQUENCE][55] == 1 && heard[v]);
    seq_stop(&seq);
    render(1);
    released(v);
    printf("PASS owner %c factory ARP includes arrangement chord and octave order\n", 'A' + v);
}

static void short_gate(unsigned v)
{
    pattern_clear();
    select_preset(v, ORIGINAL_SOUND_SYNTHONE, 0);
    arp_config(v, ARP_SEQ, 100, 5);
    /* One fifteenth of a 16th is shorter than the arp's first whole step. */
    proj.pat[0].bass[v].step[0] = (bstep_t){48, G_NOTE | (1u << BS_END_SHIFT), 113};
    nevents = heard[v] = 0;
    uint64_t start = seq_arp_frame;
    seq_start(&seq);
    render(400);
    CHECK(nevents == 2 && events[0].part == v && events[1].part == v);
    CHECK(events[0].key == 53 && events[0].velocity == 113 && events[0].seq_arp_frame == start);
    /* The arrangement retires an endpoint with less than one sample left:
     * 5512.5 / 15 = 367.5, so its existing gate boundary is sample 367. */
    CHECK(events[1].key == 53 && !events[1].velocity && events[1].seq_arp_frame == start + 367);
    CHECK(heard[v]);
    released(v);
    render(6000);
    CHECK(nevents == 2);
    printf("PASS owner %c short recorded gate starts immediately and releases the generated pitch\n", 'A' + v);
}

static void generated_root_off(unsigned v)
{
    pattern_clear();
    select_preset(v, ORIGINAL_SOUND_SYNTHONE, 0);
    arp_config(v, ARP_UP, 20, 0);
    seq.bpm = 100.0f; /* 6615 samples per 16th, 1323 per 20-percent gate. */
    held_pattern(v, 60);
    nevents = 0;
    uint64_t start = seq_arp_frame;
    seq_start(&seq);
    render(1324);
    CHECK(nevents == 2 && events[0].key == 60 && events[0].velocity == 103);
    CHECK(events[1].key == 60 && !events[1].velocity && events[1].seq_arp_frame == start + 1323);
    CHECK(parts[v]->keys[ORIGINAL_INPUT_SEQUENCE][60] == 1 && parts[v]->arp.nheld == 1);
    CHECK(!parts[v]->dsp.synthone.e.nheld);
    render(5292);
    CHECK(nevents == 3 && events[2].key == 60 && events[2].velocity == 103);
    CHECK(events[2].seq_arp_frame == start + 6615);
    seq_stop(&seq);
    render(1);
    released(v);
    printf("PASS owner %c generated root gate closes while its arrangement input remains held\n", 'A' + v);
}

static void adjacent_short_gate(unsigned v)
{
    pattern_clear();
    select_preset(v, ORIGINAL_SOUND_SYNTHONE, 0);
    arp_config(v, ARP_SEQ, 100, 5);
    engine_arp_cfg cfg = parts[v]->arp.cfg;
    cfg.speed = 0; /* Half-note arp; both arrangement notes end before tick 1. */
    CHECK(engine_arp_preset(v, &cfg) == S1_EDIT_QUEUED);
    render(1);
    proj.pat[0].bass[v].step[0] = (bstep_t){48, G_NOTE | (15u << BS_END_SHIFT), 100};
    proj.pat[0].bass[v].step[1] = (bstep_t){50, G_NOTE | (1u << BS_END_SHIFT), 110};
    nevents = 0;
    seq_start(&seq);
    render(6000);
    unsigned key[4];
    unsigned n = ons(v, key, NULL, 4);
    if (n != 2) fprintf(stderr, "adjacent sequence roots emitted %u note-ons, expected 53 then 55\n", n);
    CHECK(n == 2 && key[0] == 53 && key[1] == 55);
    released(v);
    printf("PASS owner %c adjacent root change starts its short gate before the next arp tick\n", 'A' + v);
}

static void partitioned_gates(unsigned v)
{
    pattern_clear();
    select_preset(v, ORIGINAL_SOUND_SYNTHONE, 0);
    arp_config(v, ARP_SEQ, 100, 5);
    engine_arp_cfg cfg = parts[v]->arp.cfg;
    cfg.speed = 0;
    CHECK(engine_arp_preset(v, &cfg) == S1_EDIT_QUEUED);
    render(1);
    for (unsigned i = 0; i < 3; ++i)
        proj.pat[0].bass[v].step[i] = (bstep_t){(uint8_t)(48 + 2 * i),
            G_NOTE | ((i ? 1u : 15u) << BS_END_SHIFT), 100};
    nevents = heard[v] = 0;
    seq_start(&seq);
    static const unsigned blocks[] = {256, 7, 127, 13, 64, 255};
    for (unsigned done = 0, i = 0; done < 12000; ++i) {
        int32_t out[512];
        unsigned n = blocks[i % (sizeof blocks / sizeof *blocks)];
        if (n > 12000 - done) n = 12000 - done;
        engine_render(out, n);
        seq_arp_frame += n;
        done += n;
    }
    unsigned key[4];
    CHECK(ons(v, key, NULL, 4) == 3 && key[0] == 53 && key[1] == 55 && key[2] == 57);
    CHECK(heard[v]);
    released(v);
    printf("PASS owner %c adjacent and short arrangement gates survive irregular audio blocks\n", 'A' + v);
}

static void overlapping_sources(unsigned v)
{
    pattern_clear();
    select_preset(v, ORIGINAL_SOUND_SYNTHONE, 0);
    arp_config(v, ARP_UP, 100, 0);
    held_pattern(v, 60);
    seq.ch[TRK_BASS0] = 14; /* Distinct from the kits and BREAK's reserved owners. */
    seq.ch[TRK_BASS0 + 1] = 15;
    nevents = 0;
    seq_start(&seq);
    render(1);
    usb_note(v, 60, 90);
    render(1);
    CHECK(parts[v]->keys[ORIGINAL_INPUT_SEQUENCE][60] == 1);
    CHECK(parts[v]->keys[ORIGINAL_INPUT_USB][60] == 1 && parts[v]->arp.nheld == 1);
    /* An off on the other part's channel cannot release this shared root. */
    usb_note(v ^ 1u, 60, 0);
    render(1);
    CHECK(parts[v]->keys[ORIGINAL_INPUT_USB][60] == 1 && parts[v]->arp.nheld == 1);
    seq_stop(&seq);
    render(1);
    CHECK(!parts[v]->keys[ORIGINAL_INPUT_SEQUENCE][60]);
    CHECK(parts[v]->keys[ORIGINAL_INPUT_USB][60] == 1 && parts[v]->arp.nheld == 1);
    CHECK(parts[v]->dsp.synthone.e.nheld == 1);
    usb_note(v, 60, 0);
    render(1);
    released(v);
    /* All source counters take part in the same ownership check, including
     * repeated presses from one source and BLE/TRS disconnection. */
    CHECK(original_runtime_key(parts[v], ORIGINAL_INPUT_SEQUENCE, 65, 100) == ORIGINAL_RUNTIME_OK);
    CHECK(original_runtime_key(parts[v], ORIGINAL_INPUT_BLE, 65, 100) == ORIGINAL_RUNTIME_OK);
    CHECK(original_runtime_key(parts[v], ORIGINAL_INPUT_TRS, 65, 100) == ORIGINAL_RUNTIME_OK);
    CHECK(original_runtime_key(parts[v], ORIGINAL_INPUT_TRS, 65, 100) == ORIGINAL_RUNTIME_OK);
    render(1);
    CHECK(original_runtime_release_source(parts[v], ORIGINAL_INPUT_SEQUENCE) == ORIGINAL_RUNTIME_OK);
    CHECK(original_runtime_release_source(parts[v], ORIGINAL_INPUT_BLE) == ORIGINAL_RUNTIME_OK);
    CHECK(original_runtime_key(parts[v], ORIGINAL_INPUT_TRS, 65, 0) == ORIGINAL_RUNTIME_OK);
    render(1);
    CHECK(parts[v]->arp.nheld == 1 && parts[v]->keys[ORIGINAL_INPUT_TRS][65] == 1);
    CHECK(original_runtime_release_source(parts[v], ORIGINAL_INPUT_TRS) == ORIGINAL_RUNTIME_OK);
    render(1);
    released(v);
    printf("PASS owner %c sequence/live source overlap, repeated roots and MIDI channel isolation\n", 'A' + v);
}

static void non_arp_and_toggle(unsigned v)
{
    pattern_clear();
    select_preset(v, ORIGINAL_SOUND_SYNTHONE, 0);
    CHECK(!parts[v]->arp.cfg.on);
    held_pattern(v, 60);
    nevents = 0;
    seq_start(&seq);
    render(100);
    CHECK(nevents == 1 && events[0].key == 60 && events[0].velocity == 103);
    CHECK(!parts[v]->arp.nheld && parts[v]->dsp.synthone.e.nheld == 1);
    arp_config(v, ARP_SEQ, 100, 7);
    CHECK(nevents == 3 && events[1].key == 60 && !events[1].velocity);
    CHECK(events[2].key == 67 && events[2].velocity && parts[v]->arp.nheld == 1);
    engine_arp_cfg cfg = parts[v]->arp.cfg;
    cfg.on = 0;
    CHECK(engine_arp_preset(v, &cfg) == S1_EDIT_QUEUED);
    render(1);
    CHECK(nevents == 5 && events[3].key == 67 && !events[3].velocity);
    CHECK(events[4].key == 60 && events[4].velocity && !parts[v]->arp.nheld);
    seq_stop(&seq);
    render(1);
    CHECK(nevents == 6 && events[5].key == 60 && !events[5].velocity);
    released(v);
    printf("PASS owner %c direct non-arp playback and arp on/off with a held arrangement root\n", 'A' + v);
}

static void preset_change(unsigned v)
{
    pattern_clear();
    select_preset(v, ORIGINAL_SOUND_SYNTHONE, 0);
    arp_config(v, ARP_SEQ, 100, 5);
    proj.pat[0].bass[v].step[0] = (bstep_t){48, G_NOTE | (1u << BS_END_SHIFT), 113};
    seq_start(&seq);
    render(50);
    CHECK(parts[v]->arp.nheld == 1 && parts[v]->arp.seq.sequencerLastNotesCount == 1);
    registering = v;
    CHECK(engine_bass_select_preset(v, ORIGINAL_SOUND_SYNTHONE, 1, &proj.sound) == 0);
    CHECK(engine_bass_preset_pending(v) == 2); /* A held voice is not cut. */
    seq_stop(&seq);
    await_preset(v, ORIGINAL_SOUND_SYNTHONE);
    CHECK(parts[v]->arp.cfg.on && parts[v]->arp.cfg.mode == ARP_SEQ);
    released(v);
    held_pattern(v, 48);
    nevents = 0;
    seq_start(&seq);
    render(17000);
    unsigned key[8];
    CHECK(ons(v, key, NULL, 8) >= 3 && key[0] == 48 && key[1] == 55 && key[2] == 60);
    registering = v;
    CHECK(engine_bass_select_preset(v, ORIGINAL_SOUND_SYNTHONE, 0, &proj.sound) == 0);
    CHECK(engine_bass_preset_pending(v) == 2);
    seq_stop(&seq);
    await_preset(v, ORIGINAL_SOUND_SYNTHONE);
    CHECK(!parts[v]->arp.cfg.on);
    released(v);
    nevents = 0;
    seq_start(&seq);
    render(17000);
    CHECK(ons(v, key, NULL, 8) == 1 && key[0] == 48 && !parts[v]->arp.nheld);
    seq_stop(&seq);
    render(1);
    released(v);
    printf("PASS owner %c preset changes retire old arp notes and restore factory/direct playback\n", 'A' + v);
}

static void juno_sequence_bypass(unsigned v)
{
    pattern_clear();
    select_preset(v, ORIGINAL_SOUND_JUNO, 0);
    arp_config(v, ARP_SEQ, 50, 7);
    held_pattern(v, 60);
    nevents = 0;
    seq_start(&seq);
    render(17000);
    CHECK(nevents == 1 && events[0].key == 60 && events[0].velocity == 103);
    CHECK(!parts[v]->arp.nheld && parts[v]->keys[ORIGINAL_INPUT_SEQUENCE][60] == 1);
    seq_stop(&seq);
    render(1);
    CHECK(nevents == 2 && events[1].key == 60 && !events[1].velocity);
    CHECK(!parts[v]->arp.nheld && !parts[v]->keys[ORIGINAL_INPUT_SEQUENCE][60]);
    select_preset(v, ORIGINAL_SOUND_SYNTHONE, 0);
    printf("PASS owner %c SuperJ6 arrangement retains direct playback with live arp enabled\n", 'A' + v);
}

int main(int argc, char **argv)
{
    CHECK(argc == 2);
    FILE *f = fopen(argv[1], "rb");
    CHECK(f && !fseek(f, 0, SEEK_END));
    long n = ftell(f);
    CHECK(n > 0 && !fseek(f, 0, SEEK_SET));
    uint8_t *pack = malloc((size_t)n);
    CHECK(pack && fread(pack, 1, (size_t)n, f) == (size_t)n && !fclose(f));
    CHECK(s1_part_set_pack(pack, (uint32_t)n) == 694);
    registering = 2;
    boot();
    engine_guard_enable(0);
    engine_usb_full(0);
    CHECK(plat_cpu2_set(0) == 0);
    for (unsigned v = 0; v < 2; ++v) select_preset(v, ORIGINAL_SOUND_SYNTHONE, 0);
    for (unsigned v = 0; v < 2; ++v) {
        factory_sequence(v);
        factory_chord(v);
        short_gate(v);
        generated_root_off(v);
        adjacent_short_gate(v);
        partitioned_gates(v);
        overlapping_sources(v);
        non_arp_and_toggle(v);
        preset_change(v);
        juno_sequence_bypass(v);
    }
    puts("synthone-sequence-arp: PASS");
    free(pack);
    return 0;
}
