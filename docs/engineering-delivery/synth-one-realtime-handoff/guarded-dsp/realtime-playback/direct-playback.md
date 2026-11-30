# Full-arrangement playback with direct DMA

The direct profile renders into the inactive 512-frame DAC bank at 360 MHz and 44.1 kHz stereo. It removes the 4,096-byte software queue from the delay region and saves one 11.605 ms audio half of buffering. The 10.809 ms peak-render gate and runtime load guard apply throughout. The build uses `-Os` for `firmware/src/dsp/fxbus.c` and uses the existing DSP algorithms and tails. [Build settings](direct-settings.json)

The fixture plays Synth One preset 518 with Delay and Room, Chicago, all 11 rows of each kit, and the BREAK user sample. Each run checks that all drum rows triggered in the last 2.5 seconds. The extra mixer-delay runs verify a 909 send of 85, an inactive delay-backed code copy, and audio history on both sides of the code boundary in the 158,400-byte mixer ring. The native audit checks the copied code with two PI32 decoders, both physical banks, the ring and the SRAM boundaries.

The first direct Elite build had 924 bytes of flash free. Compiling just the mixer FX unit with `-Os` recovered 256 bytes and cleared the 1,024-byte reserve. Size optimization of the entire engine produced branches out of the copied SRAM range. In the eight-second Elite mixer-delay control, the queued reference peaked at 9.350 ms. Precomputed pulse coefficients and a permanent SRAM Room stage raised the peaks to 9.398 ms and 9.570 ms, respectively.

## Results

All 24 direct runs completed 24 seconds of strict emulation on the stock 11.605 ms bank cadence. The witness scored 48,120 refills with zero incomplete or late refills, active-bank writes, repeated audio banks, firmware xruns, or load-guard activations. The shortest time from the final write to the bank flip was 1.613 ms. All 37,200 DAC halves that began after six seconds contained audio. [Per-run scores and hashes](direct-measurements.json)

| Workload | Runs per model | Elite peak render | Pro peak render |
| --- | ---: | ---: | ---: |
| Live ARP, offsets 0–5 ms | 6 | 8.573 ms | 8.536 ms |
| Six held notes, both instrument assignments | 2 | 8.374 ms | 8.376 ms |
| Live ARP with mixer delay, offsets 0 and 5 ms | 2 | 10.000 ms | 9.983 ms |
| Six held notes with mixer delay, both assignments | 2 | 9.795 ms | 9.792 ms |

The Elite and Pro images leave 1,180 and 1,188 bytes of application flash free, respectively. Both leave 688 bytes above the 8 KiB pool reserve. The native audit checked 7,057 relative transfers per model. The 14 Python fixture tests, 12 Rust witness tests, ALNK timing checks, and mixer FX equivalence test at `-Os` passed.

The broader host run was stopped after recording 32 failing test groups. The build-composition group reproduced the same three failures on the starting commit and this checkout.

The queued controls on the same emulator peaked at 8.482 ms on Elite and 8.477 ms on Pro for offset-zero live ARP. With mixer delay enabled, those peaks were 9.847 ms and 9.875 ms. The paired direct runs met the render target and removed one buffered interval.

## Timing model

