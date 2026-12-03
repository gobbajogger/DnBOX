# Late authored A/B and independent delay return host proof

## Actual worst callback

Both late stage timelines reproduced each original one-minute replay's exact full DMA trace, full PCM digest and complete MIDI dispatch. Stock and fused render callback 4895 with the same jobs 24474/24476/24478, spans 88/168/256 and mask 0x0A. Render elapsed 11.831 → 12.700 ms (+869 µs). The aggregate stage 2→3 interval (808 mix publication through Bass A publication) accounts for +737 µs of the change. Stage 3→4 is near 64 µs in both; do not conclude that Bass B's DSP suddenly became slower. Stage markers include overlap/waits and are not exclusive function cost.

An important confound: matched callback starts at 63.590714 s stock and 62.987239 s fused. Both replay the same USB tape, but the fused callback is ~7 ms after B's 62.980 s note-on, and stock callback is after the 63.250/63.330 s pitch-bend resets. Ordinal, span, and job equality therefore **does not prove equal control or voice state**. For 165 late callbacks with exact matching ordinal/shape/job IDs, the median elapsed delta was −33 µs, while this callback is genuinely slow on the release workload. Diagnose it without calling the tom arithmetic the cause. The next paired observer charges the exact two callback windows, checking the same complete DMA/PCM/MIDI on both.

Stock late timeline SHA-256 `0a56f4f38545ec28eed7aa66a8609685c57b1f6f65ab7496234d1992c2469760`; fused `5c2d9dd35c693dfe3b11076170acfb2638a8a2a2cbd643aa5b063f9e991f7543` (uncompressed bytes). Observer `2d211a94e53f775c2e70ef2de2d240c0c265e26e9b76093f176889ad7220b0ff`.

## Independent host proof: delay return computation ahead of ordered mixing

Set `DNBOX_DSP_SRC` to the firmware DSP source directory and `DNBOX_GEN_INCLUDE` to the corresponding generated headers. In this directory run `python3 -B make_candidate.py`, `bash run.sh red` for the expected signed-zero rejection, then `bash run.sh` for both scalar and linear reverb. The runner links an untouched stock translation unit to the isolated generated comparison. Source pin for fxbus.c: `cca5db71b35604732cf4051339c0442160c8b67450c696bf8298ed99c7dfa7dd`.

Both variants independently passed 108,801 stripes, 1,359,438 frames, and 128 three-stripe batches: full stereo PCM words, all FX state after normalizing only the delay-ring pointer, ring bytes, and exact wet/no-return behavior. The negative control fails when it adds +0 to -0 after an idle early return. The consumer must retain dry→reverb→delay addition, distortion, glue and volume order. Pitch, delay re-time, ping eligibility, clipping, tails and per-chunk quiet progression are not approximated.

**No scheduler, firmware change, runtime claim or ship recommendation.** Exact current chunk grouping, mute/control stability, scratch lifetime, publication order, abort and takeover without a second state advance remain gates. The isolated host decomposition is useful only if the real callback has sufficient Core 0 slack; it is not shown to fix the specific Bass A publication interval above.
