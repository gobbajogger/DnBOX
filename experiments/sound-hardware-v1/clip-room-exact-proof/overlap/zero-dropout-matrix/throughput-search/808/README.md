# 808 whole-kit kernel loop experiments

Pinned parent full-sine diagnostic on the Pro strict emulator, 360 MHz.
Six actual Synth One part B held notes, 808 and 909 sequencers, original
pinned replay/fixtures. Baseline 15,430 µs peak, 49 stale repeated spans /
341 completed halves. Requirement 10,809 µs plus zero stale spans.

Variants alter only the composed drum808.c, starting independently:

- plateau.patch: on settled nonmetal pans/chokes with spans 33..256,
  process nonmetal voice strips for all frames at once while retaining
  the original per-32-frame meter/window behavior. Metal is still the
  existing chunked bank, envelope and mixer. No changed sample order
  within a frame; active/end bits, optional drive/send, lane ownership,
  nonstationary pan/choke, small spans and mono covered by oracle.
- mix-fuse.patch: one memory walk for a settled dry shaped-bypass lane
  and UI meter. Same gain/binary32 operation order; identical left/right
  gain bits allow sharing the multiplication, never equating opposite
  signed zero. Other lanes use the entire original mix + meter path.
- active.patch: once per render, build a bitset of active requested
  lanes and deduplicate/nonstationary pan addresses. Traverse only
  active bits per chunk; recompute eligibility only after rendering
  that lane and retire it when appropriate. Unowned hats can still
  make the metal bus advance in the same chunks as baseline; untouched
  pan bits and settled signed plus zero preserved.

Host oracle (`bash check.sh /path/to/composed-unchanged-source PATCH`):
at each of -O0 and -O2, 23,280 varied blocks and 3,003,501 mono/stereo
frames, four binary32 buses and 3,628 bytes of complete mutable state.
Signed-zero and nonzero bus seeds, random non-monotonic pan, selective
routes and ownership (including metal subsets), masks, triggers,
tail/off/retrigger tested.

Cross-voice envelope reuse is not a safe general optimization: each
voice owns independently triggered amplitude, decay, noise and either
linear or exponential recurrence. The active-mask variant caches only
whether a lane can run, not another voice's envelope state.

| Variant | Peak µs | Stale spans | Completed halves | XIP free |
|---|---:|---:|---:|---:|
| Baseline | 15430 | 49 | 341 | 4372 B |
| Long nonmetal plateau | 15472 | 49 | 341 | 3732 B |
| Dry mix and meter fusion | 15734 | 49 | 341 | 3956 B |
| Active-lane and pan mask | 15463 | 49 | 341 | 4100 B |

All links retain 27,392 B above the 8,192 B audio-pool reserve. No
positive result for any of the three variants; only the bit-identical host
claims, not hardware parity, were verified. No working production branch
was changed; the output artifacts are diagnostic.
