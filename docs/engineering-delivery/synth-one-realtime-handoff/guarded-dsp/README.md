---
artifact_contract: "ce-handoff/v1"
title: "Synth One full-arrangement guarded DSP diagnostics"
created_at: "2026-11-29"
repository: "gobbajogger/DnBOX"
source_base: "1c6f0ed943c96d90e46c70914e526866300aab67"
resume_focus: "Reduce full-arrangement service with original effects, then verify zero DMA refill misses on both boards."
---

# Synth One under full arrangement

Executing 45,032 bytes of the Synth One, 808, 909, global reverb and master renderers from permanently protected SRAM saved **1.616 ms at the Elite live peak**. An independent decoder and the raw DAC bank trace confirm the result. **Both boards still miss refills.** No build in the table qualifies for installation.

Each 8-second shot includes boot at 360 MHz. The stereo DAC consumes 512 frames every 11.605333 ms. The engineering target is 10.809 ms with zero missed refills. The held project drives six simultaneous keys. The live tape presses six keys after transport starts with the arp running. Both keep program 518’s Delay and Room active, Chicago and BREAK audible, all 11 triggered rows of both kits, and the authored quiet-tail threshold. Two priming edges are excluded per shot. The table shows peak callback time and missed physical refills. Each row uses 614 scored refills per scene. [Input, ELF, app, raw DMA, PCM hashes and results](replay-receipts.json)

| Model and DSP placement | Six held | Six live arp |
| --- | ---: | ---: |
| Elite, 7,616 B SRAM, original global delay | 14.493 ms · 304 | 16.291 ms · 249 |
| Pro, 7,616 B SRAM, original global delay | 14.510 ms · 304 | 16.599 ms · 244 |
| Elite, 29,436 B SRAM, packed global delay | 14.129 ms · 291 | 15.815 ms · 237 |
| Pro, 29,436 B SRAM, packed global delay | 14.098 ms · 291 | 16.143 ms · 236 |
| Elite, 45,032 B SRAM, packed global delay | 13.262 ms · 234 | 15.487 ms · 209 |
| Pro, 45,032 B SRAM, packed global delay | 13.280 ms · 236 | 15.262 ms · 208 |
| Elite, identical 45,032 B link dispatched to flash | 15.071 ms · 309 | 17.103 ms · 247 |

The matched Elite control changed four bytes in the executable's dispatch operand. Its protected RAM contained exactly the same 45,032 code bytes and it read the same panel, USB, controller, project and sample inputs. Package checksums consequently differ. A passive SRAM observer reproduced the DMA, PCM, final RAM and NOR and observed the prepared Synth One voices on both cores, the peer worker on core 1, and both kit renderers in SRAM. The two instruction decoders agreed on 1,644 local control transfers. The runtime guard checks the controller’s measured RAM end, and the fixture verifies the exact controller hash separately. With the controller removed in a separate virtual test, the startup guard selected flash and completed the live scene. That run armed the DAC earlier and scored 637 refills.

The full 45,032 B copy reserves 47,360 B starting at 0x01C08000. Both board links leave 1,508 B above the 8 KiB pool reserve. Application flash headroom is 244 B Elite and 252 B Pro. The project budget requires 1,024 B. The normal load guard, phase and role coverage, physical playback, and full release gate remain open.

## Sound and sustained load

The largest placement uses a diagnostic 12-bit packed representation for the original 79,200-word global mix-delay history. A native store observer on an earlier 8-second reference build using the same full-arrangement fixture recorded zero writes to this global delay. Synth One’s own Delay and Room remained wet throughout their active voices. Exercising the global effect separately revealed a driven tape and ping-pong feedback tail that ended **4,214 frames early**. A second codec retaining 8,192 exact recent words matched 21,168,000 frames on short taps, then ended a driven long-tap case **2,123 frames early**. Both packed variants fail global-effect qualification. The small SRAM variant retains the complete original 158,400-byte mix-delay history. A new RAM donor must preserve feedback, delay length and live changes under sustained drive.

A separate 24-second replay of the earlier shared-stick build produced 1,623 missed refills among 1,993 scored. After the last panel movement, four complete 909 bars spanned 661 callbacks and averaged 13.899 ms. Splitting all measured non-wait work perfectly between both cores, including TIMER5, still averaged 12.236 ms for those bars. At that build’s worst callback the six wet voices consumed 10.052 combined core-ms, the 808 consumed 5.691 and the 909 consumed 4.689. Under those measured service and flash costs, meeting the physical deadline by accelerating only those three engines would require shaving 27.06% from their combined work, even with perfect balance. This estimate applies to that earlier build.

For the 45,032 B Elite link itself, a passive observation matched every DMA record, DAC byte, and final RAM and NOR byte. Its 15.487 ms live peak contained 15.330 core-ms of main-core work and 10.977 core-ms on the peer, including TIMER5 and excluding traced waits. The six wet voices consumed 9.307 combined core-ms, the 808 consumed 5.129 and the 909 consumed 4.223. Perfectly balancing those measured costs would take 13.153 ms and still exceed the physical period. Across 117 sustained callbacks, the corresponding mean was 11.195 ms and 45 exceeded the physical period even under perfect balance.

