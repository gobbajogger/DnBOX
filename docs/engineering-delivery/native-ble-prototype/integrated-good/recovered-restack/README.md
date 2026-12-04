# Restack three previously measured audio reductions

Source comparison is anchored on draft `9d196beeaf87ded023d08e4369ad1d05d82ad2e9`. This is a reproduction checkpoint for an **opt-in Pro experiment**, not an enabled default, release image or native Bluetooth radio-on timing result.

| Recovered implementation | Why it is a separate change |
| --- | --- |
| Outlined linear global reverb | The existing cumulative profile has lane-local Room, but never enables `DNBOX_DIAG_LINEAR_VERB`. This cuts repeated global comb/all-pass bookkeeping and uses the prior size-tested helper; it does not bypass FX or truncate tails. |
| Scalar output handoff in the generic oscillator pair | Carries both contributions directly into the same balance MAC. The archived tag argument no longer exists; phase, processing order and live morph routing are preserved. Distinct from the integer band-limiting admission shortcut already enabled. |
| Inline generic oscillator pair | Carries the existing pair kernel into the generic voice caller. This is separate from changing the scalar handoff, but combined timing is measured, not inferred by summing previous results. |

The full tree has 275 patch archives, of which 204 touch playback or its build/layout. Five exact duplicate groups and 47 shared-hunk groups are unchanged. The source matches 110 requested flags before and 113 here; spelling matches alone do not prove every path runs. Room high-pass, guarded Phaser with its included unroll, integer-edge, and the 4 KiB native Bluetooth audio-bus placement are already in the baseline. Do not apply competing edge-free/BLEP variants or re-add the Phaser unroll. The old 808 tom, 909 diode and noise-LFO approaches had cross-workload regressions; no blanket enable. The permanent SRAM copy still needs its separate protected execution proof.

## Matched build and host evidence

First rebuild with the [existing guarded-Phaser profile](../native-phaser-flags.txt) and then apply [candidate.patch](candidate.patch) to a second identical tree and build [stack-flags.txt](stack-flags.txt). **Use [matched-settings.json](matched-settings.json) for both builds**, not the earlier direct settings. The documented direct settings did not reproduce the earlier flash count on a fresh compile. The shared reproduction profile size-optimizes engine, 808, master, and listed controls; it emits no jump tables in x0x/fxbus because their table bytes showed up as imaginary ROM references in linear disassembly. It retains all normal build, ROM, flash, RAM and pool checks. LLVM release and SDK, radio object, guarded builder, loader and virtual test restrictions are unchanged.

| Rebuilt image | App bytes | Free app flash | Ordinary SRAM allocated | Audio pool allocated |
| --- | ---: | ---: | ---: | ---: |
| Control | 549,580 | 3,092 | 95,456 / 99,840 | 123,728 / 132,864 |
| All three added | 549,924 | 2,748 | 95,456 / 99,840 | 123,728 / 132,864 |

App hashes: control ELF `652a990a173578eb8111c85d736d24d561a742a911d109c398e85a07b3d54953`, stack ELF `be7d09a48cebdcdb1dc07d1f2a9c6f405ec85f5231157961a504ba04d9e4abd4`. The candidate has the actual `rv_tile_position` helper and no standalone `osc_pair`; the control has the standalone pair and no helper. The bank used for Bluetooth and the 4 KiB audio bank do not move. Delay remains full. The existing oscillator harness matches PCM/state for 906 presets plus 14 live edits; digests `a310794e290bd70265c33469d0986aaf49f4da1d3dbf0368df606f15bebfd553` and `539439afeaa1a863744a3574d8d36a7c9b5aae6174ac0a0372c3f52587922b9c`. New direct reverb test is bit-exact for 24,576 stereo/mono/mute/wrap/silence blocks and full effect state. Those are host checks, not a performance result.

## Playback gate

The four matched strict 360 MHz radio-off replays run the same 256-event, 60-second-active tape for unlike presets #867/#900 in each order. Phase starts differ by 16,332 ticks (5.67 µs) between builds, so use the captured cutoffs and report timing and independent failed transfers, not a per-edge causal conclusion. No result or qualification is claimed in this checkpoint until all four have complete independent witnesses. The strict target remains 10.809 ms, zero failed DMA refills, XRUN and overload guard, exact sound preservation, and both board types and full agreed stress suite. No device writes, threshold changes or packages delivered here.
