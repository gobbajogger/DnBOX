# Elite #827/#627 release-cache cross-check

Same exact one-minute MIDI tape, wet unlike presets with six sounding roots per lane, both full drum kits, five BREAK loops and controller assets as the [Elite baseline](elite-827-627-one-minute.md). Candidate differs by the [release-cache and fallback placement diagnostic](pro-authored-release-cache.md). RAM reserve margin remains 688 B, with 624 B of app flash free.

| Measure | Baseline | Cache + fallback placement |
|---|---:|---:|
| Peak render | 12.920 ms | 12.978 ms |
| Audio refills missed, active | 4,588/5,170 | 4,516/5,170 |
| Firmware XRUNs | 2,301 | 2,265 |
| Guard events | 1 | 1 |
| Four 15 s windows | 1,165 / 1,134 / 1,124 / 1,165 | 1,160 / 1,142 / 1,101 / 1,113 |

Fewer aggregate misses do not establish uniform improvement: peak increases by 58 µs and the second window worsens by 8 misses. The peak is still 2.169 ms over the bar. The candidate DMA arm shifts 26,271 modeled ticks (9.12 µs) earlier; do not identify recovered events by physical edge ordinal. The final anonymous-file save warning was after guest observation; verification found unchanged virtual NOR, zero guest writes, complete 5,496-edge trace and exact RAM/DMA hashes. The discarded earlier run stopped at 4.7 seconds and was not scored. No hardware evidence or promotion.

Across cases, authored Pro #35/#38 gains 182 misses, held Pro #867/#900 gains only six and regresses in two late intervals, and Elite has the mixed result above. The next narrower code path leaves the held fast source unchanged and checks the cache tag only inside settled release. Host parity passed and the Pro image linked; a matched replay is queued. A separate bounded instrumentation run is still resolving the actual 808 tom lane. Do not remove sound, change thresholds or treat this as a universal candidate.

- Candidate ELF: `7fdb306ad689745b599602308cfff57f1ea94784f341a6ed2d796b91d6a9af98`
- Candidate FWSC: `55f6d5853136adc872a3740b00f4d593b7d2eb234f8f62794ddbe017ae87aa20`
- Candidate NOR: `e321b7e242358174b83e5a46beff92af122fc1b0f8d91c32620f89c4417f65a5`
- Baseline report: `4eb8eb2d57cd1d33f0966bc9bb3f6c652db804aa3d32b15a3dab8c09101bd418`
- Candidate report: `7468ba82ed93ea2c54bfa70761eb7585672ea22f3f525b035921794c66bb34fc`
- Candidate DMA: `c8b9321a90234dbeb9322ca6f520915cea4e65b4c7d556e1e95009714e6d2760`
- Candidate RAM: `e9688b71d8e072edc566a00511611e0f7bba36736a6d5debe799b15be1f8579e`