Both queued reference binaries reproduce the original ELF and application hashes. The prior lab runner revision is unavailable from public Git, so this checkpoint uses the public `fm1-emu` revision below with the archived bank witness ported to its ALNK scheduler. It counts eighths of a CPU cycle. The lab runner counted sixteenths and produced different timing on the same queued binaries. The two sets of timing results describe their respective emulators. Hardware playback and timing on the archived lab runner remain unverified for this profile. [Archived queued results](measurements.json) · [Public emulator revision](https://github.com/joakimeriksson/fm1-emu/commit/d4afcda318d3e66decfc51bf6e24b2272f6bc86b)

## Reproduce

Use the same JieLi toolchain, AC79 SDK, and model-matched controller templates as the queued profile. The commands expect Rust 1.95.0 with the native `fm1-live` build dependencies installed, and Python with NumPy for the replay tools. [Native build and template setup](README.md#reproduce) · [Fixture and witness](../../README.md#reproduction-inputs) · [Emulator license](../emulator-LICENSE)

```sh
set -eu
source_root=$(pwd)
fixture=$source_root/docs/engineering-delivery/synth-one-realtime-handoff/fixture
dsp=$fixture/../guarded-dsp
profile=$dsp/realtime-playback
out=$(mktemp -d)
emulator=$out/fm1-emu

git clone https://github.com/joakimeriksson/fm1-emu.git "$emulator"
git -C "$emulator" checkout --detach d4afcda318d3e66decfc51bf6e24b2272f6bc86b
git -C "$emulator" apply --index \
    --include='crates/fm1-live/tests/dnbox_dma.rs' \
    --include='crates/fm1-soc/src/dnbox_dma*.rs' "$fixture/emulator-dma-witness.patch"
git -C "$emulator" apply --index --unidiff-zero "$profile/public-emulator.patch"
(
    cd "$emulator"
    cargo +1.95.0 test --locked -p fm1-soc --lib dnbox_dma
    cargo +1.95.0 test --locked -p fm1-live --test dnbox_dma
    cargo +1.95.0 build --locked --release -p fm1-emu -p fm1-live
)
fm1_live=$emulator/target/release/fm1-live
decoder=$emulator/target/release/fm1-emu

export X0X_FITTAB_RODATA=1
sed '/^-DDNBOX_DIAG_QUEUED_/d' "$profile/flags.txt" > "$out/direct-flags.txt"
sh "$fixture/build-project-builder.sh" "$source_root" "$out/bootstrap-layout.bin"
sh "$dsp/build-layouts.sh" "$source_root" "$out/direct-flags.txt" "$out/layout"
target_layout=$out/layout/target-layout.bin
arp_layout=$out/layout/live-arp-layout.bin

for model in elite pro; do
    python3 "$dsp/build-diagnostic.py" "$model" --flags "$out/direct-flags.txt" \
        --settings "$profile/direct-settings.json"
    build=$source_root/build/realtime-direct-$model
    model_dir=smk37
    if [ "$model" = elite ]; then model_dir=smk37-elite; fi
    elf=$build/$model_dir/x0x.elf
    app_size=$(wc -c < "$build/$model_dir/x0x.bin")
    test "$((552672 - app_size))" -ge 1024
    python3 "$profile/audit-layout.py" "$elf" "$JIELI_TOOLCHAIN/common/bin/objdump" "$decoder" --direct

    for send in 0 85; do
        set --
        if [ "$send" = 85 ]; then set -- --mixer-delay "$send"; fi
        run=$out/$model-send$send
        python3 "$fixture/stage.py" "$source_root" "$model" "$run-live-stage" --build "$build" "$@"
        offsets="0 1 2 3 4 5"
        if [ "$send" = 85 ]; then offsets="0 5"; fi
        python3 "$fixture/replay-live-arp.py" "$source_root" "$fm1_live" "$elf" \
            "$run-live-stage" "$run-live" --layout "$target_layout" --arp-layout "$arp_layout" \
            --duration-ms 24000 --dma-witness --offsets $offsets

        for owner in a b; do
            python3 "$fixture/stage.py" "$source_root" "$model" "$run-held-$owner-stage" \
                --build "$build" --six-held --s1-owner "$owner" "$@"
            python3 "$fixture/replay.py" "$source_root" "$fm1_live" "$elf" \
                "$run-held-$owner-stage" "$run-held-$owner" --layout "$target_layout" \
                --duration-ms 24000 --dma-witness --offsets 0
        done

        for shot in "$run-live"/shift* "$run-held-a"/shift0 "$run-held-b"/shift0; do
            python3 "$fixture/replay_clock.py" "$elf" "$shot" --duration-ms 24000 \
                --coverage-start-ms 1000 --nonzero-after-ms 6000
        done
    done
done
```

For the queued controls, build with `flags.txt` and `settings.json` from the archived profile and use the same public witness. Replay live offset 0 at both send values. The raw DMA and PCM captures stay local. The receipt records their SHA-256 hashes and minimum time from the last write to the scheduled bank flip.
