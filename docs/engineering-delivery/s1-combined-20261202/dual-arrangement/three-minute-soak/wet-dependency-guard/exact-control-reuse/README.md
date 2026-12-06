# Exact control reuse: host proof and Pro timing rejection

Source pin: `29788500a366cc164ec329361f10cf3e46fb6f15`. These are scratch diagnostics only. Neither patch is applied to firmware source or enabled by default.

## Findings

- Low-pass coefficient reuse checked the binary32 cutoff key and matched PCM and internal state across all 906 presets. It skipped 741,487 coefficient evaluations in that host run, but natural #867 and #900 are band-pass, with zero admissions. Not a heavy-pair remedy.
- The initial crusher-clock variant skipped the complete setter only for modulation-off, exactly fixed rate. That passed host parity and linked on Pro (+64 flash bytes) but had no natural full-clock skips on #867 or #900, both of which route the LFO.
- `crush-full-clock.patch` additionally reuses the logarithm with a routed LFO. Host parity passed, but the Pro linker rejected executable SRAM growth: RAMHOT, delay ring, and queued-audio overlap checks held. No limits were loosened.
- `crush-log.patch` records whether BCSR moved during the existing exact smoother scan. It reuses only the logarithm and retains the original LFO, exponentiation, clock setter, and sample-and-hold. Full 906 and 14 directed live-edit PCM/state checks matched (hashes below). The harness counted 163,986 reused logarithms with unrelated smoothers still moving, including 181 each for natural #867 and #900. The Pro baseline and candidate both linked at 550,840 app bytes, 99,504 ordinary RAM bytes and 123,984 allocated pool bytes. Bank, loader and Bluetooth controller matched across each pair.

| Pro held pair (8.5 s guest) | Peak baseline → candidate | Independent failed halves | XRUN | Guard |
| --- | ---: | ---: | ---: | ---: |
| #867 / #900 | 15.025 → 15.050 ms | 352 → 352 / 671 | 176 → 176 | 1 → 1 |
| #900 / #867 | 15.045 → 15.064 ms | 352 → 352 / 671 | 176 → 176 | 1 → 1 |

All captured PCM was byte-identical within each pair, with the same failure edge sets and no virtual flash writes. This is measured end-to-end timing, not an isolated cost result: the candidate arm time was 26,413 eighth-cycle ticks earlier (9.17 µs at 360 MHz), despite identical buffer geometry. The test does not meet 10.809 ms; no speedup is credited. No one-minute qualification, Elite qualification or physical-device outcome is claimed.

## Reproduction pins and scripts

- Host comparison: `bash crush-coverage.sh BASE CANDIDATE PACK OUTPUT` with apply-once `crush-log.patch` in the candidate only. Raw typed state and PCM digest, no live edits: `a310794e290bd70265c33469d0986aaf49f4da1d3dbf0368df606f15bebfd553`; directed edits: `539439afeaa1a863744a3574d8d36a7c9b5aae6174ac0a0372c3f52587922b9c`.
- Pro diagnostic wrapper: `../../../../../synth-one-realtime-handoff/guarded-dsp/build-diagnostic.py` from the repository docs, or locate by its full path `docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp/build-diagnostic.py`. Use `direct-settings.json`, and `crush-native-flags.txt`; remove only `-DDNBOX_DIAG_S1_EXACT_CRUSH_CLOCK=1` for the control. JieLi Linux 20260730.1, AC79 SDK V1.2.14. Both build profiles use the current 906/FITTAB configuration and the same Pro loader.
- Recreate layout with `base/`, `crush/`, `fixture/` (these companion files), `smoke/`, and pinned strict emulator directory adjacent. Generate the two unlike projects using `fixture.c` with the host compiler recipe in `dual-arrangement/fixture.sh`; file SHA-256 #867/#900 `880582f08656213fd65cb9140b98e8cbc9f07b1dade947449d619e1dbb336e93`, reversed `30fe84a296a60abde2bee22c4ea946baeff9a1b15a039a025fa6400847ba0757`. Stage type 104–107 from the archived published Pro package SHA-256 `4d4b567a01a190a3fcdc8fe922fc52180477b213c68154ea720a86ecef711345`. Reconstructed preset pack SHA-256 `d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43`. Loader `7259cc872d2a1d33baa9e173cad155410dc53f81eaabb69117333663c183f2ec`; controller `a334208b51f62bc7231ebb76a6de0dfa260033d7f7316e5b92053c540bc1d984`.
- Strict emulator source `joakimeriksson/fm1-emu@d4afcda318d3e66decfc51bf6e24b2272f6bc86b` with direct-DMA/witness deltas archived under [the primary fixture](../../../../../synth-one-realtime-handoff/fixture). The actual local executable had SHA-256 `5154381a6b54587f7a6e26c7d9e91ee21e0492db5fc6b8c9ad51720223b60d2f`. `smoke.sh` uses the full 12-event USB tape and `score.py` verifies exact NOR, PCM and independent DMA. `native-smoke.jsonl` contains raw result counters, epochs, and digests (not firmware, samples or proprietary artifacts).
