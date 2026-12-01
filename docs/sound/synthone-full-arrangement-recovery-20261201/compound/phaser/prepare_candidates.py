#!/usr/bin/env python3
"""Extract frozen source and write independent phaser proposals; no tests/builds."""
from pathlib import Path
import argparse
import datetime
import difflib
import hashlib
import json
import subprocess

BASE = "f4dc922ec54f675852b015ada0fe6500136b743e"
FILE = "firmware/src/dsp/s1c/s1u.c"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Source anchor is not unique: " + old[:80])
    return text.replace(old, new, 1)


def coefficients(text):
    text = replace_once(
        text,
        "static float phaser_ch(float r[4][3], float *fb, float in, float lfo, float width, float fbk, float sr)",
        "static float phaser_ch(float r[4][3], float *fb, float in, float lfo, float f4, float f5, float fbk, float sr)",
    )
    text = replace_once(
        text,
        "    float g = expf(-3.14159f * width / sr), f4 = g * g, f5 = -2.0f * g, m = 1.5f, t[4];",
        "    float m = 1.5f, t[4];",
    )
    return replace_once(
        text,
        "    float pl = phaser_ch(p->rec[0], &p->out[0], *l, sl, width, fbk, sr);\n"
        "    float pr = phaser_ch(p->rec[1], &p->out[1], *r, cl, width, fbk, sr);",
        "    /* Both channels use the same width and sample rate. Keep each\n"
        "     * coefficient expression and the two channel updates unchanged. */\n"
        "    float g = expf(-3.14159f * width / sr), f4 = g * g, f5 = -2.0f * g;\n"
        "    float pl = phaser_ch(p->rec[0], &p->out[0], *l, sl, f4, f5, fbk, sr);\n"
        "    float pr = phaser_ch(p->rec[1], &p->out[1], *r, cl, f4, f5, fbk, sr);",
    )


def cosine(text):
    helper = """/* The positive-normal stage angles in [1/64, 1] need no range reduction.
 * In the original fm_cosf, floor(0.5 + angle/(2*pi)) is +0, all three
 * subtractions preserve angle, and angle + pi/2 remains below pi.
 * Keep every other bit pattern on the original path, including NaN/Inf. */
#ifdef S1C_FASTMATH
FM1_RENDER_CODE(phaser_stage_cos) static float phaser_stage_cos(float angle)
{
    fm_bits_t bits;
    bits.f = angle;
    if (bits.u - 0x3c800000u <= 0x03000000u)
        return fm_sin_pi(angle + 0.5f * FM_PI);
    return cosf(angle);
}
#else
#define phaser_stage_cos cosf
#endif

"""
    text = replace_once(text, "/* ---- phaser ---- */", helper + "/* ---- phaser ---- */")
    return replace_once(
        text,
        "    for (k = 0; k < 4; k++) { t[k] = r[k][1] * cosf(m * w / sr); m *= 1.5f; }",
        "    for (k = 0; k < 4; k++) { t[k] = r[k][1] * phaser_stage_cos(m * w / sr); m *= 1.5f; }",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    args = parser.parse_args()
    out = Path(__file__).resolve().parent
    plan = out / "TEST-PLAN.md"
    if not plan.is_file():
        raise ValueError("Write the test plan before preparing candidate source")
    plan_before = plan.read_bytes()
    base = subprocess.check_output(["git", "-C", str(args.source), "show", BASE + ":" + FILE])
    text = base.decode()
    c1, c2 = coefficients(text), cosine(text)
    composed = cosine(c1)
    if composed != coefficients(c2):
        raise ValueError("The source transformations do not commute")
    paths = {}
    for name, code in (("base", text), ("coefficients", c1), ("cosine", c2), ("composed-preview", composed)):
        directory = out / name
        directory.mkdir(exist_ok=True)
        source = directory / "s1u.c"
        source.write_text(code)
        row = {"path": str(source), "bytes": len(source.read_bytes()), "sha256": sha(source.read_bytes())}
        if name in ("coefficients", "cosine"):
            # One context line keeps the two independent nearby edits
            # composable without either patch depending on the other's text.
            patch = "diff --git a/" + FILE + " b/" + FILE + "\n" + "".join(difflib.unified_diff(
                text.splitlines(True), code.splitlines(True), fromfile="a/" + FILE, tofile="b/" + FILE, n=1))
            path = directory / "candidate.patch"
            path.write_text(patch)
            row["patch"] = {"path": str(path), "bytes": len(path.read_bytes()), "sha256": sha(path.read_bytes())}
        paths[name] = row
    shared = {}
    for filename in ("firmware/src/dsp/s1c/s1u.h", "firmware/src/dsp/fastmath.h",
                     "firmware/hal/fm_mac.h", "firmware/app.ld"):
        data = subprocess.check_output(["git", "-C", str(args.source), "show", BASE + ":" + filename])
        shared[filename] = {"bytes": len(data), "sha256": sha(data)}
    receipt = {
        "status": "SOURCE_ONLY_UNTESTED", "prepared_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "baseline_commit": BASE, "baseline_path": FILE, "baseline_sha256": sha(base),
        "generator_sha256": sha(Path(__file__).read_bytes()),
        "test_plan_preceded_candidate_files": True, "test_plan_sha256_at_preparation": sha(plan_before),
        "mutable_production_paths": [FILE], "shared_frozen_sources": shared,
        "candidates": paths, "source_transformations_commute": True,
        "runtime_tests_executed": 0, "compiler_invocations": 0, "guest_invocations": 0,
        "scope": "Mechanical frozen-source extraction and proposal generation only. Source composition is not behavioral equivalence.",
        "fit": {"f4_elite_xip_headroom": 412, "f4_permanent_headroom": 1060,
                "root_reported_shape_image_cost": 288, "shape_composed_xip_headroom": 124,
                "shape_composed_permanent_headroom": 772, "candidate_fit_measured": False},
    }
    (out / "preparation.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({"status": receipt["status"], "baseline": sha(base),
                      "candidate_sha256": {name: row["sha256"] for name, row in paths.items()},
                      "patches": {name: row["patch"]["path"] for name, row in paths.items() if "patch" in row}}, indent=2))


if __name__ == "__main__":
    main()
