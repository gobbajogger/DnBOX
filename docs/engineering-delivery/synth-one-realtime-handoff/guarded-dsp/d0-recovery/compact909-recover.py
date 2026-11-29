#!/usr/bin/env python3
"""Reconstruct the flag-gated compact 909 pot-metadata donor from retained source."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

PRIOR_BASE = "9e2f8ce7f2d75445e5f0433702db0982f03762d71116c4c1975c713687a4aa3e"
PRIOR_CANDIDATE = "c3285412b5892375889794702436b570137caa2f2619e437eac8a0e5cbf289d4"
ALTERNATE_D0 = "d235710770532422f32e27a409744b478a26d9f742bf36522b3bbc7905bfff62"
PRIOR_PATCH = "d0e92f192cac618ffc2c7b8aca62ef6b915f5eba0425a1d4e3c68cb48b5e0483"
FILE = "firmware/src/dsp/drum909.c"

def exactly_once(text, anchor):
    if text.count(anchor) != 1:
        raise ValueError(f"Expected exactly one occurrence of {anchor!r}")
    return text.index(anchor)

NEW_DESCRIPTOR_BLOCK = r'''#if DNBOX_DIAG_D9_COMPACT_SPEC
/* Linear ranges and pot maps share conversion and descriptor IDs. The
 * public metadata remains in immutable objects with stable addresses. */
enum {
    D9_CV_UNIT = 0x80, D9_CV_BD_TUNE, D9_CV_LEVEL,
    D9_CV_SD_DECAY, D9_CV_ACCENT, D9_CV_SWITCH
};
_Static_assert(X0X_EXP_COUNT <= D9_CV_UNIT,
               "exponential table IDs must precede linear conversions");
typedef struct { x0x_param_t ui; uint8_t field, convert; } d9_pspec_t;

#define ITEM(name, field, def, convert) {{name, 127, def, 0}, field, convert}
#define EXP(name, field, def, table) ITEM(name, field, def, X0X_EXP_##table)
#define LEVEL(def) ITEM("Level", F_LEVEL, def, D9_CV_LEVEL)
#define DRIVE(def) EXP("Drive", F_DRIVE, def, DRIVE)
enum {
    S_BD_TUNE, S_BD_ATTACK, S_BD_DECAY, S_BD_LVL, S_BD_PD, S_BD_PITCH, S_DRIVE0,
    S_DIST, S_REV, S_DLY, S_PAN,
    S_SD_TUNE, S_SD_TONE, S_SD_SNAPPY, S_SD_DECAY, S_SD_LVL, S_SD_DRIVE,
    S_LT_TUNE, S_LT_DECAY, S_MT_TUNE, S_MT_DECAY, S_HT_TUNE, S_HT_DECAY,
    S_TOM_LVL, S_TOM_ATTACK, S_TOM_DRIVE,
    S_RS_LVL, S_RS_TUNE, S_RS_DRIVE,
    S_CP_LVL, S_CP_TUNE, S_CP_TAIL, S_CP_DRIVE,
    S_CH_DECAY, S_CH_LVL, S_OH_DECAY, S_OH_LVL, S_SMP_TUNE,
    S_CR_LVL, S_RD_LVL, S_CY_DECAY, S_ACCENT, S_VEL
};
static const d9_pspec_t d9_pots[] = {
    [S_BD_TUNE]    = ITEM("Tune", F_TUNE, 34, D9_CV_BD_TUNE),
    [S_BD_ATTACK]  = ITEM("Attack", F_ATTACK, 13, D9_CV_UNIT),
    [S_BD_DECAY]   = EXP("Decay", F_DECAY, 90, BD_DECAY),
    [S_BD_LVL]     = LEVEL(94),
    [S_BD_PD]      = ITEM("P.Dpth", F_PDEPTH, 0, D9_CV_UNIT),
    [S_BD_PITCH]   = EXP("Pitch", F_PITCH, 45, BD_PITCH),
    [S_DRIVE0]     = DRIVE(0),
    [S_DIST]       = {{"Dist", 6, 0, &x0x_dist_names[1]}, F_DIST, D9_CV_SWITCH},
    [S_REV]        = ITEM("Rev", F_REV, 0, D9_CV_UNIT),
    [S_DLY]        = ITEM("Dly", F_DLY, 0, D9_CV_UNIT),
    [S_PAN]        = ITEM("Pan", F_PAN, 64, D9_CV_SWITCH),
    [S_SD_TUNE]    = EXP("Tune", F_TUNE, 64, SD_TUNE),
    [S_SD_TONE]    = EXP("Tone", F_TONE, 68, SD_TONE),
    [S_SD_SNAPPY]  = ITEM("Snappy", F_SNAPPY, 64, D9_CV_UNIT),
    [S_SD_DECAY]   = ITEM("Decay", F_DECAY, 41, D9_CV_SD_DECAY),
    [S_SD_LVL]     = LEVEL(58),
    [S_SD_DRIVE]   = DRIVE(36),
    [S_LT_TUNE]    = EXP("Tune", F_TUNE, 66, LT_TUNE),
    [S_LT_DECAY]   = EXP("Decay", F_DECAY, 111, LT_DECAY),
    [S_MT_TUNE]    = EXP("Tune", F_TUNE, 69, MT_TUNE),
    [S_MT_DECAY]   = EXP("Decay", F_DECAY, 100, MT_DECAY),
    [S_HT_TUNE]    = EXP("Tune", F_TUNE, 53, HT_TUNE),
    [S_HT_DECAY]   = EXP("Decay", F_DECAY, 105, HT_DECAY),
    [S_TOM_LVL]    = LEVEL(52),
    [S_TOM_ATTACK] = ITEM("Attack", F_ATTACK, 23, D9_CV_UNIT),
    [S_TOM_DRIVE]  = DRIVE(41),
    [S_RS_LVL]     = LEVEL(103),
    [S_RS_TUNE]    = EXP("Tune", F_TUNE, 62, RS_TUNE),
    [S_RS_DRIVE]   = DRIVE(24),
    [S_CP_LVL]     = LEVEL(122),
    [S_CP_TUNE]    = EXP("Tune", F_TUNE, 63, CP_TUNE),
    [S_CP_TAIL]    = EXP("Tail", F_TAIL, 63, CP_TAIL),
    [S_CP_DRIVE]   = DRIVE(30),
    [S_CH_DECAY]   = EXP("Decay", F_DECAY, 84, CH_DECAY),
    [S_CH_LVL]     = LEVEL(89),
    [S_OH_DECAY]   = EXP("Decay", F_DECAY, 97, OH_DECAY),
    [S_OH_LVL]     = LEVEL(80),
    [S_SMP_TUNE]   = EXP("Tune", F_TUNE, 64, SMP_PITCH),
    [S_CR_LVL]     = LEVEL(47),
    [S_RD_LVL]     = LEVEL(42),
    [S_CY_DECAY]   = EXP("Decay", F_DECAY, 108, CY_DECAY),
    [S_ACCENT]     = ITEM("Accent", F_ACCENT, 42, D9_CV_ACCENT),
    [S_VEL]        = ITEM("Veloc", F_VEL, 127, D9_CV_UNIT)
};
#undef ITEM
#undef EXP
#undef LEVEL
#undef DRIVE

#define D9_FX S_DIST, S_REV, S_DLY, S_PAN
#define D9_TOM S_TOM_LVL, S_TOM_ATTACK, S_TOM_DRIVE, D9_FX
#define D9_ROWS(X) \
    X(DR_BD, S_BD_TUNE, S_BD_ATTACK, S_BD_DECAY, S_BD_LVL, S_BD_PD, S_BD_PITCH, S_DRIVE0, D9_FX) \
    X(DR_SD, S_SD_TUNE, S_SD_TONE, S_SD_SNAPPY, S_SD_DECAY, S_SD_LVL, S_SD_DRIVE, D9_FX) \
    X(DR_LT, S_LT_TUNE, S_LT_DECAY, D9_TOM) \
    X(DR_MT, S_MT_TUNE, S_MT_DECAY, D9_TOM) \
    X(DR_HT, S_HT_TUNE, S_HT_DECAY, D9_TOM) \
    X(DR_RS, S_RS_LVL, S_RS_TUNE, S_RS_DRIVE, D9_FX) \
    X(DR_CP, S_CP_LVL, S_CP_TUNE, S_CP_TAIL, S_CP_DRIVE, D9_FX) \
    X(DR_CH, S_CH_DECAY, S_CH_LVL, S_SMP_TUNE, S_DRIVE0, D9_FX) \
    X(DR_OH, S_OH_DECAY, S_OH_LVL, S_SMP_TUNE, S_DRIVE0, D9_FX) \
    X(DR_CR, S_SMP_TUNE, S_CR_LVL, S_CY_DECAY, S_DRIVE0, D9_FX) \
    X(DR_RD, S_SMP_TUNE, S_RD_LVL, S_CY_DECAY, S_DRIVE0, D9_FX) \
    X(DR_KIT, S_ACCENT, S_VEL)
#define D9_ROW(voice, ...) [voice] = {__VA_ARGS__},
static const uint8_t d9_spec_ids[DR_NUM + 1][DR_MAX_PARAMS] = {D9_ROWS(D9_ROW)};
#undef D9_ROW
#define D9_COUNT(voice, ...) [voice] = sizeof((uint8_t[]){__VA_ARGS__}),
static const uint8_t d9_nspec[DR_NUM + 1] = {D9_ROWS(D9_COUNT)};
#undef D9_COUNT
#undef D9_ROWS
#undef D9_TOM
#undef D9_FX

X0X_COLD static const d9_pspec_t *d9_spec(int voice, int i)
{
    return &d9_pots[d9_spec_ids[voice][i]];
}

static int d9_curve(const d9_pspec_t *s)
{
    if (s->convert < D9_CV_UNIT)
        return CV_EXP;
    return s->convert == D9_CV_SWITCH ? CV_SW : CV_LIN;
}
#else
'''

OLD_CONVERSION = """static float d9_pot_value(const d9_pspec_t *s, int pot)
{
    if (s->curve == CV_EXP)
        return x0x_pot_exp_value(s->exp, pot);
    if (s->curve == CV_SW)
        return (float)pot;
    const float t = (float)pot / 127.0f;
    return s->lo + (s->hi - s->lo) * t;
}

