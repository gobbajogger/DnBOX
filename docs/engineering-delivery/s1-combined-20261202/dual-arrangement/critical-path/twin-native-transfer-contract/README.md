# Isolated exact twin-transfer pilot

Run `sh test.sh` (host C11 + AddressSanitizer/UBSan). No dependency on a
firmware checkout, native build, or replay. The initial stub failed the
success assertion; both optimized and sanitized tests pass with the
implementation. These results certify byte handling only, not timing.

The pinned packed-room-frame-noise ABI is 5344 B of runtime, 2100 B of Room
history, and 2152 B of delay history per lane. Nine 32-bit location words
are verified against each lane's backing objects and excluded from equality
and copying. The caller must supply trusted descriptors from live arrays or
correctly sized typed native objects and compile-time assert the layout
against the actual firmware before integrating. A 64-bit host encodes these
32-bit words using the low bits of fixture addresses; bounds and overlap
checks always use the full host address. The helper is not a validator of
arbitrary pointers from an untrusted caller.

Only 1..256 frames are admitted. All ten declared storage ranges are checked
pairwise, with their full extents (even inactive PCM tails), including
within-lane and cross-channel aliases. Copying is limited to 5308 canonical
runtime bytes, full validated effect arenas, and frames*4 bytes per output.
The implementation takes no runtime/FX/PCM snapshot or large scratch.
Object representations are compared as aligned words, not float equality.

The trusted caller must independently establish held/no-pending-events,
non-ARP (including no residual sequencer notes), and exclusive quiescence
from comparison through commit. The flags encode that precondition; they
are not a substitute for device scheduler checks. The synchronous callback
must render only A's admitted storage into A's raw PCM, must not change
either descriptor or B's state, and must not destructively process/mix A
before returning. It must be okay to render B normally after A has run.
No code here alters route, global scratch, event state, IPC or guard.

- INVALID/MISMATCH: A not called and no bytes changed.
- B_FALLBACK: A was attempted, but B was not touched (callback failed or A
  changed the expected backing-pointer topology). Do not re-run A implicitly.
- COPIED: A rendered once; B receives exact state and both raw channels
  before either lane's downstream processing.

Tests cover 1,255,256 frames; every pair's exact and last-word partial
overlap; invalid bounds, alignment, endpoint and descriptor overlaps; all
pointer holes and range edges; state mismatches and untouched sentinels;
mutable A callback with error or changed ownership. Native fit, copied-code
reachability, physical timing, external write-set, fixed-point guard
admission and actual render semantics remain unqualified.
