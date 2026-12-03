/* SPDX-License-Identifier: GPL-3.0-only */
/* Native UI input and DSP readback, with an independent expected control map. */
#define CHICAGO_PRESENTATION_NO_MAIN
#include "chicago_presentation_test.c"

static void turn(int role, int d)
{ now_ms += 1000; enc_acc[role] = d; ui_input_only(); }
static void tap(int button)
{ edges(1u << button, held_keys); edges(0, held_keys); }

static const struct {
    const char *name;
    unsigned banks;
    uint8_t ids[4][4];
} families[] = {
    {"OSCILLATORS",3,{{0,3,5,255},{1,4,6,30},{2,31,146,255}}},
    {"SUB FM NOISE",2,{{7,8,9,255},{10,11,12,255}}},
    {"VOICING",2,{{20,120,21,148},{143,141,142,144}}},
    {"FILTER",2,{{16,17,19,115},{18,149,255,255}}},
    {"ENVELOPES",2,{{22,23,24,25},{26,27,28,29}}},
    {"MODULATION",3,{{13,14,15,255},{45,46,47,255},{150,255,255,255}}},
    {"LFO ROUTING",3,{{48,49,56,52},{50,55,57,54},{51,53,58,59}}},
    {"OUTPUT",2,{{32,34,255,255},{35,36,121,255}}},
    {"ROOM",1,{{37,38,39,40}}},
    {"DELAY",2,{{41,42,43,44},{137,139,64,255}}},
    {"PHASER",1,{{116,117,118,119}}},
    {"MAIN COMP",2,{{122,125,128,131},{134,255,255,255}}},
    {"ROOM IN COMP",2,{{123,126,129,132},{135,255,255,255}}},
    {"ROOM WET COMP",2,{{124,127,130,133},{136,255,255,255}}}
};

static void jump(const char *name)
{
    CHECK(ui.overlay == O_NONE);
    tap(B_SEL);
    CHECK(ui.overlay == O_LIST && ui.list_n == 16);
    int target = -1;
    for (int i = 0; i < ui.list_n; ++i)
        if (!strcmp(pref_name(list_rows[i]), name)) target = i;
    CHECK(target >= 0);
    while (ui.list_sel != target) turn(EN_SELECT, target > ui.list_sel ? 1 : -1);
    tap(B_SEL);
    CHECK(ui.overlay == O_NONE); /* A section lands on knobs, never another menu. */
    CHECK(cur_page() == 0);
}

static unsigned identity(pref_t r)
{
    if (r.kind == R_S1PATCH) return s1_ref_id(r);
    if (r.kind == R_ENG && r.a == T_303 && r.c == ORIGINAL_SYNTHONE_CRUSH) return 34;
    return 255;
}

static void set_test_theme(int light)
{
    const pref_t theme = PR(R_PALETTE, 0, 0, 0);
    int palette = light ? 5 : 0;
    pref_set(theme, palette);
    CHECK(pref_get(theme) == palette && ui_theme_light == light);
}

static void coverage(const char *out)
{
    for (unsigned voice = 0; voice < 2; ++voice) {
        fixture((int)voice, ORIGINAL_SOUND_SYNTHONE);
        uint8_t seen[151] = {0};
        unsigned count = 0;
        for (unsigned family = 0; family < sizeof families / sizeof *families; ++family) {
            jump(families[family].name);
            CHECK(pg.n == families[family].banks);
            for (unsigned bank = 0; bank < families[family].banks; ++bank) {
                if (bank) turn(EN_SELECT, 1);
                CHECK(cur_page() == bank);
                for (unsigned knob = 0; knob < 4; ++knob) {
                    pref_t ref = pg.r[cur_page()][knob];
                    unsigned id = families[family].ids[bank][knob];
                    CHECK(identity(ref) == id);
                    if (id == 255) { CHECK(ref.kind == R_NONE); continue; }
                    CHECK(ref.b == voice && !seen[id]++);
                    unsigned serial = engine_bass_choice_serial();
                    uint8_t peer[NPARAMS_MAX];
                    memcpy(peer, proj.sound.v[T_303][voice ^ 1], sizeof peer);
                    int before = pref_get(ref), max = pref_desc(ref)->max;
                    int d = before == max ? -1 : 1;
                    turn(EN_K1 + (int)knob, d);
                    audio();
                    CHECK(pref_get(ref) == before + d);
                    CHECK(engine_bass_choice_serial() == serial);
                    CHECK(!memcmp(peer, proj.sound.v[T_303][voice ^ 1], sizeof peer));
                    ++count;
                }
                if (family == 4) {
                    int slots[4]; ui_adsr_t envelope;
                    CHECK(adsr_stage_slots(cur_page(), slots) == 15);
                    adsr_values(&envelope, cur_page());
                    CHECK(envelope.enabled == 4);
                    s1_patch_value value;
                    CHECK(engine_s1_patch_read(voice, bank ? 26 : 22, &value));
                    CHECK(envelope.attack == value.physical);
                }
                if (!voice) for (int light = 0; light < 2; ++light) {
                    set_test_theme(light);
                    char name[80];
                    snprintf(name, sizeof name, "s1-%02u-%u-%s", family, bank, light ? "light" : "dark");
                    shot(out, name);
                }
            }
        }
        CHECK(count == 92);
        for (unsigned id = 0; id < sizeof seen; ++id) {
            int expected = (id < 60 && id != 33) || (id >= 115 && id <= 137) ||
                id == 139 || id == 64 || (id >= 141 && id <= 144) || id == 146 || id >= 148;
            CHECK(seen[id] == expected);
        }
    }
}

