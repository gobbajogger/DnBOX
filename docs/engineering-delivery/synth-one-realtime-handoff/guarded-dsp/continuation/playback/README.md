# Full-arrangement playback checkpoint

The build flags enable exact Q11 summation in the global reverb and place the original Synth One sine table in SRAM. Use the original 360 MHz, 512-frame fixture, with both kits, BREAK, Chicago, and six wet Synth One voices. The engineering target is 10.809 ms with no missed refills.

From the firmware root, with the pinned compiler, SDK and controller templates from the [fixture instructions](../README.md), build the two tested layouts.

```sh
d=docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp
p=$d/continuation/playback
python3 "$p/dnbox-layout-build.py" "$d/build-diagnostic.py" "$p/reverse-order" elite --profile cache-reverse --flags "$p/ram-sine-flags.txt" --settings "$d/continuation/five-settings.json"
python3 "$d/build-diagnostic.py" pro --profile ram-sine-pro --flags "$p/ram-sine-flags.txt" --settings "$d/continuation/five-settings.json"
```

Use the [held and live replay instructions](../../README.md) with those profiles and layouts built from `ram-sine-flags.txt`. The eight-second live runs measured 15.088 ms on Elite and 15.086 ms on Pro, each with 222 failed refills out of 612. Both 24-second runs missed 1,601 of 1,991 refills. The reverb host comparison matched audio, state and delay history byte for byte. Synth One live delay and wrap tests passed.

## SRAM placement and flash timing experiments

Each `cache-data-*.patch` is a complete, standalone diagnostic against the original `40d7545b` checkpoint. Apply one to a clean worktree at that commit. Build Elite with the same settings and flags as above, using the original build script directly. These layouts borrow a cache-backed RAM region present in the emulator. Availability on physical SMK-37 hardware remains unverified. With normal modeled flash timing, the wider layout reached 14.449 ms and 205 failed refills. The extended layout reached 14.312 ms and 206 failed refills. Both scored 612 edges.

Apply `emulator-diagnostics.patch` after the archived DMA and service observer patches. Use `DNBOX_TIMING_MAP` with a line such as `ms 5200 8000`, plus `DNBOX_CENSUS` or `DNBOX_MISS` pointing to output files. The two Python summaries accept the ELF and the respective census or miss-line output. A passive replay reproduced the checkpoint PCM, DMA, RAM and NOR byte for byte. The separate `DNBOX_IDEAL_XIP=1` sensitivity run removed modeled flash stalls and completed 24 seconds with zero failed refills on both models, peaking at 9.119 ms on Elite and 9.115 ms on Pro. Keep that setting unset for timing qualification.
