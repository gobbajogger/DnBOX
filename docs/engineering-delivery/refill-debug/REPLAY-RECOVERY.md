# Rebuilding the short live refill replay

This documents the December 4 recovery of a **diagnostic Pro build**, not a release or exact reproduction of the lost ELF. No physical device or published firmware was modified.

## Pins verified in the recovery

| Input or artifact | Identity |
|---|---|
| Firmware source | [`8c8852e6d66c4d46df06b4d464822ff6a08ef076`](https://github.com/gobbajogger/DnBOX/tree/8c8852e6d66c4d46df06b4d464822ff6a08ef076) |
| Public emulator source | [`d4afcda318d3e66decfc51bf6e24b2272f6bc86b`](https://github.com/joakimeriksson/fm1-emu/tree/d4afcda318d3e66decfc51bf6e24b2272f6bc86b), source tar SHA-256 `789095a01e64bfe0a53191a925aedba28998c88cf507b50f704d2ca5bc3e57ee` |
| Rebuilt public strict `fm1-live` | `c17ee7cb848e9793065cab538a4b2cd68843e32581b1763e4ac7083da90186f8` |
| Pro diagnostic package (before controller insertion) | `70dedd06482c9a1ba3a79eeba00d27953866aff35638be362cfcfc60b0afe153` |
| Pro diagnostic ELF | `d3ff581d9b2c02169e7f4752910e6b7430e08d827d9b23c6504f652bd05e2f71` |
| Captured fixture project #867/#900 | `880582f08656213fd65cb9140b98e8cbc9f07b1dade947449d619e1dbb336e93` |
| Captured fixture project #900/#867 | `30fe84a296a60abde2bee22c4ea946baeff9a1b15a039a025fa6400847ba0757` |
| Preset bank | `d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43` |
| Existing stock controller | `a334208b51f62bc7231ebb76a6de0dfa260033d7f7316e5b92053c540bc1d984` |
| BREAK slot 1 / 2 | `77ae0a208740797b35f5a92164980e8a48b1529e5c003ff9e706481719500cf8` / `5c87d668124fff63d092acb0493c94515a9010463c148c0fc9bf522bea0ee947` |

## Repeat in a disposable workspace

1. Use the [held-screen recovery](../native-ble-prototype/integrated-good/all-in-sram/peak-profile/lane-scheduler-pilot/held-screen/restore.sh) dependency pins and fixture build. Extract the five BREAKs, preset pack and stock controller through the existing [stager](../native-ble-prototype/integrated-good/stage.py) from the pinned Nightly Pro package (`4d4b567a01a190a3fcdc8fe922fc52180477b213c68154ea720a86ecef711345`), not from a similarly named release. The separately verified prior Nightly sample package (`c4c6d240…`) supplies the identical two BREAK byte ranges if needed. Keep protected and private input bytes out of GitHub.
2. With Rust `1.100.1` under its recorded hashes, apply only the two included new DMA witness files plus live test source from the [DMA witness patch](../synth-one-realtime-handoff/fixture/emulator-dma-witness.patch), then the [public port](../synth-one-realtime-handoff/guarded-dsp/realtime-playback/public-emulator.patch). Apply the [route probe](../native-ble-prototype/integrated-good/all-in-sram/peak-profile/lane-scheduler-pilot/legacy-room-route/emulator-route-probe.patch) with the selector allowlist narrowed to `20|24` for this diagnostic. Run `cargo test --locked -p fm1-soc --lib dnbox_dma` (**10 passed** in the rebuild) and `cargo build --locked --release -p fm1-live`.
3. Start from the firmware pin above (already contains integrated DSP source), the [shared candidate flags](../shared-playback-candidate/shared-candidate-flags.txt) plus `DNBOX_DIAG_S1_BP_COS_CACHE=1`, `DNBOX_DIAG_S1_BP_POSITIVE_COS=1`, and `DNBOX_DIAG_SMK_MASTER_SEED=1`, and set `DNBOX_DIAG_CHICAGO_TABLE_FIXED64=1` in the build environment. Apply the existing diagnostic [stock RAM/pool boundary patch](../native-ble-prototype/integrated-good/all-in-sram/peak-profile/lane-scheduler-pilot/legacy-room-route/fit-stock-ram.patch), then build Pro using JieLi 20260730.1 / AC79 V1.2.14, the same shared matched build settings, and profile `lane-legacy-recovery`. Do not claim ELF equivalence with the lost run; the binary and fixture hashes above are the actual rebuilt inputs.
4. Adapt [run-natural-order.sh](../shared-playback-candidate/lane-order/run-natural-order.sh) to those paths and add the firmware `tools` directory to `PYTHONPATH` for `add_ctl`. Run the old normal planner versus the V3 pilot (20/24) on both fixture orders, with `score-natural-order.py` as the per-arm independent scorer. Preserve stdout/stderr, score JSON and SHA-256 receipt as each arm finishes. For causal profiling, never pass `FM1_TPROF` to the strict DMA-witness run: the emulator intentionally rejects that combination. A separate instrumented replay must match the strict uninstrumented PCM and state before its per-core timing can be used to explain gaps.

The live four-arm comparison was started after regeneration and stager verification. This note does not contain results or identify the CPU reason for a missed refill.