static double pixel_luminance(uint16_t pixel)
{
    unsigned rgb = swap16(pixel);
    double channels[3] = { ((rgb >> 11) & 31) / 31., ((rgb >> 5) & 63) / 63., (rgb & 31) / 31. };
    for (int i = 0; i < 3; ++i) {
        double c = channels[i];
        channels[i] = c <= .04045 ? c / 12.92 : pow((c + .055) / 1.055, 2.4);
    }
    return .2126 * channels[0] + .7152 * channels[1] + .0722 * channels[2];
}

/* Compare the native text crop against a sample of its adjacent background. */
static void text_contrast(const char *label, int x1, int y1, int x2, int y2, int bg_x, int bg_y)
{
    double bg = pixel_luminance(fb[bg_y * 240 + bg_x]), best = 1.;
    for (int y = y1; y <= y2; ++y) for (int x = x1; x <= x2; ++x) {
        double value = pixel_luminance(fb[y * 240 + x]);
        double contrast = value >= bg ? (value + .05)/(bg + .05) : (bg + .05)/(value + .05);
        if (contrast > best) best = contrast;
    }
    if (best < 4.5) fprintf(stderr, "%s text contrast %.2f:1\n", label, best);
    CHECK(best >= 4.5);
}

static void themed_shots(const char *out, const char *screen)
{
    for (int light = 0; light < 2; ++light) {
        char name[96];
        set_test_theme(light);
        snprintf(name, sizeof name, "s1-%s-%s", screen, light ? "light" : "dark");
        shot(out, name);
        if (!strcmp(screen, "chooser-first")) {
            /* Second row excludes selected fill, border and chevron. */
            text_contrast("chooser row", 8, 46, 101, 58, 120, 50);
            /* Only the BPM digits, excluding transport, dirty dot and battery. */
            text_contrast("header BPM", 183, 4, 200, 13, 203, 9);
        }
    }
}

