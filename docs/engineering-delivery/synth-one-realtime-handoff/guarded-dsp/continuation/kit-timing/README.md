# Isolate the drum work that delays Synth One

Rebuild the original-delay full arrangement from the user-selected checkpoint c3f6a389. The checkpoint's base is 1c6f0ed9 plus the stock-delay-five and five-live-admission patches. Our local diagnostics use the same target flags and settings, pinned Pro kit/program, full original tails, 360 MHz and the fdd1504d fallback replay without independent DMA observation. The local control reproduces the previous archived Pro peak (14.984 ms). Firmware underruns below are a different metric from the archived independently counted DMA refills.

Apply kit-timer.patch with ticks-flags.txt for the attribution arm. The slowest callback (412, 15.096 ms) had the following separate measurements. The two cores' intervals overlap; do not add them to predict the wall deadline, and do not infer exclusive instruction counts. 808 rendering bucket includes any initial body wait. Synth One is the whole A job without its mix stage barrier, not just DSP; it can include its own worker polling. Timer code perturbs the compiled image. With the same workload, measured peak shifted 112 µs, with the same underrun and repeated-half counts.

| Peer stage | Time in worst callback |
|---|---:|
| 909 render and buffer clearing | 4,311 µs |
| 909 mix | 162 µs |
| 808 render and body wait | 4,058 µs |
| 808 stage barrier | 0 µs |
| 808 mix | 160 µs |

The two peer mix passes together took 322 µs; even removing both would not close the multi-millisecond gap. The main Synth One job bucket was 9,995 µs at that callback. Avoid spending time on generic kit mixer housekeeping as the primary fix.

## 808 exact pulse shaper

The 808 shaper candidate bypasses the already-silent state and replaces the negative exponential only where the correctly rounded existing polynomial returns its input exactly. It does not change tail cutoff, timbre, tuning, effects, or voice count. Preserve the original drum808.c alongside the source checkout as drum808-original.c, then use 808-shaper.patch, test-shaper.py and full-808-test.sh. The O0 and O2 oracles each matched 25,165,825 exponential inputs, 2,621,952 shaper frames, and 663,566 full-kit frames including all four buses and every drum-state byte, with retriggers, parameter edits, variable block lengths and masks. Signed-zero checks included.

Native Pro matched stimulus and default flags, enabling only the opt-in shaper code. Peak moved from 14.984 to 14.955 ms, but firmware XRUNs stayed 116 and nonzero same-bank repeats stayed 115. The link uses 128 B more app flash (2,304 B free) and keeps the same 584 B above pool reserve. Do not promote a single 29 µs observation, which is smaller than the perturbation of the timing probe. No installable firmware has been made.

## Same-executable 808 tom routing

The older wide packed-delay test tried moving one extra tom. This tests 0, 1, 2 and 3 on the latest original-delay build. Apply tom-routing.patch (instead of kit-timer.patch) with tom-flags.txt. It keeps 808 sample order, moves only a contiguous prefix to the main core in the established reverse split, and only on eligible Synth One live ARP spans. stage-tom.py changes one diagnostic data byte in the same linked binary with profile c3-live-tom-routing. The host split-order test matched 998,049 frames across O0/O2 (each), including four buses and all kit-state bytes with live parameter changes and retriggers. This tests ordered state equivalence, not mid-job cancellation on a native peer.

| Additional toms on main core | Pro peak | Firmware XRUN | Repeated same-bank halves |
|---:|---:|---:|---:|
| 0 (control) | 15,025 µs | 116 | 115 |
| 1 | 15,158 µs | 116 | 115 |
| 2 | 15,350 µs | 116 | 115 |
| 3 | 15,330 µs | 116 | 115 |

All four preserve the same staged program, all triggered rows, BREAK, effects, and six-note live ARP input. No peak improvement, no underrun improvement. Do not promote. The link kept 2,352 B of app flash and 584 B beyond pool reserve.

The [paired 909 lookup trials](909-pair/README.md) were also rejected. Continue with time and cycles inside the active 909 rendering kernels and the main-core Synth One voice path. This round shows neither kit post-mix cleanup nor a fixed transfer of more of the same work is a plausible multi-millisecond fix. The saved variants are diagnostic only, not an installer or a claim of independent DMA verification.
