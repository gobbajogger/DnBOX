# Independent review of generic oscillator descriptor reuse

**Decision. Proceed to private native fit.** Reviewed against published PR 1029 commit `a75116c5f96cbd975feb18aff89a18f3b29e4041`. The historical H29/H30 source and timing evidence concern a different baseline.

In candidate/s1c.c at lines 322–362 the first actual generic oscillator pair decodes both positions. The upper segment clamp makes 3 an unambiguous invalid marker for defined conversions. Both phase reads, advances, per-voice step/dt, amplitude products and band-limited interpolation retain their original arithmetic. The ladder is untouched. Prepared steady-edge passes a null descriptor pointer only through a branch that bypasses osc_pair. Zero frames execute no generic oscillator pair.

At lines 3044–3053 the owner only keeps descriptors across serial samples when the compact/no-sequencer fixed scan returns no moving control. A moving slot invalidates the pair each sample before smoothing and lazy decoding. Other eligible builds invalidate each sample. Upper commit workers at line 2287 have their own stack pair and private synth copy. Split admission includes both I1 and I2, and lower prefill at line 3195 advances LFO and voice state without writing waveform positions inside its inner loop. No scratch pointer is published in a tile or retained on rollback. Mono and ungrouped recovery calls receive fresh scratch. No persistent fields, arena or lease allocations change.

I checked patch and source hashes, the source branches and the author’s retained host receipts. The 9,116,528-byte host trace compares PCM, normalized state and arena data. It exercises both owners, overlapping outputs, zero-frame invalid positions, worker completion and partial/empty/declined work. The decode witness on six voices over 16 samples counted 192 original decodes, versus 2 fixed serial, 32 moving serial and 4 fixed split/partial. These count algorithm evaluations. No new test or build was run for this review.

**Native gates still open**

- Link baseline and candidate with identical flags. Record flash, permanent and leased ranges, pool reserve, full delay capacity and both cores’ stack headroom.
- Audit the actual linked calls involving generic voice, osc_pair and shape_morph, including compiler-generated callees and correct entry resolution from XIP and copied SRAM. The descriptor changes the generic call signature and the compiler’s inlining opportunities.
- Compare actual-target PCM and full semantic state in scalar, split and prefix-recovery cases. Exercise band-limited phase boundaries and supported copy/lease modes.
- Score only the production-clock full arrangement with its complete load, guards and dropout counters.

## Next experiment if waveform reuse disappoints

**First choice. Reuse the two generic semitone ratios on demand for one render call or worker invocation.** Baseline s1c.c lines 587–589 recompute the same nonzero exponential per oscillator on each generic voice control tick. The compact mapping at lines 110–114 reads SEMI1/SEMI2 directly from targets 3 and 4. They are absent from the smoothed list. In the existing baseline factory trace, #893 has +24/+12, #660 has 0/0, and #289/#797 both have −12/−12. Six generic voices each ticking once on #893 execute twelve source-level exponential evaluations, with only two distinct input expressions. The gain depends on target code generation and control-tick coverage. #660 already skips both exponentials and is a regression check.

Scope sharing to the compact/no-sequencer renderer with separate owner/worker-local storage. Fill on the first actual generic control tick and recompute on each new render/worker invocation. Keep the exact integer cast, zero branch and exp2f argument; preserve each voice’s original base/ratio/pitch arithmetic and tick cadence. Scalar, unsupported and prepared routes retain existing behavior. An effective trial must outperform the cost of scratch/argument handling on #893 while holding #660 and the prepared control. A live edit between calls, sparse/offset control ticks, and a declined or interrupted peer should compare PCM and post-state exactly. Avoid a persistent cache tied to setter callbacks because raw writes and program initialization can bypass it.
