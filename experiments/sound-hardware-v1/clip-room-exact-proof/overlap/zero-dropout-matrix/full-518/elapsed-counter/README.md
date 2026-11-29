# #518: paired DMA late-service counter audit (Pro, stock 360 MHz)

The elapsed-time guard detects an even number of DMA half changes *during* an IRQ service. The archived actual-handler regression detects the old false negative and passes the guard (odd/even changes, exact threshold, ACK time, wrap and aux only). It does not count every missed DMA period and does not establish when debt accrued before IRQ entry. A separate idle negative control had zero late events in both images; both were stopped during the last IRQ (615 completed services, 616 DMA edges each), illustrating why the raw difference is not itself a decoded missed-bank count.

| Same heavy project/inputs | Peak | IRQ late events | Completed services / edges | Repeated spans / frames | Free XIP |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unchanged phase-cache control | 21,397 µs | 175 | 441 / 616 | 174 / 89,088 | 1,844 B |
| Elapsed-time guard only | 21,335 µs | 175 | 439 / 616 | 175 / 89,600 | 1,828 B |

Native replay used pinned fdd1504d…, the exact #518 project, 6 held notes, both kits, actual Chicago sequence and BREAK, and active Delay and Room. The rebuilt control package, ELF, final NOR and PCM matched the previous Git receipt exactly. The two images used one seed and write no flash on replay. Separately for **each** image enabling the passive trace left the package, final NOR, RAM and PCM byte-identical. Between images both PCM and edge timestamps differ: instrumentation changes guest timing. Do not treat the 62 µs reduction in isolated peak as an improvement. RAM and audio-pool use were unchanged; pool margin stayed 27,464 B after reserve.

Keep this guard as a diagnostic patch only, not a throughput win or replacement for a per-bank independent witness. No production or installed firmware changes. Neither image passes 10,809 µs and zero dropouts. The tom decay fix for the separate split-tom layout is not part of this build; this exact control retains the original five-entry storage.

The wrapped-source delta in the owner's shared checkpoint (inner ZIP SHA256 5ae30ee2317d2fd8cf204ca5fc8509bd2f1fa594237fa0f72f9205525fddec1a) is the provenance for the two extracted patch files. Apply these on separate clones of the composed phase-cache baseline (parent README and follow-up phase-cache notes). For the trace comparator, run identical replay with FM1_AUDIO_TRACE=1 included inside stage-replay.sh's env -i command. Give compare-replay.py two variant directories with bare/ and trace/ subdirectories and corresponding bare-receipt.json and trace-receipt.json from full-receipt.py. Predicates are intentionally diagnostic and never qualify a build.
