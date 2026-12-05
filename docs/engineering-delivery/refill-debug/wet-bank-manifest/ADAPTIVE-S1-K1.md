# Adaptive S1 experiment: exact K1 levels for a stable span

A renderer variant should only be selected when it removes real work and exactness has been proved. A small isolated host prototype prepares the middle square→pulse level once per stable positive-K1 oscillator span. It guards exact waveform kind and fraction range and requires the same stable control epoch. The existing inclusive integer quiet-edge inequalities and RN-even thresholds remain; the slow path keeps the original unadvanced phase and original fraction. It changes no envelope, RNG, filter, voices, effect tail, or release guard. A caller must prove its parameter snapshot and invalidate on smoothing/modulation/patch changes before this can be used natively.

Root verified **5,483,520** directed and seeded comparisons against the admitted stock K1 branch, including phase wrap, signed thresholds, maximum native step and rejection paths. This is a leaf proof, not integrated engine PCM or timing.

The earlier matched #863/#637 opcode scope confirms the K1 quiet path is actually busy: oscillator 1 goes through it 2,970/3,072 times on each preset, and oscillator 2 does so on #863 only. The middle term runs 1,099 times on either preset's oscillator 1 and 1,159 more on #863 oscillator 2. That also bounds the gain: caching the middle arithmetic alone is only about 8 µs per busy oscillator in this capture, too small to justify another shared-loop layout change. The larger hypothesis is to choose a compact stable leaf once and remove repeated kind/band-limit/fraction dispatch as well, without touching unrelated K0/K2 code. No native optimization is enabled.

Next test whole-engine PCM/state on all 906 plus directed edits, then use an emitting versus non-emitting build with the same layout on the positive pair and an unrelated negative control. Count real branch admissions, DSP work and independent refills in both orders; stop if dispatch overhead offsets the savings.

```sh
cc -std=c11 -O2 -Wall -Wextra -Werror -ffp-contract=off -fsanitize=undefined test-k1.c -o /tmp/test-k1
/tmp/test-k1
```
