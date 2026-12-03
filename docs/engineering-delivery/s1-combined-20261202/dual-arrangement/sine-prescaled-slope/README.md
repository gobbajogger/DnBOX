# Pre-scaled sine segments: exact scalar probe, not a firmware change

The existing 257-word sine table computes an adjacent subtraction and scales the low 24 phase bits on each lookup. Cache an aligned (base, scaled slope) pair per segment at boot. The scaled slope is the original rounded subtraction times 2^-24. A binary32 can represent every low-24-bit integer exactly; scaling it down and scaling the already-rounded slope down by a power of two give the same exact product, with no subnormal, underflow, or overflow for nonzero fractions at any of the 256 observed slopes. Both routes use the same multiply/add rounding, including signed-zero segment endpoints. No change to FM phase increment, oscillator rate, phase state, lookup interpolation, envelope, or filter.

```sh
cc -O2 -ffp-contract=off -DSCALE=0x1p-23f check.c -o red && ./red  # expects 1
cc -O2 -ffp-contract=off -DSCALE=0x1p-24f check.c -o green && ./green
cc -O3 -ffp-contract=off -DSCALE=0x1p-24f -DFULL_DOMAIN check.c -o full && ./full
```

Mutation with twice the scale: 16,896,138 mismatches out of 16,908,288. Correct fast check: zero. Full host binary32 domain: 4,294,967,296 phases, zero. The exact 65 table inputs are extracted from the tag33 source's `sin_quarter` initializer; host proof, not a DSP integration test.

The isolated r3 native object (`pi32v2/bin/clang -target pi32v2 -mcpu=r3 -mfprev1 -ffp-contract=off -fno-fast-math -O2 -c native.c`) emits aligned paired loads and the same MAC with two fewer floating-point operations. Isolated text 44 -> 32 B; theoretical table cost +1,020 B if it replaces all old table readers, +2,048 B if retained alongside. Neither full link nor all-consumer integration is proven. Do not place data in a protected bank. Benchmark only if it combines with a larger exact rewrite or broader multi-consumer benefit.

Existing strict Pro op trace, verified ELF `adc326983bf3c19ff9c67fe61bbdbcd45e25128bd67db35ab18c7b1ff348101e`, window ticks 38776637774–38876907854, log SHA256 `c4cbde6f8e8b1d2fa67affb1b90e0569b2988395f3d5b97f5cfc18bbacff38f4`: physical PC alias translation +0x3f8180. The four FM FP ops at XIP 0x2007c82, 0x2007c92, 0x2007cf2 and 0x2007d02 each retired 6,144 times per core, 67,584 eighth-cycles each. Gross cost 93.867 µs/core across the recorded window (not a single refill result). Sub oscillator at 0x2007be4 and 0x2007bfc adds 46.933 µs on C1 only across that window. Does not include any changed cache, compiler, address-generation, or spill effects. Do not count the core charges as wall time.

Separate filter audit: the earlier native low-pass history-resident leaf removed per-sample state transfers, but the whole removable state/coefficient/dispatch envelope was at most 176 µs gross on the measured C1 callback before staging and saving registers. Band-pass is already inline with two state words; the full recurrence only cost 158.9 µs on the measured C0 callback, with required arithmetic dominating. No new filter or FM release improvement established. No target, defaults, deployment or hardware change.
