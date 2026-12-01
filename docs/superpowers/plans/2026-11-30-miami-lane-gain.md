# Miami and lane gain implementation plan

> **For agentic workers:** Use the existing audio, UI and verification owners for the tasks below. Root integrates and verifies the complete change.

**Goal:** Give Miami additional output gain and expose independent gain for all five audio lanes in Settings → Audio.

**Architecture:** Keep existing lane faders and instrument DSP. Combine a fixed Miami ×2 boost with a separate −12 to +12 dB lane trim before the existing mixer gain glides. Reuse tagged spare sound cells so settings, sound and project file sizes remain unchanged.

**Tech stack:** C firmware, host regression harness, JieLi Elite/Pro builds and strict native emulator.

## Design decisions

- Miami receives ×2 (approximately +6.02 dB) on either bass lane while its actual active engine is Miami. This is an engineering default, not measured loudness normalization.
- Settings → Audio adds rows in physical order: 909, 808, BREAK, BASS B, BASS A. Range: −12 through +12 dB in 1 dB steps, default 0 dB.
- Gains use project save/load, autosave and undo/redo. Existing fader values retain their meaning.
- `sound.v[T_MIX][NPARTS][12..16]` holds the five positions 0–24, with 12 representing 0 dB. Four bytes `LG01` at `[8..11]` identify the extension, leaving saved SMC cutoff bytes `[0..4]` intact. Untagged legacy spare bytes stay opaque. The first edit initializes all five lanes to 0 dB. Tagged values above 24 are invalid. Keeping the five positions together reduces index/initialization code enough to fit stock flash.
- Keep `settings_t`, `sound_t`, `project_t` and the ordinary mixer parameter count unchanged. Gain is a setting, not a new automation target.
- Both gain stages affect dry audio, sends and meters before mute/solo gates. Retain existing output saturation and the combined settled bass mix/meter path; no extra buffer or sample pass.

## Constraints

Base: `e7333f30f62628a4b11488e4b177bc8be3321eef`, integrated 0.0.31 TEST. Preserve firmware version. No PSRAM, device writes, Actions, main writes, force pushes or original instrument DSP changes. Both stock models must fit without reducing the pool reserve.

## Tasks

- [x] Audio: tagged gain APIs, queue/reload, cached multipliers and mixer integration; verify independence, gain ratio, Miami routing, glide, sends, mute/solo and PCM bounds.
- [x] UI: five rows using current list components; verify order, bounds, signed dB, scrolling, undo/redo, fader isolation and native-size frames.
- [x] Storage: validate tagged gains; verify legacy opaque bytes, save/load, exported project round trips, invalid import rejection and reset defaults.
- [x] Verification: compare focused checks with base, build exact candidate for Elite/Pro, check memory and run scoped strict emulator playback. Both builds, the native copied-code audit and all four strict playback scenes pass; the existing project-runtime failure is reproduced on base.
- [x] Delivery: independent diff/evidence review, lane branch checkpoint and [draft PR #1027](https://github.com/gobbajogger/DnBOX/pull/1027) into consolidated source. Detailed provenance and receipts are in `docs/engineering-delivery/miami-lane-gain-20261130/`.

## Review focus

Check old projects with nonzero spare bytes; two Miami owners and engine changes; undoing the first edit (removing the marker); maximum gain with sends/mute/solo and PCM conversion; native memory and callback cost. Extra gain can drive existing master compression/saturation harder, so ratio tests use a linear mixer observation point.
