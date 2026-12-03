# Native neutral-compressor admission: three pinned Pro callbacks

This is a passive witness on the unchanged packed native Pro image, not an
optimized firmware or release. Monitors read emulator registers and fixed
guest RAM only. Virtual NOR and full raw DAC, DMA and final RAM match each
retained observer-off trace byte-for-byte. Observer source and reducer are
attached; the raw-evidence hashes in the parity files identify those outputs.

| Callback | Different preset setup | Actual guarded admissions | Paired output / invariant |
| --- | --- | ---: | --- |
| e510 | #656/#627, actual dense kit bursts | 3072 / 3072 | 3072 / 3072 |
| e484 | #656/#627, thinner held mix | 3072 / 3072 | 3072 / 3072 |
| e361 | reversed unlike workload | 3072 / 3072 | 3072 / 3072 |

Each row contains 512 stereo calls per each of three stages per core: Main,
Room-in and Room-out. All use zero effective reduction/detector coefficients,
unity gain and canonical reduction state at the actual callsites; observed
audio inputs are finite normals or zero. Each original output bit pattern and
tested state invariant agrees with pass-through projection. The reducer checks
the exact detector word, unity gain and zero reduction; it checks retained
over-threshold state on non-refresh calls only. It intentionally does NOT
prove reconstructing the over-threshold calculation on refresh.

To pursue a diagnostic first change, project only Main and Room-out to avoid
Room-in twin mirroring. For these stages preserve the final detector and last
original refresh result, original phase/tail and wet/dry gains, use the
existing path on non-neutral/stale state or small spans, and materialize
state before any unsupported input or control transition. Keep original
floating behavior for subnormal, signed-zero and NaN cases. Treat the roughly
355 µs/core in the three pair helpers together as gross cost, not demonstrated
savings, and reserve a separate all-906 plus directed transition differential
and native A/B. Dense finish_room_span was actually observed three times on
each core in the prior same-image profile, so repeated 1-frame entry does
not explain this particular callback.

The attached supplemental balance rows show that the previously proposed
muted oscillator does not admit any of 3,072 samples per core in either the
thinner or reverse callback, corroborating the same outcome in the dense
callback. This disqualifies it as the solution for these worst windows,
regardless of total omissions elsewhere in the preset or replay. No claim
about a new released build.
