# Isolate the #649 oscillator bottleneck in the first all-bank pair

At the first full wet six-plus-six callback (musical frame 184832, no already-applied guard), #649's generic voice body costs 3.752918 ms plus 0.961318 ms in the existing band-limited waveform helper. The helper accounts for 3,222 entries for #649 and just 174 for #303. It follows the preset exactly across cores. #303's generic body costs 3.464945 ms. With #649 on the peer, core-0 wait alone accounts for 2.252899 ms of modeled charge. These numbers are scoped emulator instruction costs, not independent wall times to sum across cores. The passive observer matched the six artifacts and every callback record, and all 153 emulator library tests passed. Scope requests now name the exact callback and time window without rebuilding the emulator per fixture.

The opt-in diagnostic checks a conservative folded interval **inside the existing cold kind-0 helper**, then skips both BLEP bodies only if no phase edge can contribute. This is distinct from the old one-edge cold patch, and from changing the generic caller or packed oscillator dispatch. The original rounded shift and full correction remain for everything else. The fixture first rejects stock's redundant quiet work, then matches 493,056 directed K0 binary32 boundary outputs (132,032 bypasses), 4,209,400 shape results and 5,966,080 phase/output checks under UBSan. All 906 catalog plus 13 directed host PCM/state digests match. Vendor Pro links +64 B with same SRAM/pool; the generic renderer, peer wait and `run_job` native bytes and entry points are identical. Other linked image bytes may move.

| Pro case | Peak control → test | Independent missed refills | Firmware late |
|---|---:|---:|---:|
| #303/#649, new warm wet | 13.808 → 13.589 ms | 310 → 310 | 155 → 155 |
| #649/#303, new warm wet | 13.047 → 12.859 ms | 310 → 310 | 155 → 155 |
| #867/#900, old held wet | 12.655 → 12.657 ms | 146 → 147 | 73 → 75 |
| #900/#867, old held wet | 12.788 → 12.788 ms | 161 → 161 | 81 → 81 |

The matched first full-load buffer is 219 µs quicker in #303/#649 order and 16 µs quicker swapped. Both orders still independently miss it. The old forward control also gained four net late **logical** deadlines (five newly late, one recovered across 102 exactly matched sampled S1 callbacks), so it is not safe to call the old workload neutral from peak alone. This case supplies neither of the intended positive K0 oscillator inputs, so the timing loss must not be attributed to the certified K0 quiet calculation. Preserve the measured gain and investigate isolation/placement; do not change default firmware or report a playback pass.

A static decoder counts at least one eligible positive K0 band-limited oscillator in 112 catalog entries (90 with one, 22 with two). This is an input census, not observed native admission, audio qualification, or full-bank timing coverage.

Matched candidate scope (forward): the six artifacts and all callback records remained byte-identical with and without the observer. #649's cold helper was **0.961318 → 0.780886 ms modeled**, the two generic bodies were unchanged in measured charges, #303's helper was unchanged at 0.074218 ms, and core 0 waited **2.252899 → 2.072203 ms**. This is real removed work at the original critical join. The old forward case's altered deadlines are still an unresolved cross-workload issue, not a reason to erase the measured local gain.