static void navigation(const char *out)
{
    fixture(0, ORIGINAL_SOUND_SYNTHONE);
    jump("OSCILLATORS");
    sound_t before = proj.sound;
    unsigned serial = engine_bass_choice_serial();
    engine_bass_on_velocity(0, 60, 0, 0, 100); audio();
    turn(EN_SELECT, -1); /* First bank wraps to SOUND. */
    CHECK(pg.r[cur_page()][0].kind == R_BENGINE);
    tap(B_EDIT); /* PARA crosses back to the first oscillator bank. */
    CHECK(identity(pg.r[cur_page()][0]) == 0);
    turn(EN_SELECT, 1); turn(EN_SELECT, 1); turn(EN_SELECT, 1);
    CHECK(identity(pg.r[cur_page()][0]) == 7); /* Next family, no menu. */
    CHECK(!memcmp(&before, &proj.sound, sizeof before));
    CHECK(engine_bass_choice_serial() == serial);
    float level; unsigned stage, gate;
    CHECK(engine_s1_envelope_view(0, 0, &level, &stage, &gate) && gate);
    tap(B_SEL);
    CHECK(ui.overlay == O_LIST);
    for (unsigned k = 0; k < 4; ++k) turn(EN_K1 + (int)k, 1);
    turn(EN_ALGO, -1); /* From A this direction would select B on a panel. */
    CHECK(ui.part == PART_303A);
    int pattern = seq_cue_of(&seq, ui.part);
    if (pattern < 0) pattern = seq.ppat[ui.part];
    int direction = pattern == NPAT - 1 ? -1 : 1;
    turn(EN_PRESET, direction);
    CHECK(seq_cue_of(&seq, ui.part) == pattern + direction);
    CHECK(ui.overlay == O_LIST && !memcmp(&before, &proj.sound, sizeof before));
    turn(EN_PRESET, -direction);
    audio();
    CHECK(!memcmp(&before, &proj.sound, sizeof before));
    CHECK(engine_bass_choice_serial() == serial);
    patch();
    CHECK(ui.overlay == O_NONE && identity(pg.r[cur_page()][0]) == 7);
    CHECK(engine_s1_envelope_view(0, 0, &level, &stage, &gate) && gate);
    engine_bass_off_note(0, 60);
    jump("ARPEGGIATOR");
    CHECK(pg.n == 2 && pg.r[0][0].kind == R_ARP && pg.r[1][0].kind == R_ARP);
    themed_shots(out, "arp-0");
    turn(EN_SELECT, 1);
    themed_shots(out, "arp-1");
    jump("SOUND");
    CHECK(pg.n == 1 && pg.r[0][0].kind == R_BENGINE);
    themed_shots(out, "sound");
    tap(B_SEL);
    CHECK(ui.list_sel == 15 && !strcmp(pref_name(list_rows[ui.list_sel]), "SOUND"));
    themed_shots(out, "chooser-last");
    for (int i = 0; i < 15; ++i) turn(EN_SELECT, -1);
    CHECK(ui.list_sel == 0 && ui.list_top == 0);
    themed_shots(out, "chooser-first");
    CHECK(ui_menu_arrow(1) == 1 && ui.overlay == O_NONE);
    CHECK(identity(pg.r[cur_page()][0]) == 0);
}

static void navigation_cycle(void)
{
    /* Expected first binding identifies each visual bank, including ARP and SOUND. */
    pref_t expected[32];
    unsigned total = 0;
    for (unsigned f = 0; f < sizeof families / sizeof *families; ++f) {
        for (unsigned b = 0; b < families[f].banks; ++b)
            expected[total++] = PR(R_S1PATCH, 0, 0, families[f].ids[b][0]);
    }
    expected[total++] = PR(R_ARP, ARP_F_ON, 0, 0);
    expected[total++] = PR(R_ARP, ARP_F_LENGTH, 0, 0);
    expected[total++] = PR(R_BENGINE, 0, 0, 0);
    CHECK(total == 32);
    jump("OSCILLATORS");
    for (int direction = 1; direction >= -1; direction -= 2) {
        for (unsigned step = 0; step < total; ++step) {
            unsigned index = direction == 1 ? step : (total - step) % total;
            pref_t want = expected[index], got = pg.r[cur_page()][0];
            if (want.kind == R_S1PATCH) CHECK(identity(got) == want.c);
            else CHECK(got.kind == want.kind && got.a == want.a);
            CHECK(ui.overlay == O_NONE);
            turn(EN_SELECT, direction);
        }
        CHECK(identity(pg.r[cur_page()][0]) == 0);
    }
}

static void remember_families(void)
{
    fixture(0, ORIGINAL_SOUND_SYNTHONE);
    CHECK(!engine_bass_select_preset(1, ORIGINAL_SOUND_SYNTHONE, 0, &proj.sound));
    audio();
    CHECK(engine_bass_bank(0) == ORIGINAL_SOUND_SYNTHONE &&
          engine_bass_bank(1) == ORIGINAL_SOUND_SYNTHONE);
    jump("DELAY");
    turn(EN_SELECT, 1);
    turn(EN_ALGO, -1);
    CHECK(ui.part == PART_303B);
    jump("ROOM");
    turn(EN_ALGO, 1);
    CHECK(ui.part == PART_303A && identity(pg.r[0][0]) == 41);
    turn(EN_ALGO, -1);
    CHECK(ui.part == PART_303B && identity(pg.r[0][0]) == 37);
}

