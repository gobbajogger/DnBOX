# Held Pro native callback charge: 808 split not in the active route

Pinned Pro held #867/#900, one minute, v3 binary with prefix never active. Exact passive profiles reproduce each run's DMA/MIDI prefix through e341/e342 respectively. Clean callback 336 renders [256, 256]; missed callback 337 renders [12, 244, 256]. All spans use mask 0x0A (909 and Bass A on core 0; 808 and Bass B on core 1), mode 0. The untouched baseline showed the same callback/spans/mask and partial 2048-byte e340. Baseline clean/late 11.160/12.143 ms; v3 clean/late 11.178/12.129 ms. The latter finishes 525 µs after the real flip and exceeds the 10.809 ms release bar.

Callback-local modeled instruction charge, v3 clean→partial (µs at model rate, not measured hardware cycles or wall-time contribution):

| Routine or group | Clean | Partial |
|---|---:|---:|
| Core 0 generic voice loop | 3566.7 | 3571.3 |
| Core 1 generic voice loop | 3282.1 | 3289.1 |
| Core 0 wait | 76.5 | 383.9 |
| Core 1 808 tom tick | 227.8 | 471.2 |
| Core 1 hat split gate/runner/shell, exclusive sum | 0.0 | 202.7 |
| Core 1 BLE address region | 219.5 | 458.5 |

The 909 develops additional tom routines on core 0. The three listed 808 hat routines appear only on the late callback. BLE address charge is not a cause attribution. The generic voice loop remains the largest steady cost, but does not explain the clean-to-partial difference in this pair. Sum of charged instructions is not additive across parallel cores or a promise of net savings.

Do not apply v3's same prefix-before-909 scheme on mask 0x0A: in this route 808 work already starts parallel to core 0's 909, waiting only to mix. The prefix-before-909 handoff would create a new dependency and delay Bass A. A reverse handoff would need measured core 0 headroom and exact state/abort recovery, neither shown here. First isolate charged 808 inner paths with exact instruction visits on callback 337 to avoid optimizing a branch the test does not execute.

Stage captures SHA-256 e339/e340: `99ab1ede5b611b8d7c0bc41940abe394d6c0624fdbb2d807a401fb48c84d3572` / `38b1fbc46b71c9d2e1bad1759779fff6b4c8269d18332d0f0c53675e4e69430c`.
Charged captures SHA-256 e339/e340: `9834ac5190a17a12dc0c030004ae5532a107ce9c3ad787761bbfa90ad06e9071` / `9a7c039268c05fedf9f411833fc8e54258d1c47f97d59257be2b82bf08e5a199`.
