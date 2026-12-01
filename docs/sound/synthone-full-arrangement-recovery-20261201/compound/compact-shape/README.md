# Compact shape: host verification passed

The private shared phase-BLEP candidate has passed host comparison against native shape commit `c11779906889bb20de72f7da6df621f162415aa9`. Its production source and patch are unchanged from the source-only proposal.

- Baseline source SHA-256: `7956bcb8d97b8d323d8728574a3a4db1bda3b3843cbb49a3e7e93073dad57384`.
- Candidate source SHA-256: `038a617be26bfd9ca0d80c764f49c156ffc8769d6c606792ffc8d6a3091d8a76`.
- Patch SHA-256: `737d947b14acf22fb186cc419e1ce194d9599c5cd48cb58cf5305fa0eb08b076`.

`host-receipt.json` records the executed commands and frozen inputs/outputs. `PLAN.md` and `identities.json` preserve the earlier source-only preparation state; this README and the host receipt supersede their verification status.

## Results

| Host comparison | Exact matches |
|---|---:|
| Morph primitive | 3,183,753 |
| Plain shape helper | 3,183,753 |
| Bandlimited shape helper | 3,183,753 |
| Total raw float-bit comparisons | **9,551,259** |

The real inline helper's new explicit phase correction argument is supplied only to the candidate wrapper. Plain calls pass zero, and bandlimited calls pass the real unchanged candidate `blep(t, dt)` result. No output normalization or tolerance is applied. The directed/random corpus includes negative/zero/positive/raw fractions, NaNs, infinities, signed zeros, negative dt, all shape branches, and nextafter neighbors of phase/edge boundaries. This is not exhaustive over all binary32 combinations.

The full host DSP harness also matches **9,116,528 bytes** of PCM, normalized engine state and effect arena storage exactly, SHA-256 `1b8ca50b6249ff67c7ff9a7d9735aeb53038b0223f7bb9198ceba4bc9ba0b663`. It covers 906 factory programs plus INIT with 17-frame smokes, directed six-voice/two-owner scenarios, full/partial/failed/declined synchronous worker publication, short output/aliasing cases, both band-limiting modes, changing controls including negative wave positions, filter types, note/mono/release transitions, live delay retiming, and zero-length NaN/Inf controls.

The source-cost witness reports two BLEP evaluations on both c1177990 and this compact candidate. No source-count speed gain is claimed; compaction aims to share emitted code while retaining the verified shape candidate's direct pulse/saw path.

## Remaining gates

No native compiler, microprobe or firmware guest ran for this compact candidate. Actual flash savings, branch speculation, register/stack pressure, target bit equivalence and full-arrangement timing remain unverified. The parent owns the serialized native compute window. The user’s zero-dropout and full-tail requirements remain unmet.
