# Diagnostic-only native trial — Pro verified, Elite not run

Source overlay is pinned to `/tmp/dnperf/packed-room-frame-noise`, not main,
and the 0.0.31 diagnostic identity of source tag d49d780c. Reference ELF
SHA256: Pro a7af6352fb77f064e83edb283b4e2efb4df67c87b59a97f49e20f867f017a01a;
Elite b425f96eaac59b45a0de213bc6500e930f888eb79b15ab60afc51d89bd172342.
`native-fixed64.patch` changes only generation + compile opt-in + lookup.
Its off mode reproduces both original generated header files byte-for-byte;
its on mode produces the fixed audited headers. `sh verify-patch-host.sh`
compiled the *actual patched Chicago source* in both modes on the host.
All 32,770 coefficient words and cache hits agree; ASan and UBSan pass.

`bash native-trial.sh plan pro` prints the build command without executing.
Only after parent authorization use
`DNBOX_CHICAGO_NATIVE_APPROVED=1 bash native-trial.sh build pro`, then
run and record Pro controls before allocating Elite. The script overlays
sources via symlinks but copies the three patched files, disables shared
generation cache writes, keeps candidate build output separate, and
verifies pinned profiles and source identity. The flag and emitted header
must never separate. The script requires 30 MiB free; one completed model
tree is ~7.5 MiB; staging plus two witness captures is ~10.6 MiB more.
Allow transient build/compiler/log headroom. Retaining two models and all
captures needs ~36 MiB before transient overhead. Do not clean other's
artifacts to make room.

## Map assertions

Use native nm and audit-layout.py --nightly-direct with the retained
independent `emu/target/release/fm1-emu` decoder. Relative branches of
both copied islands must remain closed. Confirm linked tables are 3745
and 13739 B, decoder remains in existing delay-backed placement,
permanent code does not grow beyond 51,200 B, the 158,400-B delay ring
stays intact, 8,192-B DMA banks and no software queue are intact, 8,192-B
pool reserve and no less than old 688-B pool margin, and XDATA/FITTAB/
FDATA placement/capacity and stack boundaries are unchanged. Compare
native Elite/Pro headroom with old 76/84 B, respectively; require positive
flash gain on both, no new memory failures, and proof from the actual
link rather than subtracting the gross 993 B on paper.

## Matched held controls per board

Candidate case generation must read, not modify, retained project and
factory files. The canonical stage commands, with an already built
candidate, are:

```sh
source /tmp/dnperf/env
cfg=chicagofixed64diag
model=pro # repeat separately for elite
PYTHONDONTWRITEBYTECODE=1 python3 -B "$R/stage-room8-owner.py" stage "$cfg" "$model" p827-chi p627-chi
# Reuse wet stager via an owned copy in a separate dir under $R; symlink its
# two exact input object files read-only. This writes only the owned dir.
# The stager expects its parent to contain the candidate dry case.
o="$R/chicagofixed64diag-wet-owner"
mkdir -p "$o"
cp "$R/p627-wet-fixture-owner/stage.py" "$o/"
for payload in p627-wet-chi.objects factory.objects; do
  test -e "$o/$payload" || ln -s "$R/p627-wet-fixture-owner/$payload" "$o/$payload"
done
PYTHONDONTWRITEBYTECODE=1 python3 -B "$o/stage.py" "$cfg" "$model"
ln -s "$o/$cfg-$model-p627-wet-chi" "$R/$cfg-$model-p627-wet-chi"
REPLAY_VARIANT=fixed64-diagnostic bash "$R/witness-mixed-observer.sh" "$cfg" "$model" p627-wet-chi 8500 0
REPLAY_VARIANT=fixed64-diagnostic bash "$R/witness-mixed-observer.sh" "$cfg" "$model" p827-chi 8500 0
```

Use exact same phase 0, 8.5 s strict 360 MHz, six channel-2 notes and no
channel-3 direct notes. No modified scheduling/guard, no audio normalization,
no shifted/resampled comparisons. #627 wet uses the exact retained edit:
Delay on, mix .755, time .166667, feedback .5455; Room on/mix .775 and
mixer send 85. Its control is
`packed-room-frame-noise-$model-p627-wet-chi/noise-wet627-0-8500`.
#827 uses native preset's existing wet Delay/Room, mix
.0551219098/.1311221421; historical exact controls are
`packed-room-frame-noise-$model-p827-chi/noiselfo-0-8500` with peaks
10,141 µs Pro and 10,152 µs Elite, identical DAC, no guard/no XRUN,
and independent 671 good of 671. The #827 active-load roots and both
wet settings are independently recorded in bank-held-pilot-owner receipts.

For each retain cand/stock ELF and SHA, package and NOR source SHA, stage
object payload SHA and bounds, DMA witness/DAC hash, max µs/counters
plus active-load proof with both drums 11 played, five BREAKs and audible
BREAK, six notes, Chicago and both effects active. Candidate NOR must
remain unchanged during playback; independent DMA scorer, not emulator
exit, determines failures. Compare raw DAC, timing and guard to exact
matched stock case. #627 is a parity/regression control even if its stock
guard fired; do not treat unchanged guard activity as a release pass.
If evidence differs, capture coefficient-lookup counts/cycles around
preset/parameter transitions to disambiguate cold XIP placement effects
from actual table kernel work. No native timing claim until measured.

## Pro outcome

Byte-identical opt-out reference reconstructed. Opt-in app flash free 84→1,044 B (+960 net); permanent 51,188 B and 688 B pool margin unchanged, 40 B larger delay-backed code lease, unchanged delay ring and no added audio queue. 6,994 independently decoded relative transfers. 32,770 host coefficient outputs exactly match.

Pro #627 wet + Chicago peaked 10.829→10.835 ms, guard 1 both; #827 + Chicago peaked 10.141→10.150 ms, guard 0 both. Both matches have raw DAC equality and zero XRUN/failed DMA of 671. A fit donor, not speed improvement. Elite and full integration are not verified; not enabled by default. See pro-native-receipt.json.
