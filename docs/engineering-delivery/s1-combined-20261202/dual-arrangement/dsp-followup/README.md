# Attribute the #657/#900 peak and freeze the release cases

The [paired test](../pair-657-900/) yields the same worst Pro callback
in both orders, independent DMA edge 546 near 7.046 s. This follow-up
uses a separate TPROF run from 7034 to 7049 ms, after the same held
notes and transport; no profiling mode is used for timing acceptance.
The runner, preset pack, flags and ELF hashes are pinned.

In this window, `osc_pair` is 9.82–10.93% and the generic voice is
15.68–17.51% of each core's samples. The generic kernel's internal
filter/output work follows #657 (3.81% on core 0 when A, 3.34% on
core 1 when B), versus 1.41–1.71% for #900. FM accounts for 3.00–3.23%
on each core. These shares identify work; they are not recoverable
wall time or guaranteed critical-path savings. The profile window
also includes both drum kits and the global FX.

To label only the generic voice instructions, build an ELF with
`-g` on s1c/s1u using line-settings.json. Its overall layout differs
from the timed image; do not use it to relabel arbitrary PCs. The
included check proved 710 identical instruction offsets for this
function; the only nine differing encodings are relocated calls to
the same address/symbol. Map just this function to its sibling's
DWARF with the verified +0x14 shift and use the original timed PCs.
Unattributed instructions remain labeled as such.

## Three narrowed paths

- **Room stability:** captured unprofiled 7045 ms and separate 7110 ms
  Pro RAM snapshots in both orders. All 46 smoothed controls were already
  at bitwise fixed points. #657 has Room LFO off and already meets
  the existing stability gate. #900 uses its authored Room LFO and still
  fails the LFO-free gate. Narrowing the stable parameter list does not
  admit more work in these states. No optimization was applied.
- **Kind-0 pair dispatch:** native #657 showed kind 0 on both oscillators
  at the 7045 ms snapshot in both slots; #900 uses kinds 1 and 2. Tested
  a specialized two-oscillator call using the same wave, phase advance,
  edge correction and output ordering. All 906 host renders and 13
  directed edits match. Pro peaks **worsen 13.576 → 13.732 ms and
  14.013 → 14.156 ms** with unchanged 176 firmware XRUNs and 352/669
  failed DMA edges per order. It uses 336 additional copied bytes.
  Reject this duplicated dispatch; it is a reproducible negative result.
- **Solitude 808 coefficient shortcut:** independently compared all
  50,172,663 binary32 sine inputs admitted under the small-BP rule,
  zero differences with separate rounded multiply/add. The flag
  `-DDNBOX_DIAG_D8_SMALL_BP=1` fits with 828/836 B XIP free on
  Elite/Pro, and retains the 688 B pool margin. Full readback passes;
  unchanged peak-class behavior, guard and one firmware XRUN each.
  DMA edge 621 still misses on both, two bad edges per model.
  Peak 11.704/11.696 → 11.687/11.715 ms, so do not take the flag.
  The guarded Pro whole-capture hash is not bit-identical and is
  not a separate sound-parity claim.

To replicate, first recreate the held-attack stack with
`../solitude-residual/rebuild-candidate.sh`. Probe the pair with
`../pair-657-900/` and the existing profile script. For kind-0
apply the included patch to a separate held-attack tree and add
`-DDNBOX_DIAG_S1_PAIR_KIND0=1`. For 808 use the flag only and retain
the original #627 fixture. These are opt-in comparisons, no builds
published and no firmware defaults changed.

## Gate, not a release claim

See [release-matrix](release-matrix/): 144 currently identified board/local
scene rows, including the previously untested Elite rows for the same
54 shortlisted presets. The receipt audit refuses omissions, duplicates,
mixed build identities, insufficient independent coverage and any
deadline, guard or dropout failure. No joined candidate passed it here.
