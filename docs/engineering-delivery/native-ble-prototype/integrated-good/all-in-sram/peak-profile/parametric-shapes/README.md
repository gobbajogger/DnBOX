# Biggest attributable oscillator cost: waveform branches, not rare correction calls

On the exact all-in SRAM peaks, the generic voice body is 3.54–3.66 ms modeled base instruction charge per core. The two inline oscillators take 0.918–1.341 ms per core. Decodable control-transfer instructions account for ~0.278 ms on #867 and ~0.588 ms on #900. Many op rows cannot be classified by the disassembler, so these sum to neither the entire path nor a savings claim. External shape correction was only 34.8–36.6 µs where it was charged. Exact function/body and relocated PC mapping are documented in the parent [peak profile](../README.md).

The parameterized plain leaf chooses one of four exact piecewise affine shapes, replacing the per-shape plain dispatch for supported kinds. Fused multiply-add is exact relative to the old multiply plus add here because positive binary32 phase input is scaled by an exact power of two; the original morph interpolation and unexpected kind path remain. Reused the current all-in SRAM parent directly (no pre-scaled sine confound). The full 906+14 host comparison is byte-exact. The candidate kept the complete pool/Delay and fit at 552,084 app bytes, 588 spare; it moved no state into audio memory. The 80 B coefficient table is in XIP. Sealed ELF `fe40f38fc9eb65617e48dda1a6dadc7ace876d001f4a4653b9835bdcfe5469b0`; same guard code; exact patched SRAM verified at idle and under both active runs. No RAM execution lease, device or radio-on qualification.

| Pro held smoke | Peak before → parametric | Independent failed edges | XRUNs | Guard |
| --- | ---: | ---: | ---: | ---: |
| #867/#900 | 13.091 → 13.228 ms | 343 → 344 | 172 → 173 | 1 → 1 |
| #900/#867 | 13.017 → 12.924 ms | 342 → 348 | 172 → 174 | 1 → 1 |

**Do not retain this variant.** No whole-workload improvement. A table load replacing a branch is an instruction/code change, not demonstrably removed latency. An exact route selector chosen once per stable span (with fallback for moving morph/different lane pairs), or a separately measured SRAM coefficient placement, would be new hypotheses; don't retry this XIP variant unchanged. At the two held endings, current decoded kind pairs are 0/2 on #867 and 1/2 on #900; terminal values alone don't prove all callback admissions.
