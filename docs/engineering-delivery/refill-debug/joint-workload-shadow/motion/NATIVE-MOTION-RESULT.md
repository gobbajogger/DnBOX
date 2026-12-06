# Passive workload observer parity and real motion

Pinned Pro stock ELF 2f2783bfefcd60ca7f96fa760d2ca8bdd564785bfe04903f9e399c49b23ebe69, #863/#637, same staged controller and 5.5-second exact tape. No user hardware, active DSP path, schedule, or default changed.

- Same-runner v1 on/off A/A: identical full PCM, raw DMA, RAM, input tape, FWSC and input flash; 819 exact callback/stage markers, ten additional workload samples. Runner 9a9f45b207ca327ee24e21d8b57a23cc2076e4511225949c1cb97228f9906d3c. The raw DSP workload was not calibration-eligible because v1 discarded all control fields when any smoothed control was moving.
- Red/green v2 preserves each finite current/target word and explicitly records moving controls; rejects target edits across the frame or unreported movement and emits policy_eligible=false. All five parser tests pass. V2 on-run was compared byte-for-byte with the archived v1 off baseline for the same six files; v2 runner 7a4aa2710100e5570ca1ddc41bf11bb37c415753415b09bd0fec8437da0c6e9c. This is cross-runner parity on exact firmware, not a second same-runner A/A.
- The two real pre-guard 256-frame spans, frame 184320 and 184576, used mask 10. Several controls were still moving in both parts: oscillator, FM and effects on A; oscillators, cutoff, resonance and effects on B. Any future bound for this transition must include the reference fallback. Static preset values and a previous idle estimate are not valid substitutes. These observations contain observed workload, launch and ordered-commit timing, not calibrated route counterfactuals.

## Independent S1 directional K0 candidate

Host exactness and frozen layout checked independently. Paired Pro #303/#649 directional K0 on K2 neutral order changed first full refill 13.793→13.691 ms at musical cursor 184832, same PCM and same 310 physical failed refill IDs, guard1 in both. This is a local timing improvement, not a verified native DSP admission or a dropout recovery. The mirror, non-admitting negative, outer shape call overhead and any candidate routing decision are still unqualified.

The bank screen currently has 43 scored of 1,812 instances: 36 true heavy and seven rejected for insufficient load. Rejected rows are not coverage. Extracted duplicate Rust installer directories were removed after preserved archive integrity and installed toolchain checks; reclaimed 599 MiB without touching source or raw results.
