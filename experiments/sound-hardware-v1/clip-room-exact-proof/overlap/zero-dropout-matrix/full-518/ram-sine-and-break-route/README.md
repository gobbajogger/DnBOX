# #518 throughput batch: BREAK placement and exact sine tables

No firmware is released. Strict pinned Pro/Elite emulator at stock 360 MHz; 10,809 µs maximum and zero dropped/repeated banks remain mandatory. Every heavy run includes the original wet #518 patch with six held notes, Chicago, both sequenced kits and real BREAK. See reproduce-notes.md.

## Matched native Pro results

| Variant | Worst µs | Late IRQs | Repeated audio spans | Render completions | XIP free |
| --- | ---: | ---: | ---: | ---: | ---: |
| Exact previous phase-cache baseline | 21,397 | 175 | 174 | 441 | 1,844 B |
| BREAK on peer, no rollback | 20,911 | 171 | 171 | 443 | 1,844 B |
| BREAK on peer, forward rollback | 21,073 | 172 | 171 | 443 | 1,396 B |
| Whole sine wave, XIP table | 21,064 | 175 | 175 | 439 | 1,332 B |
| Whole sine wave, initialized-RAM table | 20,880 | 175 | 174 | 440 | 1,332 B |
| Half sine wave, initialized-RAM table | 20,955 | 175 | 174 | 440 | 1,668 B |
| BREAK on peer and whole sine wave in RAM, no rollback | 20,480 | 171 | 170 | 444 | 1,316 B |
| BREAK on peer with forward rollback + half sine wave in RAM | 20,795 | 171 | 170 | 444 | 1,220 B |
| Pulse-to-saw shortcut | 21,642 | 175 | 175 | 439 | 2,212 B |
| Compressor gain epoch | 21,309 | 175 | 174 | 440 | 1,828 B |
| Lower LFO output-only tape | 21,053 | 175 | 175 | 439 | 1,796 B |
| 808 closed/open hat specialization | 21,327 | 176 | 175 | 439 | 1,444 B |

Guarded Pro combined image leaves 1,228 B in app static RAM and 27,124 B audio-pool margin after the 8,192 B reserve. The forward rollback journals mutable BREAK, FX/stutter and cost state; reverse or pending restart stays serial. The target's normal path was replayed, but injected mailbox faults were tested only on the host: 1,295,886 frames, 2,000 accepted descriptors, exact renderer state and PCM, four delivery modes. Reject release and do not use unguarded routes as candidates.

## Matched native Elite results

| Variant | Worst µs | Late IRQs | Repeated audio spans | Render completions |
| --- | ---: | ---: | ---: | ---: |
| Exact phase-cache plan 3 | 20,866 | 174 | 173 | 441 |
| BREAK on peer, no rollback | 21,035 | 171 | 171 | 443 |
| BREAK on peer, forward rollback | 21,067 | 172 | 171 | 443 |
| BREAK on peer with forward rollback + half sine wave in RAM | 20,787 | 171 | 170 | 444 |

Guarded combined Elite leaves 1,212 B XIP, 1,228 B in static RAM and 27,124 B audio-pool margin after reserve. Guarded combined Elite and Pro produce byte-identical captured PCM, including the existing repeated sections. This compares the two models, not candidate vs old or original app parity. Both exceed the target by roughly 10 ms with obvious dropouts.

The table changes matched 16,744,960 sampled float inputs exactly, including signed-zero and boundaries. The isolated full-table Pro scene with six real notes and no transport had bit-identical native PCM over all 352,941 frames and zero reported late IRQs; 11,326 to 10,890 µs peak with one final callback still in flight in both captures. A valid fidelity check for this compact algorithm, not original app parity, and still 81 µs above the target without the rest of the mix. Reconstructing the half wave with sign reversal costs some computation but saves 336 B XIP and 512 B static RAM compared with the whole-wave placement on the stock plan.

Pulse, compressor and LFO tape each passed 184,864 matched host stereo frames with full state and injected worker faults. Pulse increased peak and repeated audio; compressor saved 88 µs of peak with no repeated-audio benefit; LFO saved stack scratch and one sampled peak but repeated 512 extra frames. Keep their code as rejected variants, not cumulative savings. Further 909 classification work was ruled out by measured residency and non-shared state. The profiler preserved raw PCM and major counts but changed 149 edge cycle timestamps and terminal RAM; use it to locate costly code, not to prove causality or per-bank write coverage.

Carry forward the guarded combination as a diagnostic starting point only, with the older byte-matched phase-cache comparator and strict workload witnesses retained. More than 9 ms remains on both models; the next work needs a larger throughput change than another table or arithmetic micro-tune.
