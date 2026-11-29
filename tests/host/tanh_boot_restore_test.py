"""Check exact decoded float words and rejection of a corrupted generated table.

Run: python3 tests/host/tanh_boot_restore_test.py build/smk37/gen/x0x_drum_tables.h
"""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("tables", type=Path)
args = parser.parse_args()
header = args.tables.read_text()
source = (ROOT / "firmware/src/dsp/drum909.c").read_text()
decoder = source[source.index("static X0X_COLD int d9_tanh_decode("):]
decoder = decoder.split("\n#endif", 1)[0]

def body(name):
    return re.search(r"\b" + name + r"\[[^\]\n]*\]\s*=\s*\{([^}]+)\}", header, re.S)[1]

tag = re.search(r"#define X0X_TANH_BOOT_TAG (0x[0-9a-f]+u)", header)[1]
raw = body("x0x_tanh_raw")
packed = body("x0x_tanh_uleb3")
test = r"""
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define X0X_COLD
#define X0X_TANH_N 1024u
#define X0X_TANH_BOOT_TAG TAG
typedef union { float f; uint32_t u; } fm_bits_t;
static const float ref[] = {RAW};
static const uint8_t compressed[] = {PACKED};
DECODER
static struct { uint32_t lo; float f[1026]; uint32_t hi; } out;
static void witness(void) {
    assert(out.lo == UINT32_C(0x31415927));
    assert(out.hi == UINT32_C(0x6af3cd7e));
}
static void bad(const uint8_t *p, size_t n) {
    assert(!d9_tanh_decode(p, p+n, out.f));
    witness();
}
int main(void) {
    assert(sizeof ref == sizeof out.f && sizeof compressed == 1078);
    out.lo = UINT32_C(0x31415927);
    out.hi = UINT32_C(0x6af3cd7e);
    assert(d9_tanh_decode(compressed, compressed+sizeof compressed, out.f));
    assert(memcmp(ref, out.f, sizeof ref) == 0);
    witness();
    for (size_t n=0; n<sizeof compressed; ++n) bad(compressed,n);
    uint8_t changed[sizeof compressed+1];
    memcpy(changed, compressed, sizeof compressed);
    for (size_t i=0; i<sizeof compressed; ++i) {
        for (unsigned b=1; b<256; b<<=1) {
            changed[i] ^= (uint8_t)b;
            bad(changed, sizeof compressed);
            changed[i] ^= (uint8_t)b;
        }
    }
    changed[sizeof compressed] = 0;
    bad(changed,sizeof changed);
    puts("1026 exact words; 9703 malformed streams rejected, canaries intact");
    return 0;
}
"""
test = test.replace("TAG\n", tag+"\n").replace("RAW",raw).replace("PACKED",packed).replace("DECODER",decoder)
with tempfile.TemporaryDirectory() as td:
    p = Path(td)
    (p/"test.c").write_text(test)
    for opt in ("-O0", "-O2"):
        subprocess.run(["cc", "-std=c11", "-fno-fast-math", "-ffp-contract=off", opt,
                        str(p/"test.c"), "-o", str(p/"test")], check=True)
        subprocess.run([str(p/"test")], check=True)
