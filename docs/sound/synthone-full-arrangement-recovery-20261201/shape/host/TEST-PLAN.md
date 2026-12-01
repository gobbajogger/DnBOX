# Shape morph exact optimization: test plan

Baseline: corrected placement `f4dc922ec54f675852b015ada0fe6500136b743e`.
No production changes are made before the first cost-contract failure.

## Required behavior and risks

- Preserve binary32 output exactly for every tested shape, phase, step and morph fraction.
- Never replace a fraction-one morph with its second shape: the original subtraction, multiplication and addition remain observable in floating point.
- Retain triangle expression `t < .5 ? 4*t - 1 : 3 - 4*t`.
- Reuse the pure common BLEP result within one morph call only; no retained state or worker sharing.
- Preserve pulse wrapping and arithmetic: `u = t + 1 - w`, optional `u -= 1`, and `y += blep(u,dt) - blep(t,dt)`.
- Keep all other shape and raw-control cases on their original path.

## Tests, written first

1. Extract and compile real baseline/candidate oscillator functions, changing names only; count calls at the entry of the unchanged real BLEP body. Before any optimization, require the candidate pulse-to-saw call to perform at most two BLEP evaluations. The unchanged baseline must fail this requirement with three. This is a source evaluation count, not a native timing assertion.
2. Compare raw float bits for directed phase boundaries (zero, pulse edges, half-cycle, one, BLEP edges, nextafter neighbors), positive/zero/negative/exceptional dt, fractions including negative zero, zero, fractional, exactly one and NaNs, and all shape branches. Include random finite and raw-bit cases. Avoid undefined integer conversions by calling shape_morph directly in the raw corpus.
3. Compare all 906 factory patches plus INIT through the actual DSP and existing PCM/state/arena trace harness, with both owner instances, six voices, short blocks, worker full/partial/failed/declined publication, changing wave positions, BLE on/off, filter types, note/release/mono transitions, output aliasing, live delay retime, and zero-length NaN controls.
4. Run a deliberate fraction-one shortcut mutant and ensure the differential test rejects it; preserve the first counterexample.
5. Native compilation, native equivalence and arrangement timing remain separate gates requiring the parent's serialized compute grant. Host equivalence does not prove target equivalence or timing. Native linked disassembly must establish whether the early triangle path actually avoids speculative divisions and whether the shared correction saves work.

No clock, voice, effect, polyphony, tail, memory-tier or preset changes are allowed. The candidate must fit the remaining flash/SRAM budget and existing relocation audit before any replay.
