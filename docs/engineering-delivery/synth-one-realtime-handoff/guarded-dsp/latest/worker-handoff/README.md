# What keeps the Synth One worker out of the heavy live replay?

Diagnostic source and receipts, not an installer or a timing pass. No phone, Mac, or hardware writes were used. Pinned source: 1c6f0ed943c96d90e46c70914e526866300aab67 with the live-Chicago patch from 064728b6. Apply worker-admission.patch on top; worker-claim.patch additionally accounts for the reasons the main core could not hand off work. Both probes are opt-in. The native build uses the same target units and stock-delay flags as the earlier Dot follow-up with the suffix in ww-flags.txt. Use the official fixture builder, stage and layout at 064728b6. The replay is fixed-tail diagnostic Pro, 360 MHz, offset 0; old fdd1504d fallback, not the independent DMA-write observer.

## Measured coverage
Two captures of the same instrumented binary, ending at 5,199 ms (before the first injected chord note) and 8,000 ms, give the following deltas: 64,310 Synth One timeline frames, 64,220 eligible, 8,842 counted as consumed by the main core. The latter includes 50 frames from a request queued before 5,199 ms, then consumed after that shot ended. No moving controls or LFO guard rejection. No failed starts or aborts. The 90 ineligible frames were too short to claim. These are timeline frames, not voice-samples and not DMA refills. A separate build with the claim probe gave 9,086 accepted frames across its complete 8-second shot, close to the first probe's 8,970.

Across the complete second shot, 5,923 refusal polls found both the drum-mix handoff incomplete and pending peer jobs, another 939 found peer jobs pending after drum-mix handoff, and one found the mailbox still busy after the bookkeeping had cleared. These are retry polls, not equal-duration cycle measurements. The worker check was not blocked by parameter controls. Existing independent voice admissions in the inner DSP kernel are a different question.

Only after the peer's predecessors finish can the code use its worker. Improving the drum critical path or finding a safe finer-grained handoff is the thing to measure next; do not weaken the stage, queue, busy, or cancellation guards. Peer Chicago work could also consume time after the drum stage; use a fixed linked image and change only its Chicago routing data byte, not a compiler flag between arms, to separate that effect.

## Same-binary Chicago routing A/B

Build Pro with owner-flags.txt and the same target compiler settings. Use build profile `pro-worker-owner`. Run stage-owner.py with the authorized SDK path to verify package regeneration and change only the linked `.data` byte `eng_peer_chicago_test` from 1 to 2. The script requires the authorized model controller template in the fixture directory and prebuilt project serializer; output files are disposable. Compare with replay-live-arp.py at offset 0 using the exact target layout and old fallback emulator. The saved receipt checks input identity and records separate native firmware underruns and nonzero same-bank repeats.

| Chicago placement | Synth One peer frames consumed | Eligible | Pro peak | Firmware XRUN | Repeated halves |
|---|---:|---:|---:|---:|---:|
| Peer enabled | 9,092 | 65,102 | 15,456 µs | 116 | 115 |
| Main core only | 32,210 | 63,918 | 16,133 µs | 124 | 123 |

The one-byte intervention freed the second core for more Synth One frames, but made the whole workload slower by 677 µs and eight firmware underruns. Do not promote it. The staged stimulus was matched, but runtime callback progress and the terminal gated root set differ, so this shot is not a same-callback audio/state or live recovery proof. A higher worker utilization number is not a timing win by itself. The 808/909 stages still block many polls in both cases; prioritize eliminating exact drum work upstream and use a stage-timed native replay before attempting a more complex handoff. No diagnostic passed the real-time gate.
