# Dedicated worst-case stress cohorts

Held, note transitions, authored ARP, and service load do not substitute for one another. Use matched board, exact toolchain/profile, preset order, event fixture and independent cadence on baseline and candidate. Preserve FX, audio, order, reserves and deadlines.

1. Sustained unlike: 24 s, phase +5 ms, six held roots per lane, #656/#627 on both boards and both orders. Keep the short and long measurements distinct. Require exact ordered fixture, native voices/wet settings, both 11-row kits and all five BREAKs, physical flip/PCM witness, peak, XRUN and guard. This is not an authored ARP or service-load test.
2. Release/retrigger: separate 8.5 s factory #656/#627. transition.py fixture generates exactly twenty USB MIDI events, Play and stage-watch configuration. Maintain six active gated roots per lane in early and restored tranches. Alternate four same-owner release/retrigger events between lanes, observing release stage 2 then restored stage 1 and the full opposite lane. Use the immutable base flash and FWSC, strict runner and phase-zero observer on exact pinned Pro ELF. DMA windows refer to request times, not latency measurements; the voice-stage proof uses actual native observations. No isolated wet-tail or transport/USB load claim.
3. Authored ARP: require actual accepted sequencer backend note transitions in early and late windows; terminal ARP flags and MIDI traffic can be supporting evidence but do not prove sustained voicing. External USB clock needs verified Ext/Auto settings and actual source ownership, enqueue/dequeue and accepted sequencer events.
4. Controlled service workload: require actual applied USB/MIDI/UI inputs/outputs during heavy render windows. The emulator's normal '--usb --lcd-only' flags and incidental LCD do not imply service stress. No hardware claim.

After strict witness/terminal load checks, run:
    python3 -B transition.py fixture > transition-fixture.json
    gzip -dc run.log.gz | python3 -B transition.py witness
    python3 -B score_tranches.py dma.jsonl dac.s16le 0x1c484bc /path/to/dma_score.py
    python3 -B -m unittest -v
Only the exact native owner root/stage offsets and physical DMA address for the pinned baseline may be used by these recipes. They are diagnostic and do not admit a release.
