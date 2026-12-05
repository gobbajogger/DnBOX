# Whole-refill architecture checkpoint

The difficult Pro #656+#627 callback e484 took 13.789 ms against the 10.809 ms bar. The after-wait dry handoff has a 756.046 µs optimistic wall-time ceiling, including Delay and other work that cannot necessarily transfer. It excludes even a 760 µs late-only gain for that replay, before handoff overhead. The older #657+#900 half 348 has a weaker 999.724 µs Room-entry proxy, not a proven saving. Neither replay certifies spare capacity before the wait. The earlier conditional envelope is not idle time. This scorer does not estimate a speedup, compare firmware builds, or change audio scheduling.

Exact cross-refill pre-render cannot generally move the wet or dry critical path earlier: the next normal engine setup consumes live MIDI, physical controls, presets and transport/Motion unavailable before that refill. The optional queued output adds one 11.605 ms half to the event/output relationship and is not equivalent. Input-independent preparation remains eligible but has no measured material bucket. Any architecture candidate must show actual useful work removed or earlier schedulable work on unlike patches with unchanged input timing and full sound.

```sh
python -B -m unittest -v
python -B oracle.py --local /path/to/e484-witness-dir --older /path/to/half348-run.log.gz | cmp - exact-result.json
```

The e484 witness directory contains events.gz, intervals.json and verified.json from the pinned passive capture. The raw logs are archived benchmark inputs, not bundled here. The scorer checks the pinned ELF and four-artifact digests, compressed trace identity against its metadata, and the older trace's raw SHA. Four offline tests passed; the archived trace run reproduced the checked-in JSON byte for byte. No emulator rerun, native implementation, or release pass is claimed.
