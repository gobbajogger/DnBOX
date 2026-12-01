# Permanent Synth One render placement experiment

This private candidate starts from exact public source
`a75116c5f96cbd975feb18aff89a18f3b29e4041`. It changes code placement and
entry routing, not DSP expressions, work ordering, controls, voices or buffers.
It includes no waveform or ratio patch. Corrected native compilation, fit,
closure audits and isolated semantic comparison pass. Both matched eight-second
full-arrangement scenes improve by about 2%, but still fail timing, zero-dropout
and full-tail acceptance. See the retained
[results and receipts](../synthone-full-arrangement-recovery-20261201/README.md).

## Change and fallback behavior

`s1c_render` and `split_upper` have explicit `.text.render_permanent.*`
sections. The linker places their 22 additional direct callees before
`_s1_hot_load_end`. Callers use `FM1_RENDER_ENTRY`, including the worker callback
passed to `plat_cpu2_run`. The original XIP bodies remain available: when the
controller boundary is not verified, `s1_hot_delta` is zero. Host macros remain
ordinary function calls.

`silent_eligible`, `silent_advance` and their unique `zero_bytes` helper remain
in the delay-backed code. The two calls from the permanent renderer explicitly
use `FM1_DELAY_ENTRY`. While the lease is live they reach its SRAM copy; after
retirement, or when the lease is disabled, the zero delta selects the original
XIP code. The existing absolute `silent_history` calls remain unchanged.

The linker still reserves the full 158,400-byte global delay ring. RAM, pool,
DMA banks, stack limits and controller boundaries are unchanged. Native
variants require their own closure/fit audit; a successful source edit does not
establish fit for another flag set.

## Source-bound size estimate

Both current baseline ELFs contain 40,376 bytes of permanent code and 95,416
bytes of leased code. The initial 23 newly permanent symbols total 9,806 existing code
bytes after excluding the idle roots. With final four-byte alignment, the
estimate is 50,184 of 51,200 bytes, leaving 1,016 bytes before call-site changes,
LTO and branch relaxation. The baseline pool margin is 688 bytes above its
8,192-byte reserve. These are estimates from the baseline, not candidate fit
results. The full uncut renderer closure would exceed permanent capacity.

The first native candidate, `cf3779714ecda7a7fd1f557e981f5877811877cc`,
linked both models with 50,040 bytes of permanent code, but the complete audit
rejected a newly outlined `split_lfo_active` call from the worker into XIP.
The 100-byte helper is now explicitly permanent, bringing the policy to
24 functions. The failed images were never replayed. Corrected compilation and
complete audits pass on both models with 50140 bytes of permanent code and
86180 bytes of leased code, retaining the complete ring and pool reserve.

The build-generated `x0x.dis` omits the R3 selector and misdecodes some DSP
instructions as control transfers. Use `objdump -d --mcpu=r3` and the
independent static decoder. The baseline investigation verified 7,070 relative
transfers across both copied islands plus the XIP worker on each model.

## Audit policy

The default `audit-layout.py` mode retains the original lease-entry contract.
The candidate requires the explicit `--s1-permanent --source "$source"` mode:

```sh
python3 "$source/docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp/realtime-playback/audit-layout.py" \
  "$elf" "$toolchain/common/bin/objdump" "$decoder" \
  --direct --s1-permanent --source "$source"
python3 "$source/tests/host/s1c_idle_native_audit.py" "$elf" \
  --toolchain "$toolchain" --json "$output/idle-audit.json"
```

That mode requires all 24 named symbols wholly inside permanent code and all
three idle symbols wholly inside the lease. Only `s1c_render` is removed from
the old lease-specific set. Every other lease requirement remains. The full
independently decoded relative-transfer check still requires permanent code
to branch only within permanent code and leased code only within the combined
copied range. The original ring, pool, DMA and guard checks are preserved, and
the permanent 51,200-byte limit is also checked explicitly.

Source checks bind the entry policy to the two lease-aware idle calls and the
permanent renderer/worker entries. They are not a machine-code dataflow proof
of arbitrary register calls. Before measurement, inspect those emitted entry
sequences and verify both lease states, zero-delta XIP fallback, idle/tail
behavior and live parameter/delay changes. Native semantic comparison must
include PCM, state and delay buffers. Strict timing remains a separate gate.

The native preparation driver retains the exact baseline flag-file digest
`033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc`
and records source, compiler, SDK, payload, linker map, package and ELF hashes.
Use dedicated `recovery-placement-elite` / `recovery-placement-pro` profiles;
never reuse a baseline profile or its staged benchmark inputs.
