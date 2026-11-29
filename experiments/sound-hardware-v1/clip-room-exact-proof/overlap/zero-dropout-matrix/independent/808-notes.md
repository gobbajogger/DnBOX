# 808 metal kernel test variants

All variants use the parent e00f689 full-sine diagnostic compositor (Pro,
strict 360 MHz, six held Synth One B notes plus 808/909 sequencer, target
10,809 us) and change only drum808.c from the already composed baseline.
No lowering of polyphony, filter quality, audio rate or panel/BT cadence.

- `candidate.patch`: fixed 6-oscillator loop unroll plus bit-exact reuse of
  opposite-sign cymbal bandpass products. Signed finite binary32 products
  use the same magnitude and original add/sub order; bank state unchanged.
- `cymbal.patch`: just the cymbal part of the combination.
- `bank.patch`: when all oscillators are outside polyBLEP transitions,
  the six weighted squares are exactly representable half-integers; count
  highs instead of summing six floats. Correction path replays original
  order, including old phase step before wrap, and updates drift RNG in
  lane order after emitting all sums. No additional allocations.
- `bank-sram.patch`: relocation only of bank loop to existing boot-copied
  and executable .c1_text. Compiler's ordinary XIP-to-RAM PC-relative call
  exceeds R_PI32V2_LONG_JUMP_23M2 range; use initialized volatile function
  pointer and unchanged 32-frame call sites. The bank constants controlling
  effective operating frequency live in bank_ratio, not the hot loop; the
  hot loop has no cold XIP table access to migrate. This does not change any
  RAM guard or BLE boundary.

The baseline guard allows just 1,764 B of additional executable SRAM under
the reserved Bluetooth address 0x01c01800 (baseline lower code end
0x01c0111c). `readelf -sW` measured bank_block=1480 B, cy_run=2708,
hat_run=1086, cb_run=480, 5754 B excluding voice_run. Larger group placement
cannot fit without changing start-up/guard memory geometry.

Host oracle `check.sh` builds two isolated translation units at -O0/-O2,
compares every binary32 byte of four buffers and all 3,628 state bytes,
and varies trigger velocity, parameters, masks and render span. Combined
unroll/cymbal passed 23,280 blocks, 3,003,501 frames per optimization.
The direct no-edge bank passed the same at -O2 (baseline identical to the
-O2 half of earlier oracle). These host proofs establish mathematical/audio
equality, not native timing qualification.

Initial held results (strict Pro, stock clock):

| Variant | Peak µs | Stale spans | Completed | XIP spare |
|--|--:|--:|--:|--:|
| Full-sine baseline | 15430 | 49 | 341 | 4372 B |
| Combined loop unroll and cymbal | 15952 | 49 | 340 | 1876 B |
| Cymbal alone | 15432 | 49 | 341 | 4324 B |
| No-edge bank | 15783 | 49 | 340 | 3684 B |

Combined kit-only (808, no Synth One voices): 12,953 µs and 34 stale
spans, versus 12,982 µs and 33 stale spans for the unchanged image. All
three variants above are rejected for qualification. Pool margin stayed
27,392 B above reserve.

The linked SRAM image places bank_block at 0x01c0111c (1478 B), with the
existing c1_text ending at 0x01c016e4, leaving 284 B before Bluetooth.
Disassembly has no calls in the relocated bank function. Link passes
with 4344 B XIP and 27,392 B audio pool margin, .data+.bss +16 B.
The direct relocation failure was a linker reach limitation, corrected
only in that test variant with the volatile indirect function pointer.

`cy-split.patch` splits the two 3rd-order bandpasses and clips into small
passes to reduce live-register pressure in the cymbal body. Samples are
still processed in the original order for each recurrence. If cymbal
goes inactive before the end of the 32-frame input, recompute and commit
only the consumed prefix state. It matches the complete host oracle
(23,280 cases, 3,003,501 samples and every state byte at both -O0/-O2).

Bank in SRAM measured 15,410 µs / 49 stale / 341 completed. 20 µs lower
peak is not a dropout improvement; reject as release candidate. All six
test MIDI notes still arrived, and no flash operations occurred.

Split-cymbal finished at 15,922 µs / 49 stale spans / 340 completed.
Link saves 264 B XIP (4636 B free), no static RAM/pool change, but
cannot be used with this regression. Dynamically observed Core 1 user
stack mark first changed word 2052 B below its top vs 2084 B baseline
in these replays; disassembly shows the local cymbal frame increases
from 340 to 580 B plus a small helper frame, so the snapshot is not
a bound for scenes outside the test.
