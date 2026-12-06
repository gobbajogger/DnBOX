# Cache just the exact kind-0 oscillator dispatch

Base: the prior combined 808+Room native diagnostic, not Nightly. This does not change defaults, apply a force mask, touch device data or weaken the 160-row release gate. It avoids duplicating the paired oscillator kernel. The existing 0/1/2 shape decoder never returns 3; use it only in the generic cache to combine BLE plus kind 0. The smoothed I1/I2 update refreshes it as needed; the raw morph entry still receives untagged kinds. All phase arithmetic, BLEP tests, FM, noise, voice order, FX and samples are unchanged.

## Root cause and direct measurements

On the exact original Pro #827 peak at edge 378, the inlined LP recurrence accounts for 481.07 µs of charged work per core; it is not a separately pipelinable 4-stage block. The oscillator region spends 604.05 µs on control flow, including two taken mode/kind checks per oscillator per voice, and about 201.44 µs on stack accesses. C enum FTYPE is 115: #827/#657 are LP, #900 is BP. Reading t[114] is not the filter type.

Pinned tag Pro ELF `ff34a9ec4b4907c7e5a33c5b6a30daceb5ece93c0dde901013251b9b1c45018c`, Elite `869237a533b3e0395a60e98eb5e8bd4216360d8157c1cf97139c41a0694014a4`. App flash free **452 B Pro / 444 B Elite** (+272 B each), permanent code **50,820 B** (−276 B), 84,816 B delay-backed code, 688 B above RAM pool reserve, zero queue, both exact 6,974 relative-transfer audits pass. Apply `k0-kind-tag.patch` and rebuild with `flags.txt`. Host test goes red with no tag admissions, green against full exact 906 preset pack, 23,438 spans tagged. The extra 13 directed edit workloads include BLE on→off→on, phase wrap and smoothing across exact bin thresholds, 1,163 tags. Stereo PCM and live voice/filter/envelope state, RNG and LFO stream digests match the baseline. The cached representation itself differs intentionally. Independent source review found no new worker correctness issue. The host comparator stubs the asynchronous worker.

| 8.5 s fixture | Pro baseline → tag peak/XRUN | Elite baseline → tag peak/XRUN | Guard |
|---|---|---|---|
| Dual #827 | 13.394/175 → **13.127/170** | 13.396/175 → **13.124/170** | 1 each |
| #657+#900 held | 12.838/163 → 13.057/170 | 12.872/162 → 13.036/170 | 1 each |
| Dual #900 authored ARP | 13.641/161 → 13.828/166 | 13.644/160 → 13.826/166 | 1 each |
| #827 + Chicago | 10.635/0 → **10.464/0** | 10.632/0 → **10.470/0** | 0 each |

The clean #827+Chicago DAC streams are byte-identical and all 671 independent refills pass. Full arrangement render timing holds on both models for that control only. Heavy runs still have true failed refills and guard, so do not claim whole-capture parity when their failure time differs.

Passive same-image observers matched all four artifacts (raw DAC, independent DMA trace, RAM, NOR) before using their stage or cost data. At matched 184+72+256 geometry, Pro #657+#900 still uses mask 0x0a for all spans. A readiness advances 269 µs cumulatively relative to local span starts, B slows 231 µs, while 909 changes only 4.4 µs. On dual authored #900, the same 20+236+256 route slows A/B 181/195 µs; the two next worst matching geometries agree. Not a dispatcher mask regression.

Independent per-op charge classes confirm the difference. Dual #827 generic body saves **261.929 µs per core**: about 209 µs control and 54 µs stack; FP and other memory classes are unchanged. On unlike #657+#900, the generic body for A saves 260.718 µs. B adds 194.563 µs (+148.641 control, +57.407 stack, −11.484 other, FP and other memory unchanged). This is an actual model charge change, not just flash cache estimation. With the same selected DSP whitelist, the modeled Pro dual #827 two-core floor is now **10.9499 ms** vs 11.2183, excluding overhead; therefore it still cannot meet 10.809 by route shuffling alone. Unlike ideal floor 10.7045 ms still leaves little room for overhead. See `voice-op-class.py` and pinned replay windows. Don't promote this arm until the non-kind-0 path is resolved.

## Adjacent envelope reuse after freeing space

Two experimental patches together: apply `adjacent-after-kind-tag.patch` after the tag, then add `-DDNBOX_DIAG_S1_ENV_ALIAS=1`. Earlier adjacent-only code could not link. On the compact tag base, Pro now fits 84 B XIP, 51,192 B permanent/84,816 B delay-backed and unchanged 688 B above pool reserve (6,992 transfers). Exact host PCM/state and 906/13 checks pass. Full 3.86M/461K alias hits and directed same/mismatch/attack edge tests admit 160/0/0. Pro did not improve versus the tag alone: held unlike 13.092/170, dual #827 13.166/171, clean 10.478/0 with zero guard/refill failures and identical DAC. Keep disabled. Protected limits were not relaxed.

A one-line native layout hint (`cold-bias-after-kind-tag.patch`, after the tag) directs the original non-kind-0 fallback to the common layout. No semantic flag or threshold changes. Pro keeps 372 B XIP free/+688 B pool margin. Strict short Pro results: dual #827 13.241/173; #657+#900 12.901/158; authored dual #900 13.686/163; #827+Chicago 10.441/0, zero guard and exact clean DAC. This recovers most of the non-kind-0 regression while giving back part of the #827 gain. All three dual cases retain guard and missed DMA refills, no release. Further exact phase/duration checks are separate.