"""

NEW_CONVERSION = """static float d9_pot_value(const d9_pspec_t *s, int pot)
{
    if (d9_curve(s) == CV_EXP)
#if DNBOX_DIAG_D9_COMPACT_SPEC
        return x0x_pot_exp_value(s->convert, pot);
#else
        return x0x_pot_exp_value(s->exp, pot);
#endif
    if (d9_curve(s) == CV_SW)
        return (float)pot;
    const float t = (float)pot / 127.0f;
#if DNBOX_DIAG_D9_COMPACT_SPEC
    static const float ranges[][2] = {
        [D9_CV_UNIT - D9_CV_UNIT] = {0.0f, 1.0f},
        [D9_CV_BD_TUNE - D9_CV_UNIT] = {6.0f, 32.0f},
        [D9_CV_LEVEL - D9_CV_UNIT] = {0.0f, 1.35f},
        [D9_CV_SD_DECAY - D9_CV_UNIT] = {120.0f, 800.0f},
        [D9_CV_ACCENT - D9_CV_UNIT] = {1.0f, 4.0f}
    };
    const float *range = ranges[s->convert - D9_CV_UNIT];
    return range[0] + (range[1] - range[0]) * t;
#else
    return s->lo + (s->hi - s->lo) * t;
#endif
}

