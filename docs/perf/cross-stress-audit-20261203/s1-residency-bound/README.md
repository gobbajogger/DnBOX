# Structural Synth One register-residency check

Read-only receipts plus a single small linkerless Pi32/r3 object probe.
No workspace source edits, build, link, replay, device or Git changes.
`./inspect.sh > ladder.pi32.txt` compiles isolated ladder algebra using
actual native fm_mac, -O2, no FP contraction, no fast math. The probe
is feasibility/codegen only, not native parity or full-build evidence.
`python3 -B traffic_audit.py > traffic.json` verifies the pinned exact
Pro ELF SHA and scans both independent archived opcode windows.

## Structural candidate tested: voice-major resident filter run

Split within a short stable-coefficient run: produce the exact per-voice
pre-filter samples in original frame-major order, then process each
uninterrupted filter run in voice order, keeping its five h values
in Pi32 registers. Restore the original per-frame gain/pan, slot sum
order and stereo/FX order before downstream work. In particular, this
is not moving the whole current voice kernel into a tile unchanged:
the recurrence itself would stop reading/writing a struct every sample.

The probe succeeded at the isolated register goal: scalar leaf is
138 B, resident block leaf 174 B. Disassembly from 0x26 to 0x98
contains only input load and output store, no per-sample accesses to
filter state or stack. The old five h states are loaded before it and
committed after it. Stateful feedback and both rounded substeps stay.
The extra leaf requires 13 saved registers (including return) once per
run and four stack bytes; for a real implementation those are not free.

On both critical C1 e361/e484, the existing resident-eligible ladder
traffic is capped by:
- Five native state-load instructions (53.333 modeled µs);
- Four native stores for the five state words (58.667 µs);
- Both coefficient loads, constructing 0.5, and multiplying kfb (38.400 µs);
- The entire shared LP topology dispatch (25.600 µs).
**Total 176 µs gross** even if all this vanished on every frame.
The staged method adds term writes/reads and block setup, filter edits
and short spans reduce admission, and e361/e484 C0 uses different
topologies. The native register result therefore does not justify
integration for a common >=0.3 ms target.

## Why transposing the full generic kernel is not free

* **RNG:** actual unsigned LCG updates are in frame-major voice order.
  Changing loop order replaces another voice's noise stream unless each
  owned cohort starts with exactly the original per-frame/per-voice RNG
  value. A stride jump is exact modulo 2^32 only on runs whose active
  noisy voice count and ordering are fixed. A terminal RNG match alone
  misses PCM corruption. HFR and other possible shared RNG readers require
  original ordering or explicit reservation. Noisy cutoff and amplitude
  multiplies still need exact per-frame LFO values.
* **Control and LFO:** the owner advances parameter smoothing, portamento,
  route/LFO state before each group. Control update then reads that
  frame's LFOs and the just-updated voice envelope. In the general active
  path kc counters tick every eight voice samples in these captures,
  but phases can differ across voices, and first attacks/dying/reused
  notes/control edits/ARP/ownership splits break assumed cohorts. The
  coefficient cache must key exact controller, cutoff and resonance,
  not just topology. Old gain/osc/feedback state has to be committed at
  every real owner boundary. Wet-only state and uses of the LFO must see
  their original per-frame snapshots; preserve signed zeros, FTZ,
  expression rounding and accumulation order.
* **Ordering:** preserve per-sample sum in normal slot order and
  first/last one-voice worker contributions, not a vector sum or
  voice-major scalar running sum. A paused or held-tail cohort might
  reuse 4–7 samples; a wider block only becomes exact with either
  explicit per-frame control snapshots plus voice-specific control
  edges or a stronger per-voice admission proof. A drain could still
  cost flash, SRAM and latency, even when PCM matches.
* **Register budget:** both filter pass temporaries, five filter state
  words, current two oscillator phases + sub + mod + carrier, pointer,
  gains, FM, two envelopes, LFOs, bounds and outer samples cannot
  all inhabit the 16 native integer/FPU registers. Adding spills or a
  second stage merely moves traffic. Existing grouped kernel's explicit
  stack traffic on these hard windows is 280–309 µs plus 48 µs ABI/core;
  much is required locals and wire state. Claiming recoverable 300 µs
  would require eliminating nearly all of it AND avoiding new scratch.
  x86 codegen is not evidence Pi32 does so.

## Prior tests not duplicated

Generic tile report (/tmp/dnperf/tile-report/README.md) used exact LCG
skip, sourced LFO values, preserved sum order and authenticated no-KR
4–7-frame admission. The grouped O2 + XIP-setup matched native A/B PCM,
but #867+#900 13.376→13.519 ms and #657+#900 13.358→13.487 ms,
all still 176 XRUNs and 352/669 independent failures. The older O2 test
also hit flash/RAMHOT bounds. Existing frame-control cache likewise
matched host parity and worsened the native #867+#900 outcome.
Different phase-batched variants increased Core 1 stack usage
(1,632→1,856/1,884 B) and previously failed timing. This new probe only
answers whether filter state itself can be kept resident, not whether
another tile wrapper pays.

## Disposition

Reject resident-filter stage as a >=0.3 ms direction using real measured
gross charges, despite successful codegen. Do not claim no possible
future structural general solution. A credible full-voice candidate
would first have to show >=864,000 removable strict eighth-cycles on
each measured hard core *after* its added scratch, argument and branch
work, while keeping the exact live-route state and event timeline. No
current measured bundle meets that condition.
