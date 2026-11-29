# 808 fixed metal square plateau batching

Separate exact target from earlier per-sample integer counting, SRAM relocation,
pan/mix fusion and nonmetal plateau trials. For fixed 4-frame strips where every
oscillator has a whole-step buffer before the next duty/wrap boundary (at least
5× its step remaining), the loop emits four identical bank and cowbell pair frames and
advances all phases in one operation per oscillator. For these strips no
wrap/RNG/periodic drift event can occur. The six original amplitudes are ±2.5;
partial sums and the counted sum are exact binary32 before the original
post-scaling. At any unsupported boundary, drift event, step or pending wrap,
the original path is executed without change. The compact variant reduces
admission cost using the kit's reachable step bound and compares the final
phases instead of maintaining a separate cowbell bitmask.

## Source / fixtures

- Firmware base e00f689dcab38f396dc23325e0f8eef515925489.
- Archive pin e41a5c4e9e8dcf8211b98fc5063b84b5f0b41e19, zero-dropout-matrix.
- Compare exact committed-tiles control: concatenated release-shaped/combined-*.patch,
  mixer/808-prefix-invert.patch, independent/sample-scalar.patch,
  and lfo-worker/lfo-worker.patch. One added patch per candidate.
- committed-tiles/build-repro.sh, DN_START=1, DN_TILE=112, no extra flags.
- Identical Pro seed, Pro controller and positive project #607 in paired
  runs; identical frozen strict emulator and scene. Stock 360 MHz. MIDI
  six-note injection 4400..4415 ms with stock SEQPLAY, Delay and Room enabled.
- Control package SHA256 18ea8cb23d7471ce6235f88b80f6e03bc2d62558c82917272231a5aeca6a3d18 matches
  archive, plus original wet peak, cadence, and exact PCM SHA.
- Both native witness scripts run separately on each result. No hardware or
  flash writes, installer uploads, clock or scene changes.

## Host

Whole-kit oracle standard variant: 23,280 varied blocks and 3,003,501 frames,
all four mono/stereo/partial route buses and full mutable kit state, at each -O0/-O2.
Direct bank differential (check-bank.sh ORIGINAL_C CANDIDATE_C REPO):
4,228,676 random/boundary frames with varied tune, drift intervals,
pending wraps and pair on/off, whole state and both float buses bit exact.
1,498,732 (~35.4%) frames take a guarded jump. Both variants pass at -O0/-O2.

## Native Pro, authored wet

| Variant | Peak µs | Stale before / after sixth note | Late | Completed | XIP free |
|--|--:|--:|--:|--:|--:|
| Exact archive control | 18192 | 3 / 37 | 41 | 345 | 2132 B |
| Square plateau strips | 18265 | 2 / 37 | 40 | 346 | 1460 B |
| Compact plateau admission | 18353 | 2 / 37 | 40 | 346 | 1524 B |

All builds retain 27,464 B above stock 8,192 B pool reserve. The single
strict cadence gain is entirely before the notes arrive, not a fix
for the worst heavy-load part; global peak regresses. Host equivalence
alone does not make a positive native result.