"""

def reconstruct(base):
    if "DNBOX_DIAG_D9_COMPACT_SPEC" in base:
        raise ValueError("The source already contains the compact-spec flag")
    first = exactly_once(base, """typedef struct {
    x0x_param_t ui;
    uint8_t field, curve, exp;
    float lo, hi;
} d9_pspec_t;
""")
    end = exactly_once(base, "\nint drum909_nparams(int voice)")
    d_start = exactly_once(base, "const char *const x0x_dist_names[8] = {")
    d_end = exactly_once(base, '\n#define LIN(nm, f, d, lo, hi) { { nm, 127, d, 0 }, f, CV_LIN, 0, lo, hi }')
    if not first < d_start < d_end < end:
        raise ValueError("Legacy blocks occur in the wrong order")
    common = base[d_start:d_end]
    old = base[first:end].replace(common, "")
    # Check the legacy layout before constructing the alternate representation.
    for name, body in {
        "d9_fx0_tail": "DRIVE(0), DIST, SENDS, PAN,",
        "d9_tom_tail": 'LEVEL(52), LIN("Attack", F_ATTACK, 23, 0.0f, 1.0f), DRIVE(41),',
        "d9_smp_tune": 'EXP("Tune", F_TUNE, 64, SMP_PITCH),',
        "d9_cy_decay": 'EXP("Decay", F_DECAY, 108, CY_DECAY),',
    }.items():
        exactly_once(old, f"static const d9_pspec_t {name}[] = {{\n    {body}\n}};")
    exactly_once(old, "X0X_COLD static const d9_pspec_t *d9_spec(int voice, int i)")
    legacy_curve = """
