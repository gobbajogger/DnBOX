# 909 packed ADPCM byte reuse, opt-in diagnostic
Apply `packed.patch` to the local-attack + square-sub stack described in ../further-attack. Use the same native flags. It retains the loaded packed byte for the second nibble within each render carry run; predictor calls and recurrence order are unchanged. No persistent RAM. Native XIP free 556 B Elite / 564 B Pro, 16 B less free than the baseline; pool reserve margin still 688 B. Do not enable by default based on these experiments.

`bash host-exact.sh BASE CANDIDATE FLAGS` compares the full 7,648-byte 909 state and all four output buses for 23,280 spans at each of O0 and O2. Separate instrumentation recorded 825,581 nibble requests served by 415,123 packed byte loads, with 89,162 wraps, 2,157 odd-entry spans and 821 onset/retrigger entries.

Phase-zero 8.5-second native full-arrangement tests (one six-note S1 lane, Chicago, authored FX, both kits and BREAK), identical fixture per pair:

| Board and case | Base → packed peak | Packed guard | Packed XRUN / independently failed |
|---|---:|---:|---:|
| Elite #657 | 10.915 → 10.902 ms | 1 | 0 / 0 of 671 |
| Pro #657 | 10.923 → 10.911 ms | 1 | 0 / 0 of 671 |
| Elite #627 | 11.401¹ → 11.400 ms | 1 | 0 / 0 of 671 |
| Elite #900 | 10.621¹ → 10.627 ms | 0 | 0 / 0 of 671 |

¹ Local-attack-only control, not an isolated packed-byte A/B. No claimed timing win. The #900 Elite DAC is byte-identical to this unguarded control. #657 Pro DAC is byte-identical to its own attack+square control and to the packed Elite result; Elite DAC is **not** identical to its own guarded attack+square baseline, so this is not general end-to-end audio parity. No NOR writes. Host equivalence is not a release receipt. The guarded #657/#627 rows remain rejected, and no firmware default or Nightly changes are included.
