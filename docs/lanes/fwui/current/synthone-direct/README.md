# Synth One direct editor

This change exposes the 91 supported native Synth One sound controls on 28 named knob banks. Two arpeggiator banks and SOUND bring the complete editor to 31 banks in 16 sections. Every sound control has a direct K5–K8 binding on both bass parts.

Source: [`56f8aed3`](https://github.com/gobbajogger/DnBOX/commit/56f8aed338db2f188e57433c38526a532a471a36). [Qualification and build hashes](qualification.json) · [All 66 native frames](native-frames.zip) · [Sanitized test logs](test-logs.zip).

![Native Synth One oscillator, envelope, filter and section chooser screens](preview.png)

## Operation

| Input | Behavior |
| --- | --- |
| K2 | Previous/next knob bank; crosses section boundaries and wraps through the complete editor |
| PARA | Next bank, including the next section at a boundary |
| SCALE | Opens the section chooser at the current section |
| SCALE or right arrow in the chooser | Selects the section and returns immediately to its knob panels |
| PATCH or left arrow in the chooser | Cancels and returns to the existing panel |
| K5–K8 | Edits the controls displayed on the selected row |
| K3 / K4 on panels | Retains part / pattern selection |

K3 and K5–K8 do not edit obscured sound controls while the section chooser is open. Each part remembers its own section. Browsing does not reload the preset or change its sound. Held-step chance and PATCH+K2 tempo retain their existing input priority.

## Complete sound-control layout

The entries in each bank are in physical K5–K8 order. Unassigned knobs remain unassigned. Units and discrete values are shown by the native engine's formatter.

| Section | Bank | Controls |
| --- | --- | --- |
| Oscillators | OSC 1 | Morph, Tune, Level |
| Oscillators | OSC 2 | Morph, Tune, Level, Detune |
| Oscillators | OSC MIX | Balance, Pitch, Bandlimit |
| Sub / FM / Noise | SUB | Level, Low Octave, Square |
| Sub / FM / Noise | FM / NOISE | FM Level, FM Depth, Noise |
| Voicing | VOICE | Mono, Legato, Glide, Transpose |
| Voicing | TUNING | A4, Bend Down, Bend Up, Smoothing |
| Filter | FILTER | Cutoff, Resonance, Envelope Depth, Type |
| Filter | FILTER MIX | Mix, Key Tracking |
| Envelopes | FILTER ADSR | Attack, Decay, Sustain, Release |
| Envelopes | AMP ADSR | Attack, Decay, Sustain, Release |
| LFOs | LFO 1 | Shape, Amount, Rate |
| LFOs | LFO 2 | Shape, Amount, Rate |
| LFO Routing | LFO FILTER | Cutoff, Resonance, Envelope, Decay |
| LFO Routing | LFO OSC | Balance, Detune, Pitch, FM |
| LFO Routing | LFO EFFECTS | Room Mix, Noise, Crush, Tremolo |
| Output | OUTPUT | Level, Crush Rate |
| Output | AUTO PAN | Amount, Rate, Width |
| Room | ROOM | On, Feedback, High Pass, Mix |
| Delay | DELAY | On, Feedback, Time, Mix |
| Delay | FX SYNC | Filter Tracking, Sync, Tempo |
| Phaser | PHASER | Mix, Rate, Feedback, Width |
| Main Compressor | MAIN COMP | Ratio, Threshold, Attack, Release |
| Main Compressor | MAIN GAIN | Makeup Gain |
| Room Input Compressor | ROOM IN CMP | Ratio, Threshold, Attack, Release |
| Room Input Compressor | INPUT GAIN | Makeup Gain |
| Room Wet Compressor | ROOM WET CP | Ratio, Threshold, Attack, Release |
| Room Wet Compressor | WET GAIN | Makeup Gain |

The arpeggiator banks provide On, Range, Mode, Speed, Steps, Interval and Gate. The existing held-step sequence editor retains all 16 × 3 offset/on/octave fields. SOUND retains engine, bank/preset selection and application status. The native parameter coverage is 91 sound fields plus seven arp settings and 48 arp-step fields per part; this is not a claim that unsupported original-app metadata or modulation-wheel routing was added to the engine.

## Layout and ownership

The panels use the project's R22 materials, radius, native fonts and common curve renderer. Labels have at least eight pixels of native cap height; values have at least eleven pixels of visible ink. Both ADSRs occupy the full panel width and read the applied engine snapshot. Continuous position rails, discrete-state glyphs and wave/filter sketches respond to their bound controls. The ENV DEPTH control uses its own amount rail, not a cutoff response copied from neighboring cells.

Only the keyboard's selected section is materialized in the existing page buffer. The controller query path emits a stable complete table, so controller page ownership does not change when the keyboard crosses a section boundary. Locked PAGE and short Pause previews translate absolute controller pages into the matching section and local bank, then restore both keyboard section memories and the cursor.

The catalog uses interned labels and compact records. Shared page-copy and ARP/SOUND recipes recover code space without removing controls or changing DSP algorithms. Arpeggiator-disabled builds omit the unavailable section and expose 29 controller banks.

## Verification

The exact production profile and source hashes are recorded in `qualification.json`. The evidence accompanies the code as a review checkpoint; no device was flashed or public firmware release published.

- The direct editor test covers every one of the 91 expected IDs exactly once on each part, physical knob readback, peer/preset isolation, both complete traversal directions, chooser ownership, held-note continuity, semantic ADSRs, all value extrema, and actual production palettes. It emits 66 native 240×240 frames.
- Compact patch/controller checks cover stable 31-bank queries, cache refills, independent peers, locked PAGE and short Pause previews, and keyboard section/cursor restoration.
- Compact arp checks cover all seven settings and all 48 held-step fields on both parts. Legacy tests remain enabled.
- Split-bank preset checks use the existing 906-program payload and preserve bank selection, no-op, dirty, reset and undo behavior.
- Regressions were observed before fixing direct navigation, ADSR recognition, ENV DEPTH glyph ownership and controller query/preview ownership. The updated drum layout mutation still fails at the intended runtime contract check.
- An independent read-only review found no remaining source blocker and inspected the native build receipts and representative frames. Native visual review covered all 28 sound banks in both themes and the chooser, ARP and SOUND surfaces.

The initial light-theme contrast failure was a fixture error: changing only `ui_theme_light` left the dark palette active. The final fixture uses the real palette setter. The original shared header and list colors remain unchanged. Correct light-palette measurements were 8.59:1 for unselected chooser text and 8.28:1 for BPM.

### Native build limits

| Model | Application bytes | Free XIP | Data + BSS | Pool margin after the 8,192-byte reserve |
| --- | ---: | ---: | ---: | ---: |
| SMK-37 Elite | 552,368 | 304 | 99,264 / 99,840 | 688 |
| SMK-37 Pro | 552,356 | 316 | 99,264 / 99,840 | 688 |

Both models retain 46 bytes in the application tail. No memory reserve, partition limit, feature profile, release version or DSP algorithm was weakened to fit the UI. Remaining flash headroom is small and must be measured again for subsequent changes.

### Reproduce the focused checks

```sh
X0X_TEST_JOBS=1 bash tests/run_tests.sh \
  ui-synthone-direct ui-synthone-patch-compact \
  ui-arp-engine ui-arp-engine-compact \
  ui-synthone-frames ui-arp-seq ui-page-wrap \
  smc-lock smc-ui-popup smc-mixer-page
```

For the split-bank test, set `S1_PACK` to the verified `s1-906.pack`, enable `X0X_S1C=1` and `X0X_SYNTHONE_PATCH=1`, and pass `-DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1 -DDNBOX_DIAG_S1_906_SPLIT=1` in `X0X_HOST_DEFS` to `tests/host/preset_navigation_noop_test.sh`. Native Elite/Pro builds use the recorded direct-DMA flags, pinned SDK/toolchain and existing 0.0.31 version; see the qualification record for hashes and invocation.

Hardware display brightness, encoder feel, electrical behavior and live audio timing were not measured by these UI fixtures. DSP behavior and physical-device qualification are not inferred from a framebuffer or successful link.
