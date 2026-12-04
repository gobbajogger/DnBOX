# Stopped audio load on the current DnBOX integration image

Baseline: `f087d5edc1d17a691cd62f1ea93151be464f3011`. Both sides used the same
current Synth One and DNR3 configuration, nightly-direct flags, 360 MHz model,
model-matched controller, published 906-preset bank and five BREAK images. No
settings or timing thresholds changed. The modeled load uses the same
`x0x_dbg.cpu_q8` field that drives the device display. Values below are from
the end of each seven-second stopped-project replay, not CPU wall time.

| Stopped project | Elite displayed baseline → candidate | Pro displayed baseline → candidate |
| --- | ---: | ---: |
| Factory defaults | 5% → 5% | 5% → 5% |
| Synth One A INIT | 16% → 15% | 16% → 15% |
| Synth One A factory program 0 | 17% → 16% | 17% → 16% |
| Synth One A and B, factory program 0 | 25% → 14% | 26% → 14% |

The shared DSP patch from #1033 alone left the two-engine idle display at
25–26%. The useful change is in Synth One's already-admitted silent path.
It preserves LFO and crusher phase and computes the crusher's rate once per
block only when the controls aren't moving and no LFO routes to it. A known
zero input lets the two crusher counters advance without calling the ordinary
audio helper for every sample. The voiced path, tail admission, arp and
sequencer paths are unchanged. The shared master/FX change also updates the
cold-silence threshold for the real 24-frame spans and offsets the small flash
cost of the Synth One change.

- Native JieLi builds at the same production sources: XIP free 12 B Elite and
  20 B Pro. Static RAM and pool usage unchanged, including 688 B above the
  8 KiB pool reserve.
- Focused master/stereo tests passed. Synth One exact PCM/state comparison,
  695 patch + 512 boundary idle/wake matrix, six settled-tail wake cases and
  whole-engine idle-on/off comparison passed. The direct crusher test covers
  all four LFO routing values; removing the no-LFO guard failed the test.
- All stopped captures matched the baseline byte-for-byte. The USB MIDI
  note-on/off wake capture also matched on both models and contained 128,823
  nonzero frames, so it was not a comparison of two silent captures.
- A 24-second loaded sequencer comparison saw zero firmware late-refill flags
  on either model (1,996 halves each). Baseline peak 10,947 / 10,944 µs;
  candidate 10,842 / 10,986 µs (Elite / Pro). These are below the stock
  11,609 µs refill budget. The candidate Pro is above 10,909 µs. The older
  runner lacks the newer full DMA witness; the longer loaded PCM captures
  differ and do not establish active arrangement parity. No hardware run or
  publication; do not promote this draft without those checks.

Runner: archived Linux `fm1-live-ba83317a` SHA-256
`fdd1504d8801a69a95c24226357f4b202bbaa345565c80a1bbf861f69a287017`.
The native build used the repository's `build-diagnostic.py`,
`nightly-direct-flags.txt`, and `direct-settings.json`, with the pinned
JieLi compiler and AC79 SDK. Inputs for the idle fixture were serialized by
the existing `docs/sound/synthone-idle-20261130/native/project.c` (with the
same preset selection applied to both owners for the dual case). The model
was seeded in disposable virtual NOR with the verified nightly 0.0.31
preset/BREAK/controller assets and the matching build's own DNR3 and XDATA.
Cold test used `FM1_STRICT=1 FM1_NO_SKIP=1 FM1_BENCH_NOKEYS=1` with
`--bench 7000 --midi none`. USB wake used `--shot 7000 --usb`, note 60
on channel 2 at 2000 ms and off at 3000 ms. No physical NOR was touched.
