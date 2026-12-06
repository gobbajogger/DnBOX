# Reproducible accounting of the 20 apparent tag33 regressions

Same-image Pro #867+#900 oscillator optimization: **309 → 167** independent failures in the original 8.5 s windows: 162 recovered physical edges, 20 newly failing physical IDs. Keep every failure in release scoring.

Verification binds the matched callback witness fields back to exact raw DMA and requires the extended fallback trace to reproduce its original epoch and first 668 physical edge records exactly. The ten short writes align to different physical IDs in fallback by musical position, stage sizes and actual lane route (seven are reached only after 8.5 s by fallback). All ten already missed there; shortcut starts final output **210.947–563.109 µs earlier** at the corresponding logical work. The other ten are zero-output continuations following a missed edge. This is a verification of archived results, not a fresh native gain.

The seven sampled state fingerprints differ only at two master-region snapshots in the matched e426/e473 callback. This does not change the deadline conclusion and is not proof of full DSP state or audio equality. It is distinct from the old compact counted oscillator's real new c320 regression. No case in this table qualifies a release.

```sh
python -B -m unittest -v
python -B check.py HARD.json PHYSICAL-STAGES.json LOGICAL-MATCHES.json EXTENDED-FALLBACK-DMA.jsonl.gz SHORTCUT-DMA.jsonl.gz ORIGINAL-FALLBACK-DMA.jsonl.gz | cmp - result.json
```

The exact inputs are archived in that argument order and their SHA-256 hashes are in `result.json`. The four tests cover a valid join, raw DMA tampering, changed musical work and a genuinely slower logical callback. Never substitute matching physical IDs or ignore a stale follow-on in release counts.