The exact deferred-quantization Room experiment matched 153,247,500 stereo frames across 695 programs and 3,087,000 frames across 14 edited cases. It saved 0.071 core-ms in the isolated Room benchmark. Directly changing the feedback storage to linear Q11 saved 0.253 core-ms but exceeded the predeclared level or spectrum limits for 188 of 695 programs. Retain the original quantization when revisiting Room. The measured 1.57 core-ms Synth One voice-kernel improvement in isolation also yielded little full-arrangement relief. Use both whole-arrangement tests to select changes.

## Follow-up measurements

The [continuation checkpoint](latest/README.md) preserves newer source, test receipts and experiments still in progress.

The first wider configuration missed 1,579 of 1,993 refills during the 24-second live replay on each board. Both peaked at 15.550 ms. Both failed every deadline from 12 to 16 seconds after boot. This confirms sustained overload after the panel and MIDI input sequence has settled.

Three further changes were measured in the original phase-zero scene. Every capture used 8,000 ms of wall time. The stock-delay and reverb links armed the DAC later and each scored 612 edges.

| Diagnostic | Elite six held | Elite live arp | Pro six held | Pro live arp |
| --- | ---: | ---: | ---: | ---: |
| Original global delay, 17,092 B protected code | 14.350 ms · 299/612 | 16.095 ms · 242/612 | 14.299 ms · 299/612 | 15.731 ms · 243/612 |
| Wide code, one main-core voice and five peer voices | 13.202 ms · 232/614 | 14.773 ms · 179/614 | See receipts | See receipts |
| Wide code, exact global reverb | 13.243 ms · 234/612 | 14.750 ms · 189/612 | See receipts | See receipts |

The one-plus-five diagnostic moved more dry voice work off the audio core and published eight audio frames at a time. It retained all six voices and the original sample order. The matched two-plus-four link missed 209 Elite live refills. The separate reverb change computes the original stereo comb sums using integer arithmetic before their exact conversion to float. Its own matched Elite control missed 202 live refills. Both wide variants retain the experimental compression of the global delay and its known late-tail failure.

The 17,092 B build retains every byte of the stock global delay. Its 909 IMA transition table stores eight packed entries per row, each containing a magnitude and next index. The decoder applies the nibble sign at read time. All 93,323,264 legal predictor, index and nibble combinations matched in an ASan/UBSan run. The released space and the reuse of Synth One A's unused Chicago/Miami workspace fund the complete 909 renderer in protected SRAM. The Chicago lease admits settled compact Bypass only. Other inserts continue on the normal serial path with their own state and history. A native test changed one data byte to select normal peer rendering, serial rendering, or forced peer abort after mutation. The normal and serial paths matched all 234 shared pre-DMA stereo halves. The forced-abort path matched all 232 shared halves and restored 357 Chicago blocks. All 4,252 insert bytes and 12 shared tuning bytes matched at the end. Recovery during a physical peer halt remains untested. [Native recovery results](chicago-recovery.json) The two decoders checked 423 relocation transfers on each model. The Elite and Pro links leave 2,676 and 2,688 B of application flash respectively and 2,048 B above the pool reserve.

## Reproduce a diagnostic

The firmware patches each apply to the same source commit. Each includes its own dependencies and is applied in a separate clean worktree.

| Variant | Complete source | Settings | Common flags |
| --- | --- | --- | --- |
| 45,032 B protected code | [wide.patch](wide.patch) | [wide-settings.json](wide-settings.json) | [flags.txt](flags.txt) |
| 29,436 B protected code | [firmware.patch](firmware.patch) | [settings.json](settings.json) | [flags.txt](flags.txt) |
| 7,616 B with original mix delay | [stock-delay.patch](stock-delay.patch) | [stock-delay-settings.json](stock-delay-settings.json) | [stock-delay-flags.txt](stock-delay-flags.txt) |
| 17,092 B with original mix delay | [stock-delay-909.patch](stock-delay-909.patch) | [stock-delay-909-settings.json](stock-delay-909-settings.json) | [stock-delay-flags.txt](stock-delay-flags.txt) |
| 45,100 B protected code, five peer voices | [wide-five.patch](wide-five.patch) | [wide-five-settings.json](wide-five-settings.json) | [wide-five-flags.txt](wide-five-flags.txt) |
| 45,332 B protected code, exact global reverb | [wide-reverb.patch](wide-reverb.patch) | [wide-reverb-settings.json](wide-reverb-settings.json) | [wide-reverb-flags.txt](wide-reverb-flags.txt) |