/* Native glyph band only. The label and numeric value are outside this crop. */
static void env_depth_glyph(void)
{
    fixture(0, ORIGINAL_SOUND_SYNTHONE);
    jump("FILTER");
    pref_t depth = pg.r[0][2];
    CHECK(identity(depth) == 19);
    uint16_t baseline[2][32][43];
    for (int end = 0; end < 2; ++end) {
        int target = end ? pref_desc(depth)->max : 0;
        pref_set(depth, target); audio();
        CHECK(pref_get(depth) == target);
        ui.touched = -1; ui.msg_until = 0;
        draw_main(); draw_knobs();
        for (int cell = 0; cell < 2; ++cell) {
            int left = cell ? 130 : 12; /* ENV DEPTH and unrelated CUTOFF. */
            int different = 0;
            for (int y = 0; y < 32; ++y) {
                const uint16_t *pixels = &fb[(y + 59) * 240 + left];
                if (!end) memcpy(baseline[cell][y], pixels, sizeof baseline[cell][y]);
                else different |= memcmp(baseline[cell][y], pixels, sizeof baseline[cell][y]) != 0;
            }
            if (end && !cell) CHECK(!different);
            if (end && cell) CHECK(different); /* Changing depth alone updates its own glyph. */
        }
    }
}

/* The glyph crop deliberately excludes the parameter label and value. */
static void filter_pixels(pref_t cutoff, uint16_t out[25][42])
{
    cv_begin(240, 64, SOUND_BASE);
    draw_s1_control(cutoff, pref_get(cutoff), 0, 0, 60, 66, 1);
    for (int y = 0; y < 25; ++y) memcpy(out[y], cv_px + (y + 20) * 240 + 9, sizeof out[y]);
}

static void filter_mode_glyph(void)
{
    fixture(0, ORIGINAL_SOUND_SYNTHONE);
    jump("FILTER");
    pref_t cutoff = pg.r[0][0], resonance = pg.r[0][1], type = pg.r[0][3];
    uint16_t baseline[25][42], changed[25][42];
    pref_set(cutoff, 65); audio();
    pref_set(type, 2); audio();
    pref_set(resonance, 0); audio(); filter_pixels(cutoff, baseline);
    pref_set(resonance, 127); audio(); filter_pixels(cutoff, changed);
    /* Butterworth high-pass has no resonance input. */
    CHECK(!memcmp(baseline, changed, sizeof baseline));
    pref_set(type, 1); audio(); filter_pixels(cutoff, changed);
    CHECK(memcmp(baseline, changed, sizeof baseline));
    memcpy(baseline, changed, sizeof baseline);
    pref_set(resonance, 0); audio(); filter_pixels(cutoff, changed);
    /* Band-pass opens up as its resonance decreases. */
    int narrow = 0, wide = 0;
    for (int y = 0; y < 16; ++y) for (int x = 0; x < 42; ++x) {
        narrow += baseline[y][x] == swap16(SOUND_INK);
        wide += changed[y][x] == swap16(SOUND_INK);
    }
    CHECK(wide > narrow);
}

static void lfo_phase_glyph(void)
{
    fixture(0, ORIGINAL_SOUND_SYNTHONE);
    jump("MODULATION");
    pref_t shape = pg.r[0][0];
    CHECK(identity(shape) == 13);
    pref_set(shape, 1); audio();
    cv_begin(240, 64, SOUND_BASE);
    draw_s1_control(shape, pref_get(shape), 0, 0, 60, 66, 1);
    /* A square wave starts low in the DSP, then goes high. */
    CHECK(cv_px[39 * 240 + 18] == swap16(SOUND_INK));
    CHECK(cv_px[29 * 240 + 40] == swap16(SOUND_INK));
}

static void compound_macro_glyphs(void)
{
    static const struct { int engine, id; } cases[] = {
        {ORIGINAL_SOUND_CHICAGO, 6}, {ORIGINAL_SOUND_MIAMI, 8}, {ORIGINAL_SOUND_MIAMI, 10},
    };
    for (unsigned i = 0; i < sizeof cases / sizeof *cases; ++i) {
        fixture(0, cases[i].engine);
        pref_t ref = PR(R_ENG, T_303, 0, cases[i].id);
        int maximum = pref_desc(ref)->max;
        for (int end = 0; end < 2; ++end) {
            cv_begin(240, 64, SOUND_BASE);
            orig_strip_glyph(ref, end ? maximum : 0, 11, 10, SOUND_INK);
            int thumb = end ? 35 : 12;
            for (int x = 11; x < 37; ++x)
                CHECK((cv_px[16 * 240 + x] == swap16(SOUND_INK)) == (abs(x - thumb) <= 1));
        }
    }
}

