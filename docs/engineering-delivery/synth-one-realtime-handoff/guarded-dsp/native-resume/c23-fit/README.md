# C23 flash headroom diagnostic

This opt-in build keeps the full C23 arrangement and copied-code layout. It
combines the exact compact 909 control records recovered at 6359fae and three
size-oriented Chicago compile units. It does not change either model's stock
clock, audio buffer, RAM limits, pool reserve, installer, or load policy.
The C23 diagnostic still disables ordinary load protection to expose full tails.
It is **not** a qualified firmware build.

Use a clean diagnostic checkout at e2baf84eb5eb51bf4f800fad38974c2785aa16e4.
Apply the parent directory's C23 candidate.patch first. Then apply d9-spec.patch
from this directory. Its SHA-256 is
d0e92f192cac618ffc2c7b8aca62ef6b915f5eba0425a1d4e3c68cb48b5e0483.
Do not apply the two-tom prefix from c26-next; with this 909 patch funding it,
the prefix still regressed the 8 s Elite candidate on both measurements.

Use the SDK and toolchain in the parent recipe, X0X_FITTAB_RODATA=1, and this
directory's flags.txt and settings.json with build-diagnostic.py. Keep the
pinned 94197fc8 Elite/Pro templates and all three freshly built assets. Stage
with a per-model artifact directory containing the raw .fwsc, matching ELF,
and xdata.img, fdata.img, and fittab.img. Build the project serializer before
generating both scenario layouts. Copy the live-ARP layout into the isolated
older C23 fixture (or use a runner with explicit layout selection).

    bash check-909-host.sh /absolute/path/to/the/builds/generated-headers

Run that test from the firmware source root with both patches already applied.
It compares the 909 flag off/on at -O0 and -O2, including API names, switch
labels, physical units, initialized kit state, and all four PCM buses. Each
pass checked 11,085 legal pot coordinates and 23,280 render blocks. It does
not cover native Chicago output or replace the firmware playback test.

## Rebuild and compare

Matched 8-second phase-zero, full wet arrangement, stock 360 MHz. The fallback
runner counted firmware XRUNs, not independent DMA refill validity; both
replays had zero skipped cycles and no NOR writes.

| Board | C23 peak / XRUNs | Headroom build peak / XRUNs | App flash free before / after |
| --- | ---: | ---: | ---: |
| Elite | 12.787 ms / 16 | 12.710 ms / 16 | 48 B / 1,916 B |
| Pro | 12.836 ms / 15 | 12.854 ms / 15 | 60 B / 1,928 B |

Both headroom builds retained 688 B of pool margin above reserve. This is
1,868 B of app space per model, not a claimed real-time gain. The Pro peak is
18 microseconds worse in this short comparison. Neither board meets the
10.809 ms limit or zero underruns. Keep the previous installation unchanged.
