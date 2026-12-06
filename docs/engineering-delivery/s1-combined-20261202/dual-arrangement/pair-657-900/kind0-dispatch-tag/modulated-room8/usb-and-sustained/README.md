# Native USB capture-prime RAM donor (rejected)

The private opt-in outlines only the device-to-host USB Audio
capture start/restart from library-backed hot code. Steady capture
and playback, volume, timestamps, ring positions, rate conversion and
OUT priming are unchanged in source. The ring test extracted from
the source compares all 1,536 valid read positions and 1,380 malformed
or wrapping positions at -O0 and -O2. It checks both return index and
all 1,536 output words. The first layout trial with two straight
intervals did not fit app flash (8 B over); the single wrapped loop
retains its malformed input fallback and does fit.

On Pro the resulting donor restores **84 B of permanent code RAM**
(51,188 → 51,104 B) but costs **64 B of app flash** (84 → 20 B free).
Delay-backed code stays 84,816 B, no queued audio, pool margin 688 B.
The direct relocation audit independently checks 6,989 transfers and
disassembly explicitly loads 0x02023098 before `call r0`, respecting
the copied caller's address and the helper's permanent XIP location.
No change to a linker reserve, model, clock or delay history.

The paired 6.5-second Pro #827 + Chicago fixture includes real USB IN
packets at 44.1 kHz. The reference entered its in-RAM prime and the
candidate entered the XIP helper; each produced 5,637 packets and
248,591 stereo frames, with no USB underruns or empty
packets. Their physical DAC stream was byte-identical, zero independent
failed edges out of 499 and no firmware XRUN/overload guard. The peak
moves from 10.524 ms to 10.506 ms on this test.

**Do not stack this donor into the audio candidate:** the two actual USB
recordings are not byte-identical (first difference zero-based frame
121,061, at audio onset; 127,307 frames differ). The raw packet stream
may have timing-dependent resampler drift: local integer alignment
leans +1 sample earlier and -1 later, and neither realignment nor
absence of underruns establishes parity. A repeat of the reference
matched USB and all four virtual-device artifacts byte for byte,
including the prime marker. No established root cause for
the mismatch; no re-prime or USB OUT qualification. No claim about
hardware. The shipped profile, guard, Nightly and protected flash are
unchanged.

Both halves of the independent noise LFO lookup observer separately
matched their own image's normal PCM, DMA, RAM and flash captures.
In the dual #827 high-load window, the exact normal path used six
noise LFO calls per grouped frame, whereas the optional shared scalar
used one. See `noise-admission.json`: the two runs progress through
different numbers of frames, so compare calls per frame only.

To reproduce, apply `uac-capture-prime-donor.patch` on the exact
Room+Delay+noise checkpoint, use the existing dual-arrangement
`build.sh` and supplied flags, and run the same independently scored
fixture with `FM1_USB_WAV` pointed at a fresh s16le destination and
`FM1_USB_RATE=44100`. No raw captures or template bytes are included
in this checkpoint.

## Cumulative directed coverage

The expanded host fixture retains typed FX state and the previous
13 directed programs (including #657 and #900). It restores the
#657 measured glide seed, DET2 and SUBOCT edits, BLE toggling, morph
crossings and explicit phase-wrap seeding without dropping current
Room modulation, overlap and short-span tests. All three builds
(Delay-only, with Room, with Room plus shared noise lookup) match the
same host PCM and tested state digest, checking all 13 live-edit bits.
30,043 frames exercised the modulated Room tile; no native whole-
arrangement parity is claimed.

## Sustained follow-up on the audio candidate (no USB donor)

On the exact Room + grouped-noise images, dual #827 at +5 ms with
24 seconds of playback:

| Model | Peak ms | Firmware XRUN | Independent failed DMA | Guard |
| --- | ---: | ---: | ---: | ---: |
| Pro | 12.682 | 506 | 1,003 / 2,005 | 1 |
| Elite | 12.684 | 504 | 1,001 / 2,005 | 1 |

The pinned Pro Room-only control scored 12.772 ms, 628 XRUN and
1,239 failed edges on the same tape; no long Elite Room-only A/B
claim. Verified both full-owner patches, wet Room and Delay, both
kits, five BREAK loops, six sounding notes per lane and unchanged
virtual NOR. The 10.809 ms bar and zero-failure criteria still fail.
In Pro's short dual #900 with both authored ARPs firing, grouped
noise lowered peak 13.681→13.639 ms but left 161 XRUNs and went
from 320 to 321 independent failures. It is not a universal win.
