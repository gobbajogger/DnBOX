# Full-arrangement playback with a queued DMA half

The follow-up [direct DMA profile](direct-playback.md) uses the stock two DMA banks and includes a repeatable public-emulator witness.

The optional playback profile keeps the stock 360 MHz clock and 512-frame stereo DMA banks. One 4,096-byte software buffer holds the next rendered half. The interrupt copies that half into the inactive bank before rendering its successor. This adds 11.605 ms of DAC latency. The software buffer is outside the mixer’s 158,400-byte global delay ring and both stack reservations.

The load guard remains active. With a queued half it measures backlog as well as render cost. It asks the DSP to shed load when work gets half a DMA period behind and leaves one eighth of a period reserved for the bank copy. The PERF display and the replay report still measure the whole render. The original 10.809 ms render target and physical-device qualification remain open.

The optional SRAM copy uses the quiet global delay ring for render code. The first nonzero mixer-delay send retires the copy after both cores finish their jobs, clears its prefix and makes the full ring available. Synth One’s Delay and Room have their own storage throughout. A project reinitialization leaves the logically zero ring alone while the copy is active. The checked controller boundary still controls whether the SRAM entry points can be published.

The recipe restores the C23 source from `7ce3e1ed03c82cf810db322700d83e2e32fb7ff2`, the recovered compact 909 metadata and the contiguous 808 tom prefix. It adds the delay-backed code placement, the queued refill, and peer Chicago scheduling in either instrument assignment. The peer uses the unused Synth One workspace for rollback and preserves the original order of all bus sums. [C23 source and 808 prefix](https://github.com/gobbajogger/DnBOX/commit/7ce3e1ed03c82cf810db322700d83e2e32fb7ff2) · [909 recovery](../d0-recovery/README.md)

## Results

Sixteen 24-second strict emulator runs completed with zero missed refills, active-bank writes, repeated active audio banks, or load-guard activations. Each run verified the original tails, Synth One’s wet Delay and Room, Chicago, all 11 triggered rows per kit, and BREAK. Live ARP used offsets 0 through 5 ms. The held scene exercised Synth One in each instrument slot. [Per-run scores and hashes](measurements.json)

| Model and scene | Failed refills | Peak render | Minimum time from final bank write to flip |
| --- | ---: | ---: | ---: |
| Elite live ARP | 0 / 11,964 | 12.732 ms | 8.697 ms |
| Pro live ARP | 0 / 11,964 | 12.738 ms | 8.512 ms |
| Elite six held, both assignments | 0 / 3,988 | 12.508 ms | 10.664 ms |
| Pro six held, both assignments | 0 / 3,988 | 12.466 ms | 10.676 ms |

The native audit checked 7,072 relative transfers on each model with two decoders. The Elite and Pro builds left 1,276 and 1,284 bytes of application flash, respectively. Both left 688 bytes above the 8 KiB pool reserve. The application SHA-256 hashes were `337d9e8e1f1d5f876262488443993e04f005847b8248ec41609c236a0c7afb31` for Elite and `c2903ac99af208fc2b0b17ddae72b7f0d13bf70d02036901ee817cf0bedd42ab` for Pro.

Host checks passed for Synth One delay edits, 288,000 exact delay-wrap reads, the 808 control table, 93,323,264 exact IMA cases, and the existing FX and storage-region tests. The bare Elite build exceeds the SRAM pool at the starting commit and in this continuation. The build-composition suite reports the same three pre-existing failures in both checkouts.

In a separate Elite run with an added global mixer-delay send, the SRAM copy retired and the full ring received wet audio. That heavier configuration missed 10 of 615 refills and triggered the guard. A separate injected Chicago publication failure recorded 706 rollbacks. Both engines reported running at the end.

## Reproduce

From this checkout, set `JIELI_TOOLCHAIN` to JieLi Linux 20260730.1 and `AC79_SDK` to the pinned AC79 SDK tree at `5fa84a9b2f723a5e9337ad79dc2ad741fc98fe2d`. Set `FM1_LIVE` and `FM1_EMULATOR_DECODER` to native release builds from emulator base `ba83317aa55cbcdb2830c5da97d5f64b763499e2` with the archived DMA witness and service-observer patches. The fixture checks both controller templates against the recorded public package and controller hashes. [Fixture setup](../../README.md) · [DMA witness patch](../../fixture/emulator-dma-witness.patch) · [Service observer patch](../service-observer.patch)

```sh
source_root=$(pwd)
fixture=$source_root/docs/engineering-delivery/synth-one-realtime-handoff/fixture
dsp=$fixture/../guarded-dsp
profile=$dsp/realtime-playback
out=$(mktemp -d)
export X0X_FITTAB_RODATA=1

sh "$fixture/build-project-builder.sh" "$source_root" "$out/bootstrap-layout.bin"
sh "$dsp/build-layouts.sh" "$source_root" "$profile/flags.txt" "$out/layout"

for model in elite pro; do
    python3 "$dsp/build-diagnostic.py" "$model" --flags "$profile/flags.txt" \
        --settings "$profile/settings.json"
    build=$source_root/build/realtime-playback-$model
    model_dir=smk37
    if [ "$model" = elite ]; then model_dir=smk37-elite; fi
    elf=$build/$model_dir/x0x.elf
    python3 "$profile/audit-layout.py" "$elf" "$JIELI_TOOLCHAIN/common/bin/objdump" \
        "$FM1_EMULATOR_DECODER"
    python3 "$fixture/stage.py" "$source_root" "$model" "$out/$model-stage" --build "$build"
    python3 "$fixture/replay-live-arp.py" "$source_root" "$FM1_LIVE" "$elf" \
        "$out/$model-stage" "$out/$model-live" --layout "$out/layout/target-layout.bin" \
        --arp-layout "$out/layout/live-arp-layout.bin" --duration-ms 24000 --dma-witness
done
```

The replay writes its JSON even when the historical 10.809 ms render gate returns exit status 1. Check the full workload, zero guard activations, all tails, the input seed and the raw refills in each result. Recheck each trace with `fixture/replay_clock.py ELF SHIFT_DIR --duration-ms 24000 --coverage-start-ms 1000`. For held notes, stage with `--six-held --s1-owner a` or `--six-held --s1-owner b` and use `fixture/replay.py` with the same native target layout, duration and witness. The held scene’s input is independent of the live panel tape.

The earlier cache-off observer also disabled instruction-cost accounting on core 1. Its 8.167 ms measurement is unsuitable for estimating placement gains. After preserving measured instruction costs on both cores, the cache-off control for the direct build peaked at 12.100 ms with 45 missed refills of 1,995. The normal-cache measurements use the pinned strict runner.