Run the following from the handoff checkout. Set `JIELI_TOOLCHAIN` to the native JieLi Linux 20260730.1 toolchain and `AC79_SDK` to the approved AC79 SDK checkout at `5fa84a9b2f723a5e9337ad79dc2ad741fc98fe2d`. Install the repo's ordinary native build dependencies. The default profile from the settings file reproduces the path embedded in the ELF symbol strings. The diagnostic retains the historical build identity `e00f689dcab38f396dc23325e0f8eef515925489`.

```sh
d=$(pwd)/docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp
src=$(pwd)/../dnbox-wide-diagnostic
git worktree add --detach "$src" 1c6f0ed943c96d90e46c70914e526866300aab67
cd "$src"
git apply --check "$d/wide.patch" && git apply "$d/wide.patch"
python3 "$d/build-diagnostic.py" elite --settings "$d/wide-settings.json"
python3 "$d/build-diagnostic.py" pro --settings "$d/wide-settings.json"
```

The emulator DMA witness and original fixtures are in the [parent handoff](../README.md). For the exact observer source used here, apply [service-observer.patch](service-observer.patch) to the lab emulator at `b36fb1c04c6ae5829500b4d2b12c27540172ad8f`. It adds optional passive per-core timing capture. Use a release build of `fm1-live` for playback and a release `fm1-emu` supporting `--describe` for the instruction audit. The tested playback executable SHA-256 is `e687f2c5f8b88011f4190503281992e4c38f2c941f5bbbc000a5b85ca1ad18fb`. The tested decoder SHA-256 is `76458c1a19a1cb73495d802922dac848c41244e09674e3185e608dd3a85604f4`. Emulator materials carry their [MIT license](emulator-LICENSE).

Set `FM1_EMULATOR_DECODER` and `FM1_LIVE` to those executables. Place the two authorized controller templates at the locations required by the parent fixture. The example stages disposable files in a fresh directory and runs the Elite held and live scenes.

```sh
fixture=$d/../fixture
out=$(mktemp -d)
profile=$src/build/dual-island-wide2-elite
elf=$profile/smk37-elite/x0x.elf
python3 "$d/audit-prepared.py" "$elf"
python3 "$d/audit-island.py" "$elf" wide
sh "$fixture/build-project-builder.sh" "$src" "$out/serializer-layout.bin"
sh "$d/build-layouts.sh" "$src" "$d/flags.txt" "$out/native-layouts"
python3 "$fixture/stage.py" "$src" elite "$out/held-stage" --build "$profile" --six-held
python3 "$fixture/stage.py" "$src" elite "$out/live-stage" --build "$profile"
python3 "$fixture/replay.py" "$src" "$FM1_LIVE" "$elf" "$out/held-stage" "$out/held" \
  --layout "$out/native-layouts/target-layout.bin" --offsets 0 --dma-witness --diagnostic-full-tail
python3 "$fixture/replay-live-arp.py" "$src" "$FM1_LIVE" "$elf" "$out/live-stage" "$out/live" \
  --layout "$out/native-layouts/target-layout.bin" \
  --live-arp-layout "$out/native-layouts/live-arp-layout.bin" --offsets 0 --dma-witness --diagnostic-full-tail
```

Each known-failing diagnostic writes `report.json` and exits 1. The live runner records both layout SHA-256 digests and also accepts `--duration-ms 24000` for sustained playback. Give each replay its own layout directory; the fixture copy is a compatibility default for older live commands. [window-score.py](window-score.py) verifies the raw witness and reports failed edges inside the specified wall-clock interval. The equivalent Pro model directory ends in `smk37`, under `build/dual-island-wide2-pro`. The [flash control generator](make-flash-control.py) takes the patched source, native Elite model directory, and an unused output directory. It verifies the original package byte for byte before changing the single operand. Stage that output via `--model-build`.

After generating the native drum tables, run the 17,092 B variant's [exhaustive IMA oracle](test-ima.c) from its patched source root. The extended relocation check takes `stock909` as its second argument for this variant.

```sh
python3 tools/gen_drum_samples.py build/gen/x0x_drum_samples.h
cc -std=c11 -O2 -g -fno-fast-math -ffp-contract=off -ffunction-sections -fdata-sections \
  -fno-pie -no-pie -fsanitize=address,undefined -fno-sanitize-recover=all \
  -DX0X_HOST -DX0X_D9_IMA_PRECOMPUTE=1 -Ifirmware/src -Ifirmware/src/dsp -Ibuild/gen \
  "$d/test-ima.c" -Wl,--gc-sections -lm -o "$out/test-ima"
"$out/test-ima"
```

## Resume

Start from the 17,092 B original-delay source for sound-preserving work. Retain raw DMA coverage, the original held and live event tapes, and phase-zero replay on both models. Compare the worst callbacks against the same link's flash control when claiming a placement gain. Check long driven tape and ping-pong delay to actual silence for every storage change. A passing phase-zero emulator diagnostic would still require normal load-guard runs, other phases, both voice roles, live edits and authorized physical verification before producing an installable release.
