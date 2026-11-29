# Lossless display staging experiments

Both alternatives preserve the 6,240-byte transcript allocation and existing LZ
fallback. They change only how the already rendered nonmodal display band is
packed, not pixels, colors, panel transfer protocol or user controls. The second
codec also encodes exact copies from the previous row.

Through the strict Pro loaded replay, the flat codec attempted 70 bands after the
11-second switch and fell back to LZ on all 70. It cannot explain a performance
improvement. The row codec's first pass encoded all 104 attempted bands but did
not reduce underruns. Both first passes also took different firmware branches
*before* the switch (controller mode was checked before the clock). Their timing
differences are not attributed to compression. The final row test orders the clock
before the mode test and checks the matched PCM prefix.

Host tests built with ASan/UBSan (LeakSanitizer disabled in the sandbox): 94
flat round trips with 506 bounded fallbacks, and 160 row round trips with 440
bounded fallbacks. Truncated streams are rejected. This does not prove native
pixel equivalence across every view.

## Reproduction

Make a clean d0 checkout. Apply the early BREAK patch from the parent checkpoint,
then the ring and Room patches from `locality/` but leave both of their diagnostic
flags off. Keep their layout for exact replay. Apply `display-rle.patch` to that
source; it sets early BREAK routing to 2 in both codec arms. Copy
`ui_stage_rle.h` (flat), or copy `ui_stage_row.h` as `ui_stage_rle.h` (row),
to `firmware/src/app/`. To reproduce the matched row test also apply
`rowgate-timing.patch`.

Build Pro with `rle-flags.txt` and the BREAK-only settings using profile
`d0-rle-v2`, `d0-row`, or `d0-rowgate`. Use the corresponding stage script
from the directory containing the source subdirectory. The stage script
verifies that only one byte in app and ELF differs between the two arms.
Run the usual strict live replay for 16 seconds; use offset 0 and
`--diagnostic-full-tail` without the newer DMA-witness flag. `score.py`
checks that the workload matches and reads the routing counts from the
matching executable and final RAM snapshots. No firmware is promoted.

## Matched decision

The final row run packed all **103** attempted native bands, zero LZ fallbacks.
The binary and ELF arms differ by one data byte. Their first 10 seconds of
captured PCM match byte for byte; both ran the same loaded project and did not
write NOR. The codec **did not improve real-time audio**: 15,271 to 15,315 µs
peak; both report 444 firmware underruns and 443 nonzero repeated halves.
The row kernel may be useful for future canvas memory work, but this prototype
does not reduce allocated RAM, and it is rejected for the current timing build.
