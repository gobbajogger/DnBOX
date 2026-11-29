# Shared FX/master tail experiments, diagnostic-only
Gold reference is pinned full-cycle sine Pro stock-clock six-held Synth One plus
both kit sequences: 15,430 µs peak, 341 completed halves, 49 nonzero stale PCM
spans and 50 late flags. Unchanged controller, seed, project and emulator binary.
This is the dry preset's **mixed firmware** baseline, not an effects-only trace.

Fresh target-compiled offsets + matched native ELF/RAM readback show the
shared send delay was quiet at the end (`dl_quiet=dlen=79200`).
Shared Room code was still active (`rv_quiet=417 < 9548`).
The separate master subsystem has DJF off, compressor and look-ahead on, with
active PUMP state, volume 0.498291. This describes final RAM, not every block;
measured runtime behavior should not be inferred from it alone.

* Compressor-off steady limiter: only a test of an unrepresentative route;
  host sweep passed, actual native link succeeded at 3,988 B XIP spare. It
  does not address the heavy workload's active compressor, so no candidate
  replay or release selection.
* `active.patch`: exact settled-volume active stereo compressor, PUMP and
  look-ahead. Keep compressor scalars and ring index local without changing
  sample order, rounding, threshold, meter, state or gain interpolation.
  Existing general path keeps DJF/automation/ramping and short sample spans.
  Complete old-v-new master PCM/state A/B passed at -O0, -O2 and -O3 LTO.
* `shared-room.patch`: four warm shared Room comb histories are independent.
  Keep their cursor/damping values local across a render span, preserving
  per-sample codec and allpass order and the left/right reduction including
  initial +0. Old-v-new mono/stereo PCM/state/ring A/B passed at -O0, -O2 and
  ASan/UBSan with LeakSanitizer disabled.

A host match is exact transformation evidence, not release qualification.
No user data, firmware publication, or device _write_ from these trials.

| Stock 360 MHz Pro mixed replay | Peak µs | Completed halves | Nonzero stale spans | Late flags | XIP free |
|---|---:|---:|---:|---:|---:|
| Full-sine pinned comparator | 15,430 | 341 | 49 | 50 | 4,372 B |
| Active master specialization | 15,943 | 340 | 49 | 50 | 3,444 B |
| Shared Room comb-local | 15,442 | 341 | 49 | 50 | 4,372 B |

Both candidates leave 27,392 B of usable pool headroom above the 8,192 B
reserve. Shared Room comb-local matches the entire comparator PCM digest
(`57f84d0d83f06a98a4d59a3b05badbc5a265d27a9e513271bdd7768c9e9c5b`,
233,823 stereo frames) but did not improve deadlines. Neither candidate
is selected. These are Pro diagnostic results only; no failed variant was
promoted or labeled qualified for Elite.
