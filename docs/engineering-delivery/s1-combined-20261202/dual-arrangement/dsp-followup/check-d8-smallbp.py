#!/usr/bin/env python3
"""Compare rounded generic/short sine for all admitted binary32 BP inputs."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(sys.argv[1]).resolve()
fast = (root / "firmware/src/dsp/fastmath.h").read_text()
d8 = (root / "firmware/src/dsp/drum808.c").read_text()
generic = re.search(r"FM_ONE float fm_sin_pi\(float x\)\n\{.*?\n\}", fast, re.S)
short = re.search(r"static inline __attribute__\(\(always_inline\)\) float bp_small_sine\(float x\)\n\{.*?\n\}", d8, re.S)
assert generic and short
two_pi = re.search(r"^#define TWO_PI_SR (\S+)", d8, re.M)
assert two_pi
head = """#include <stdint.h>
#include <stdio.h>
#include <inttypes.h>
typedef union { float f; uint32_t w; } Bits;
static float fm_mac_add(float a, float b, float c) {
    volatile float product = b*c;
    return a+product;
}
#define FM_ONE static
"""
test = """
int main(void) {
    /* bp_set clamps hz to >=20; sine sees w and w/2. */
    Bits lo = {.f = TWO_PI_SR * 20.0f * 0.5f};
    Bits hi = {.f = 0.09f};
    for (uint32_t w=lo.w; w<=hi.w; ++w) {
        Bits x={.w=w}, a={.f=fm_sin_pi(x.f)}, b={.f=bp_small_sine(x.f)};
        if (a.w != b.w) {
            fprintf(stderr, "diff %08" PRIx32 ": %08" PRIx32 " vs %08" PRIx32 "\\n",
                    w, a.w, b.w);
            return 1;
        }
    }
    printf("Checked %" PRIu32 " inputs; zero differences.\\n", hi.w-lo.w+1);
}
"""
with tempfile.TemporaryDirectory() as d:
    out = Path(d) / "checker"
    c = Path(d) / "checker.c"
    c.write_text("\n".join([head, "#define TWO_PI_SR " + two_pi[1], generic.group(), short.group(), test]))
    subprocess.run(["cc", "-O2", "-std=c11", "-fno-fast-math", "-ffp-contract=off", str(c), "-o", str(out)], check=True)
    subprocess.run([str(out)], check=True)
