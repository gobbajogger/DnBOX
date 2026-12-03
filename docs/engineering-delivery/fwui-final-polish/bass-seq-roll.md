# Bass SEQ piano roll

Ordinary bass SEQ now fits the pitches in the visible 16 steps. A chord contributes every stored tone, including pitches sustained by ties across a page or loop boundary. Rests and invalid pitches do not extend the range. Paging and editing refit the view. Playback moves the playhead over a fixed pitch scale.

The keyboard uses the familiar two- and three-black-key pattern with an octave break at C. High-contrast ticks identify the pitches used in the sequence. Notes and ticks share the same row map. In a wide range the map takes space from unused pitches, and close chord tones use thinner, distinct bars. The densest passages preserve a row for each used pitch and alternate note ink where there is no spare pixel for a gap.

[Native comparison](bass-seq-roll-native.png)

## Flash and rendering

The direct stock profile retains the existing flash layout. The size reductions come from lossless font lookup packing, deriving corner outlines from the original fill coverage, and a dictionary for repeated drum coordinates. All 114 drum paths and 204 corner-outline coverage values decode exactly as before. The host continues to exercise the older CHANCE diagnostic and the injected BREAK GEN panel.

The older general readout-clear fixture still hits the same non-bass footer assertion on the baseline and this work. The bass-only readout replay passed 3,224 checks.

## Verification

The native framebuffer replay passed 4,944 direct checks and 5,181 recorded-input checks. It covered all six palettes, six adjacent chord tones, page and loop ties, wide ranges, transposed keyboard marks, and cached versus forced redraws. A separate LIGHT geometry walk measured 1,550 frames with zero geometry findings and 37,141 text samples at or above 4.5:1. Sampled GEN and ARP captures were pixel-identical to the baseline.

Stock Elite and Pro builds and bundled controller package checks passed. At 360 MHz, each model completed 971 scored DMA refills with zero late or incomplete refills and zero xruns during playback on the changed SEQ page. Elite had 56 bytes of XIP free and a 9,469 µs peak refill time. Pro had 68 bytes free and a 9,426 µs peak. [Strict playback screen](bass-seq-roll-strict.png) · [Qualification receipt](bass-seq-roll-verification.json)

The general drum-glyph host fixture reproduced its existing empty-glyph assertion on both revisions. Physical-device acceptance is pending.