static void arp_rate_glyph(void)
{
    fixture(0, ORIGINAL_SOUND_SYNTHONE);
    jump("ARPEGGIATOR");
    pref_t speed = pg.r[0][3];
    CHECK(speed.kind == R_ARP && speed.a == ARP_F_SPEED);
    uint16_t slow[20][42];
    for (int fast = 0; fast < 2; ++fast) {
        int value = fast ? 11 : 0;
        pref_set(speed, value); audio();
        CHECK(pref_get(speed) == value);
        cv_begin(240, 64, SOUND_BASE);
        draw_s1_control(speed, value, 0, 0, 60, 66, 1);
        int differs = 0;
        for (int y = 0; y < 20; ++y) {
            const uint16_t *pixels = cv_px + (y + 20) * 240 + 9;
            if (fast) differs |= memcmp(slow[y], pixels, sizeof slow[y]) != 0;
            else memcpy(slow[y], pixels, sizeof slow[y]);
        }
        if (fast) CHECK(differs);
    }
}

static void arp_step_glyphs(void)
{
    pref_t length = PR(R_ARP,ARP_F_LENGTH,0,0), gate = PR(R_ARP,ARP_F_GATE,0,0);
    cv_begin(240,64,SOUND_BASE);
    CHECK(sound_arp_field(length,4,30,37,SOUND_INK));
    CHECK(cv_px[34*240+13] == swap16(SOUND_INK));
    CHECK(cv_px[34*240+32] == swap16(SOUND_INK));
    CHECK(cv_px[34*240+36] == swap16(SOUND_LINE));
    CHECK(cv_px[34*240+29] == swap16(SOUND_BASE)); /* space between groups */
    CHECK(cv_px[39*240+13] == swap16(SOUND_LINE));

    cv_begin(240,64,SOUND_BASE);
    CHECK(sound_arp_field(gate,99,30,37,SOUND_INK));
    CHECK(cv_px[35*240+13] == swap16(SOUND_INK));
    CHECK(cv_px[39*240+47] == swap16(SOUND_INK));
    CHECK(cv_px[34*240+30] == swap16(C_LINE));
}

/* Paint the real value formatter in its panel cell width. Use the actual ink
 * bounds so fallback type, combined units, and negative signs all count. */
static void extreme_readouts(void)
{
    fixture(0, ORIGINAL_SOUND_SYNTHONE);
    for (unsigned family = 0; family < sizeof families / sizeof *families; ++family) {
        jump(families[family].name);
        for (unsigned bank = 0; bank < families[family].banks; ++bank) {
            if (bank) turn(EN_SELECT, 1);
            unsigned columns = 0;
            while (columns < 4 && pg.r[cur_page()][columns].kind != R_NONE) ++columns;
            int width = columns == 4 ? 59 : columns == 3 ? 78 : columns == 2 ? 118 : 232;
            for (unsigned k = 0; k < columns; ++k) {
                pref_t ref = pg.r[cur_page()][k];
                for (int end = 0; end < 2; ++end) {
                    int target = end ? pref_desc(ref)->max : 0;
                    pref_set(ref, target); audio();
                    CHECK(pref_get(ref) == target);
                    cv_begin(240, 32, 0);
                    s1_panel_value(ref, target, 120, 3, width, 0xffff);
                    int left = 240, right = -1, top = 32, bottom = -1;
                    for (int y = 0; y < 32; ++y) for (int x = 0; x < 240; ++x) {
                        if (!cv_px[y * 240 + x]) continue;
                        if (x < left) left = x;
                        if (x > right) right = x;
                        if (y < top) top = y;
                        if (y > bottom) bottom = y;
                    }
                    if (bottom - top + 1 < 11 || left < 120-width/2+1 || right > 120+width/2-1)
                        fprintf(stderr, "value bounds id=%u pos=%d cell=%d ink=%d..%d height=%d\n",
                                identity(ref), target, width, left, right, bottom-top+1);
                    CHECK(bottom - top + 1 >= 11);
                    CHECK(left >= 120-width/2+1 && right <= 120+width/2-1);
                }
            }
        }
    }
}

