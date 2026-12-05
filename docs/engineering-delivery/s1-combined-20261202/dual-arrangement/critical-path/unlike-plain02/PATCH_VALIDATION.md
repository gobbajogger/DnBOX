## Opt-in firmware source diff and whole-bank host comparator

- plain02.patch applies to the active exact base s1c.c verified by source
  SHA256 df769fb8fcfa29dffc1331cdf3e6d553966a3ad6c507fc54d0c61b4fbbfb236a.
  make_plain02_patch.py regenerates it without changing the base.
- Flag DNBOX_DIAG_S1_PLAIN02=1, off by default, checks requisite packed
  morph/grouped/frame-noise flags. A post-smoother grouped-frame check admits
  the two valid packed plain tags 0 and 4 only with BLE off and positive
  ordered fractions at most one. The cached boolean takes a single extra
  same-island leaf in eligible scalar generic slots. It does not duplicate
  the whole kernel. A per-slot Boolean check still exists, so this patch is
  not the earlier suggested indirect-call variant. Keep no route masks.
- Everything else, including prepared and worker paths, executes stock
  waveform branches, phase maintenance, clocks, ARP, filters, and DSP.
  The additional test and optional direct leaf can nevertheless affect
  register allocation/on-chip placement/timing even for unadmitted lanes.
- bash run_plain02_bank.sh compiles full host S1 render baseline and candidate
  with same reduced host flags; source overlay and executable are removed on
  exit. Stream hashes cover comparator PCM, normalized voice state, RNG and
  LFO across all 906 pack programs and 13 directed live-edit programs.
  It asserts nonzero specialized terms; explicit 1-index catalog logs record
  #867 hits and that #657/#900 do not qualify. The existing inherited harness
  injects observed native #867 smoothed I1/I2 after block 6 to ensure the
  short host block reaches the exact profile; this does not establish
  natural native hit counts or concurrent ARP behavior.
- For native A/B: once enough room exists, use the same packed flags and
  compiler, same board, exact source and constant timing/quality settings,
  differing only in the switch/patch. No comparison against an unmatched
  donor or existing failing DAC as a sound reference. First verify app/POOL/
  RAMHOT safety, counted same-island calls and actual native patch engagement
  (passive symbolic PC counts inside leaf tied to lane ID from call context).
  Pin fixture hash, 360 MHz geometry, ordered input/normal guard, witness
  bytes, and compare per-span deadline and 8.5 s/24 s independent counts.
  Already stored latest baseline traces are not evidence for any new build.