static int d9_curve(const d9_pspec_t *s)
{
    return s->curve;
}
#endif
"""
    data = base[:first] + common + "\n" + NEW_DESCRIPTOR_BLOCK + old + legacy_curve + base[end:]
    exactly_once(data, OLD_CONVERSION)
    data = data.replace(OLD_CONVERSION, NEW_CONVERSION)
    a = exactly_once(data, "X0X_COLD int drum909_param_si(int voice, int i, int pot, float *val)")
    b = exactly_once(data, "/* 909 kick base pitch")
    si = data[a:b]
    lookup = '        return s->exp == X0X_EXP_SMP_PITCH ? X0X_U_RATIO : X0X_U_HZ;'
    exactly_once(si, lookup)
    if si.count("s->curve") != 3 or b <= a:
        raise ValueError("Legacy UI readout differs from the guarded conversion layout")
    si = si.replace("s->curve", "d9_curve(s)")
    si = si.replace(lookup, """#if DNBOX_DIAG_D9_COMPACT_SPEC
        return s->convert == X0X_EXP_SMP_PITCH ? X0X_U_RATIO : X0X_U_HZ;
#else
        return s->exp == X0X_EXP_SMP_PITCH ? X0X_U_RATIO : X0X_U_HZ;
#endif""")
    return (data[:a] + si + data[b:]).encode()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="existing drum909.c")
    parser.add_argument("output_patch", type=Path, help="path for the generated patch")
    parser.add_argument("--allow-alternate-source", action="store_true",
                        help="permit the pinned d0e2d3b source and require the original patch SHA")
    args = parser.parse_args()
    if args.source.resolve() == args.output_patch.resolve() or (
        args.output_patch.exists() and args.source.samefile(args.output_patch)
    ):
        parser.error("output_patch must differ from source")
    original = args.source.read_bytes()
    digest = sha256(original).hexdigest()
    exact = digest == PRIOR_BASE
    if not exact and not (args.allow_alternate_source and digest == ALTERNATE_D0):
        parser.error(f"source SHA {digest} is not allowed; expected {PRIOR_BASE}, "
                     f"or {ALTERNATE_D0} with --allow-alternate-source")
    try:
        candidate = reconstruct(original.decode())
    except ValueError as exc:
        parser.error(str(exc))
    with TemporaryDirectory() as temp:
        base_file = Path(temp) / "base.c"
        candidate_file = Path(temp) / "compact.c"
        base_file.write_bytes(original)
        candidate_file.write_bytes(candidate)
        diff = subprocess.run(["diff", "-u", "--label", "a/" + FILE, "--label", "b/" + FILE,
                               base_file, candidate_file], capture_output=True)
        if diff.returncode != 1 or not diff.stdout:
            parser.error(f"diff failed or did not emit a patch (status {diff.returncode})")
    candidate_hash = sha256(candidate).hexdigest()
    patch_hash = sha256(diff.stdout).hexdigest()
    if patch_hash != PRIOR_PATCH or (exact and candidate_hash != PRIOR_CANDIDATE):
        parser.error(f"reconstruction did not match recorded hashes ({candidate_hash}, {patch_hash})")
    args.output_patch.write_bytes(diff.stdout)
    print("Prior source and recorded donor hashes match." if exact else
          "Original patch hash matches. The alternate candidate source still needs build and replay verification.")
    print(f"Source   {digest}\nCandidate {candidate_hash}\nPatch     {patch_hash}")

if __name__ == "__main__":
    main()
