# Exact-source native and emulator evidence

**PASS:** both models built and completed the finite strict playback capture
from public source `67688064b1dbc02b4ee5652b57cac03038019ede`, tree
`0b795fad516e0611cc09c89fa44c8e3e14b653a4`.

| Measurement | Elite | Pro |
|---|---:|---:|
| Application bytes | 552,644 | 552,636 |
| XIP free | 28 B | 36 B |
| Ordinary RAM | 99,092 / 99,840 B | 99,092 / 99,840 B |
| Pool use | 123,984 / 132,864 B | 123,984 / 132,864 B |
| Pool margin above 8,192 B reserve | 688 B | 688 B |
| XDATA free | 114 B | 114 B |
| FITTAB free | 47 B | 47 B |
| Editor tail | 1,266 / 1,312 B | 1,266 / 1,312 B |
| Strict scene / modeled clock | 24,000 ms / 360 MHz | 24,000 ms / 360 MHz |
| Scored valid DMA refills | 2,005 / 2,005 | 2,005 / 2,005 |
| Peak audio rendering | 9,832 us | 9,833 us |
| Minimum refill margin | 1,779.782 us | 1,778.621 us |
| Firmware late / xruns / guards | 0 / 0 / 0 | 0 / 0 / 0 |
| UI frames started | 691 | 694 |
| Nonzero loaded banks after 6 seconds | 1,550 / 1,550 | 1,550 / 1,550 |

The criteria retain a 10,809 us peak-render limit and at least 512 B pool margin
above the 8,192 B reserve. No threshold, feature profile or memory reservation
was relaxed. Both sets of 11 drum rows triggered, font validation passed, and
source, package, emulator and shared inputs remained unchanged through capture.

## Records

- [Final native receipt](final/native-build.json): exact source, input pins,
  actual compiler/linker commands, memory outcomes and binary hashes.
- [Final composition receipt](final/package-manifest.json): exact new app and
  tail, pinned controller/loader and all preserved non-application regions.
- [Final emulator receipt](final/emulator-results.json): both current captures,
  scoring criteria, counters, timing, artifact hashes and provenance.
- Per-model invocation, result, raw run log, compressed DMA trace and symbols,
  and lossless LCD capture are under `final/emulator/`.
- Compressed source closure, linker maps and complete command traces are under
  `final/`. [The evidence index](retained-evidence.json) gives original and
  retained SHA-256 values; gzip decompression exactly restores the raw bytes.

`initial-fit-failure/` retains the first candidate's 96/88 B XIP overrun.
`local-size-proof/` records the exact-tree local optimization measurement. The
canonical value table saves 128 B in each linker map; final public-SHA builds
were repeated after publication so the embedded source stamp is exact.

## Reproduction and limits

`reproduction/` captures the scripts and setup instructions used in this
workspace. Its original setup README predates execution; the completed status
is the verified result above. Defaults name the recorded workspace inputs.
Reproduction elsewhere needs the same pinned toolchain, SDK, payloads, package
archive, seeds and emulator; their identities are in the receipts and preflight
records. CLI input/output options allow equivalent local locations. The exact
invocations used for this run are in the native and per-model emulator receipts.

The application, tail, ELF, composed validation package, RAM dump and PCM remain
in the original local run directory, identified by hashes in those receipts.
They are not published as installer artifacts. The finite scene is the existing
loaded six-note Synth One/Chicago/drum-kit/BREAK fixture; this evidence does not
claim all-preset coverage, a full product gate, physical keyboard latency, or
hardware testing. No device was flashed and no production release was made.
