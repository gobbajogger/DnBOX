# Corrected stick tile: one-minute Pro replay

Identical active 60-second fixture: Pro #867/#900, six sounding roots each, FX, both drum kits and BREAK, fixture SHA-256 `eabaf47de20a7fb17728299af9e69e0de9b8762ff76485ff6a978fef912e7b8e`; 5170 active refills, 256 MIDI dispatches and terminal bend/damper checked.

| Build | Peak | Failed active refills | Firmware XRUNs | Guard |
|---|---:|---:|---:|---:|
| Pinned baseline | 12.817 ms | 3990 | 2008 | 1 |
| Diode-coordinate only | 12.764 ms | 3868 | 1946 | 1 |
| Corrected stick tile only | 12.725 ms | 3957 | 1989 | 1 |

The corrected absolute flash call clears the prior crash; the entire capture scored. This is an aggregate comparison, not a per-edge paired result. Timing phase is not aligned and live PCM differs with incomplete refills. The host render parity and native call evidence are in the preceding stick checkpoints. The two patches were not combined. Stick leaves 280 B XIP free vs baseline 792 B, with pool margin unchanged at 688 B. It stays experimental: 1.916 ms over the 10.809 ms gate, and worse missed-refill count than coordinate-only despite a lower peak. No production code change, Elite test, or release.

- Stick native ELF SHA-256 `10a9a1b6aaa66ae3997a71f33df8771c0793cbb29fd37dabd77e56aff85aa715`; FWSC `75c681b44609fb4b8a998fa2556089fd64e49ce55e79f789a80110bf4010830c`; complete report `0f3f206c8605817636bcf1419ed77f358d24656dee28099ae32937f5d108a1a4`; DMA `72840de669f53b4d0979bfe90d2f4a05801716c0c979f2e78f66b81951d3f8dc`.
- Baseline native PC profile now matches replay prefixes through edges 407 and 408. The generic Synth One voice routine itself accounts for approximately 3.56–3.58 ms charged on Core 0 and 3.29 ms on Core 1 in both profiled callbacks. These are modeled work costs per core (no stalls or idle), not additive wall time. It stays expensive on both the clean and missed refill; next step is splitting that work into source-aligned control, oscillator/FM and filter spans and selecting a shared optimization, not assuming the tom fix closes the gap.
- Profile hashes, clean and missed: `ed53d0e14e43318e386d529512b9bc4ec724a541f8b9791bc360cfae211342bb`, `85ba574973021b8ea39504a499f6b3bdf4dc7b60c89c2ed53682d4eac5dd6e65`.
