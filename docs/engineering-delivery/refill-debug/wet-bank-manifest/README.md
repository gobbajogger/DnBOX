# All-preset native replay plan (not results)

This plan covers all 906 catalog IDs without using every pair permutation. The production pack decoder reads each 144-write ordered payload. SHA-256 deduplicates exact parameter payloads for pairing, not catalog entries: aliases keep their IDs and get their own runs. Historical host costs only prioritize the queue. They do not prove a hardware timing result or guarantee that a proposed pair is heaviest.

453 unlike pairs × both Bass orders × Pro/Elite = 1,812 discovery replays per profile. A shard caps guest execution at seven × 8.5 seconds (59.5 seconds, wall time tracked separately). Every generated row is initially `not_run`. The included `pairs.csv` is the compact pair order. Generate either profile explicitly from the pinned pack, rank file and firmware's own pack decoder:

```sh
cc -O2 -shared -fPIC firmware/src/dsp/s1pack/s1pack.c -o /tmp/s1pack-reader.so
python -B make_manifest.py /path/to/s1-906.pack /tmp/s1pack-reader.so /path/to/host-ftz-median.csv --profile stress
python -B -m unittest -v
```

- **Stress profile:** set six-voice polyphony and active Delay/Room through production project controls. A row is valid only if the trace witnesses six sounding, distinct roots on each lane, actual wet signal/returns, both drum kits and audible BREAK activity before any guard effect. Invalid or incomplete rows never count as coverage.
- **Authored profile:** preserve each factory preset's own mono/poly, arp and wet/dry behavior. Verify actual notes/render paths rather than forcing or assuming six voices. Authored and synthetic poly/wet rows never substitute for each other.
- **Results for each valid replay:** bind exact build, pack, controller, project, tape and clock; record peak, firmware late refills, guard and independent DMA failures separately. Discovery plans are not the sustained one-minute release suite. Promote measured heavy outliers to extended held, authored, release, retrigger and control-transition cases in both orders. Release requires ≤10.809 ms, zero audible dropouts, zero guard, firmware XRUNs and independently witnessed missed refills. No quality, tails or latency concessions.