static void mod_wheel_editor(const char *out)
{
    static const char *const labels[] = {"OFF", "CUTOFF", "RATE", "RATE"};
    for (unsigned voice = 0; voice < 2; ++voice) {
        fixture((int)voice, ORIGINAL_SOUND_SYNTHONE);
        jump("MODULATION");
        for (unsigned bank = 0; bank < 2; ++bank) turn(EN_SELECT, 1);
        CHECK(!strcmp(pg.title[cur_page()], "MOD WHEEL"));
        pref_t route = pg.r[cur_page()][0];
        CHECK(identity(route) == 150 && !strcmp(pref_name(route), "TARGET"));
        CHECK(pref_desc(route)->max == S1_MOD_ROUTES - 1);
        s1_patch_value saved[3], current;
        unsigned ids[] = {16, 15, 47};
        for (unsigned i = 0; i < 3; ++i) CHECK(engine_s1_patch_read(voice, ids[i], &saved[i]));
        for (unsigned choice = 0; choice < S1_MOD_ROUTES; ++choice) {
            pref_set(route, (int)choice); audio();
            CHECK(pref_get(route) == (int)choice);
            char value[16], unit[8];
            pref_value(route, value, unit);
            CHECK(unit[0] == 0);
            if (choice < 4) CHECK(!strcmp(value, labels[choice]));
            else CHECK(value[0] && strcmp(value, "OFF"));
            for (unsigned i = 0; i < 3; ++i) {
                CHECK(engine_s1_patch_read(voice, ids[i], &current));
                CHECK(current.physical == saved[i].physical);
            }
            if (!voice && (choice < 4 || s1_mod_target(choice) == 126)) {
                char name[48];
                snprintf(name, sizeof name, "s1-wheel-route-%u", choice);
                shot(out, name);
            }
        }
    }
}

/* Every advertised destination must use its live value for the next real
 * target-knob edit. CRUSH is deliberately included: it uses R_ENG, while the
 * other Synth One targets use the native patch editor. */
static void mod_wheel_target_takeover(void)
{
    for (unsigned voice = 0; voice < 2; ++voice) {
        for (unsigned choice = 1; choice < S1_MOD_ROUTES; ++choice) {
            fixture((int)voice, ORIGINAL_SOUND_SYNTHONE);
            const unsigned id = (unsigned)s1_mod_target(choice);
            s1_patch_value route, value;
            CHECK(engine_s1_patch_read(voice, S1_EXTRA_MOD_ROUTE, &route));
            CHECK(engine_s1_patch_set(voice, route.revision, S1_EXTRA_MOD_ROUTE, choice) == S1_EDIT_QUEUED);
            audio();
            int found = 0;
            for (unsigned family = 0; family < sizeof families / sizeof *families && !found; ++family)
                for (unsigned bank = 0; bank < families[family].banks && !found; ++bank)
                    for (unsigned knob = 0; knob < 4 && !found; ++knob) {
                        if (families[family].ids[bank][knob] != id) continue;
                        jump(families[family].name);
                        for (unsigned page = 0; page < bank; ++page) turn(EN_SELECT, 1);
                        const pref_t ref = pg.r[cur_page()][knob];
                        CHECK(identity(ref) == id);
                        engine_bass_mod((int)voice, 96); audio();
                        int expected = 127 - 96; /* CRUSH's existing knob domain runs high Hz to low. */
                        if (id != 34) {
                            CHECK(engine_s1_patch_read(voice, id, &value));
                            expected = (int)s1_extra_position(id, value.physical);
                        }
                        int before = pref_get(ref), max = pref_desc(ref)->max;
                        if (before != expected) fprintf(stderr, "wheel target readback id=%u part=%u expected=%d got=%d\n", id, voice, expected, before);
                        CHECK(before == expected);
                        const int delta = before == max ? -1 : 1;
                        turn(EN_K1 + (int)knob, delta); audio();
                        CHECK(pref_get(ref) == before + delta);
                        CHECK(engine_bass_perf((int)voice, 2, 1) < 0);
                        engine_bass_mod((int)voice, 64); audio();
                        CHECK(engine_bass_perf((int)voice, 2, 1) == 64);
                        found = 1;
                    }
            CHECK(found);
        }
    }
}

int main(int argc, char **argv)
{
    CHECK(argc == 2); boot(); run_ms(50); engine_guard_enable(0);
    filter_mode_glyph(); lfo_phase_glyph(); compound_macro_glyphs(); arp_rate_glyph(); arp_step_glyphs();
    env_depth_glyph(); navigation(argv[1]); navigation_cycle(); remember_families(); coverage(argv[1]); extreme_readouts();
    mod_wheel_editor(argv[1]);
    mod_wheel_target_takeover();
    printf("PASS %u Synth One direct UI checks; 92 sound controls on both parts, wheel destinations, navigation, chooser ownership, ADSR and filter glyph\n", checks);
    return 0;
}
