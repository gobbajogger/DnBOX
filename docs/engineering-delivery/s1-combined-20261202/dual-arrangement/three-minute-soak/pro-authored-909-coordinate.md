# Pro authored #35/#38: 909 coordinate candidate A/B

Same one-minute MIDI tape, project, arrangement, wet paths, and evaluator as the [authored baseline](pro-35-38-authored-one-minute.md). This tests the isolated coordinate candidate previously measured on #867/#900. Both captures independently score the full DMA trace; both contain 5,170 active refill deadlines.

| Measure | Baseline | Coordinate |
|---|---:|---:|
| Peak | 12.525 ms | 12.503 ms |
| Audio refills missed | 1,040 | 1,025 |
| Firmware XRUNs | 523 | 518 |
| Guard events | 1 | 1 |
| Four 15 s windows | 272 / 276 / 256 / 236 | 234 / 272 / 236 / 283 |

**Not accepted.** Overall missed refills decreased by 15, but the last window worsened by 47 misses. The DMA arm is 1.8 µs earlier in the candidate; compare the fixed time windows, not individual physical edges. Whole-run PCM digests differ, so this is not a native audio equivalence claim. It is not a general playback improvement or a real-time pass.

The replay scored the complete trace and saved RAM/DMA artifacts before the wrapper's final `unlink()` of an anonymous descriptor reported EPERM. The emulator's exit-only NOR persistence also reported ENOENT on that descriptor; the wrapper had already verified unchanged in-memory NOR and zero guest writes. Those two host cleanup/save errors are not firmware failures. No hardware was touched.

## Next target: envelope release

An exact native branch census of the original steady-playback callbacks shows **2,560 stable release-envelope invocations on Core 0 in each**. In the late callback Core 0 additionally has 307 held and one fallback invocation; Core 1 has 307 held and one fallback. On Core 1 all 307 held calls enter the filter-attack branch, but none crosses its threshold. Thus the large repeated envelope work in this fixture is stable release on Core 0, not expensive attack-to-decay pole recomputation. Probe a span cache that preserves rounded release arithmetic, both canonical envelope states, and untouched fallback for moving controls. Keep the 909 candidate separate.

- Identical tape SHA-256: `76ad23e7a61bf438c0e39b177d47b533e961270308f8a65023850b928bf1b2be`
- Candidate report: `6f1c627f72d242ca6c09ef237febfc3471ad9268af4a89305bbc167fb4eba98f`
- Candidate DMA trace: `0c12169cb01b4b8c0fd4068e80c7dfc1f62c9cfff95454eb61075849b61ed1ce`
- Candidate terminal RAM: `31eafc5c9422579e00907f45e2b507aba3c5d15c6da900677e89a3a1df13d435`
- Clean/late branch census reports: `00fed8b7dc67387d4d492ada1be7ff97f573e5b8c015eec7a2a3cfbd00bf653e` / `579f17fc30a03e09a518d6c8a50e177e3f7e8e5f6bb00ea7b67d856505ad93e3`
