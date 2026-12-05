# Real BREAK host parity and Elite timed control limitation

**Host BREAK passed.** Ran the actual pinned built-in factory ADPCM and production renderer/snapshot with 32 slices, 222 real lit waveform columns, held slice index 12→14, and all 16 step lock marks. Compared the two palettes and four states in warm and forced runs (eight each per cap); full RGB565 and ordered LCD transfer records match stock 8 KiB. Each cap passed 1,140 warm and 2,956 forced checks with zero capture rejects. Joint maximum **4,106→3,642 B** including 576 B DMA, leaving 2,502 B at 6 KiB. An incorrect initial test that did not prime the real engine queue before the held note remains recorded, not counted as pass.

**Elite timed original physical-key tape: diagnostic only.** Same fixture, keys and six intended fixed-frame #656 wet notes plus Chicago, kits and BREAK, with active LCD. Independently scored **0 misses of 671**, **0 XRUN**, **0 guard** each. Observed peak **10.206→10.639 ms** is not a same-transport comparison: Play feedback emerged at **3,559→3,571 ms**. First active PCM fingerprint difference was physical edge **248** (~3,565.9 ms), more than 800 ms before the six-note request; full PCM differs. Candidate run's optional tail log gzip was blocked by exhausted scratch while emulator reported zero NOR erases/programs. Terminal RAM gzip integrity and complete DMA footer verified, raw NOR and incomplete temp prefix compared byte-for-byte to original before dropping duplicate data, PCM digest retained. Do not claim six accepted MIDI events or final UI-frame counter from the unavailable candidate log. This run does not establish Elite audio parity, a 433 µs codec cost, or a release gate. Next rerun with a complete witness and isolate the Play phase before comparing audio. Pro timed control remains bit exact as previously measured; default 8 KiB stays.

## BREAK host receipts
```text
849c7d8ab78c010bbd9b93a2eee6a7ba2926bade3dba139fe96755ed5b1c2d83  break.c
d39368da9aeea5a6d0547461c4846e3f00d505718800f61cb407351e5c16c0c8  run.sh
cb00edf7a4c466f6312f528c3a45d8ae17df93ff02a9e934cdbd167d9aa39600  first-red.log
f98b6dc17d7069e77273a4b501662a5a9fcc79351a16144c91e754314915a445  out-stock8192/warm.rows
85a6c165622cd964c0e0e51407dc1af9c1ec0362e94d87007c17ff0d2c916998  out-stock8192/warm.log
88896e6ac7b06f62a8e887e0837fa8704c0d341efb006ea711dc50e60f796651  out-stock8192/force.rows
bfc485035478bf6638ea1009f7d12b1b162b4fdbf83c10b37425ffae704a1f84  out-stock8192/force.log
455884bb203fc4b9de96a549bdcd73b8cb09c7a83c296bf6b16e9ea5b0db29bd  out-short6144/warm.rows
85a6c165622cd964c0e0e51407dc1af9c1ec0362e94d87007c17ff0d2c916998  out-short6144/warm.log
8c5d683140f18c05b7cbd594b41d73da5c4b883885d646b0caf134f4bea14aeb  out-short6144/force.rows
bfc485035478bf6638ea1009f7d12b1b162b4fdbf83c10b37425ffae704a1f84  out-short6144/force.log
c32505fef0067c3392fa88257c6e74bbe803b7c5c9d4d030cb2f0f18101aeb31  out-stock8192/provenance.json
c32505fef0067c3392fa88257c6e74bbe803b7c5c9d4d030cb2f0f18101aeb31  out-short6144/provenance.json
```
