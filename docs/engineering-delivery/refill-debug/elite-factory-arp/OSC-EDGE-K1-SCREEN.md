# Narrow K1 early edge exit also failed the Pro held screen

This version keeps the broad plain path source intact: after a K1 quiet-path rejection, directly take the already required band-limited fallback. Exact host shape/phase and 906 preset/13 edit digests match stock. Pro generic SRAM symbol shrinks by 44 B and app by 48 B, ordinary SRAM/pool unchanged. Actual native result on the same six-plus-six wet controls:

| Pro held order | Peak stock → candidate | Misses /496 | XRUN | Matched S1 frame 204800 |
| --- | ---: | ---: | ---: | ---: |
| #867/#900 | 12.655 → 12.711 ms | 146 → 157 | 73 → 79 | 12.461 → 12.517 ms |
| #900/#867 | 12.788 → 12.853 ms | 161 → 164 | 81 → 83 | 12.788 → 12.853 ms |

No NOR writes, same input and verified same S1 boundary snapshot at the named musical frame. Guard1 in every arm. Do not enable or count either edge reuse as a playback win. The main oscillator finding remains valid, but reusing the repeated edge predicate is not a useful next direction by itself. Next investigate the bigger shared voice architecture, starting from actual per-voice/tile admission and the cost of the generic/held path, not further edge-predicate reshuffles. Pro ELF 91307ed3a113a781cc40412c0596424360221d884af66321a2de4519ce077c32 and FWSC 1f0715b562755e2325f44ece92d831908d94d314146cc6179ff95d4595908674; raw strict receipt 58a45c2ada03c48f955b333214c4bdffab901d2998ebd77966347ec5ef9b1595. Use this patch instead of osc-edge-once.patch with the same diagnostic define and host arithmetic/matrix tests in OSC-EDGE-REUSE.md.
