# Exact 808 resonator coefficient memoization

Scope: 808 bass drum and each of three independent tom/conga voices. The
unchanged refresh runs every 16 rendered samples, recreating a Bridged-T filter's
three coefficients from sin polynomials and divisions. Add one binary32
frequency key to each tom and frequency/Q keys to the bass drum; the normal
refresh skips those pure computations only if all exact input keys match the
previous refresh for the same voice. Filter history remains live and unmodified.
A trigger always invalidates the previous frequency (zero is below every
legal trigger). Kick fault reset still executes the original reset and
refresh and invalidates the cache. Tom fault reset touches only filter
history, and its next trigger also invalidates the key. Q is invariant in
all tom/conga paths. No sharing mutable voice state or filters.

The kit struct grows just 20 bytes; no new heap or rate/quality/control changes.
All host reference objects are compiled against the same new header so the
existing state can be compared after zeroing only cache keys in the candidate
copy. Host oracle mixes all official forward/metal/public lane paths with
varied parameters and includes 64 long targeted kick/tom/conga decay and
retune/retrigger scenarios. 66,800 blocks, 13,021,805 samples, all four output
buses and all legacy mutable state bytes matched at each -O0/-O2. Synthetic host
cache-hit counts: kick 9,461 / 264,392 refresh requests; toms 189,920 /
688,937. They are not measured rates in the native #518 scene.

Exact archive reproduction against e00f689d with a3a54f70 zero-dropout-matrix,
the series in committed-tiles, prefill+attack, DN_START=1, DN_TILE=256,
COMMIT_TILE + PREFILL_LOWER. This comparator is not the later phase-cache
or guarded S1 source. The matched control package starts 5eddda88; both
runs use the exact same phase-independent Codex #518 project, baked 909FL
BREAK, controller and seed, strict 360 MHz Pro, same six actual USB held
notes on authored wet Synth One. All stages and Delay/Room state proved
with the archive script. No installer/device writes or publish.

| Pro archive #518 | Peak µs | Repeat spans | Repeated PCM frames | IRQ late | Completed halves | XIP free | Pool margin |
|--|--:|--:|--:|--:|--:|--:|--:|
| Untouched prefill+attack | 23783 | 169 | 92160 | 159 | 434 | 2276 B | 27464 B |
| 808 exact frequency/Q memo | 23654 | 171 | 90112 | 167 | 438 | 2244 B | 27444 B |

The control ELF and package reproduce the prior archived hashes; control
native PCM SHA matches the archived c70872 sample capture. Identical
seed/controller/project/emulator digests in both runs, differing package
and whole NOR digest after staging as expected. Neither replay writes NOR.
The candidate lowers peak by 129 µs and emits 2,048 fewer repeated frames
here, but adds eight IRQ late events and still misses by over 12 ms.
Reject rather than transfer incomplete performance gains. No candidate
production shipment, installer promotion, or device writes.
