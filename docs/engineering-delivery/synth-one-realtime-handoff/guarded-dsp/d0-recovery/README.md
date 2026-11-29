# d0 real-time playback recovery checkpoint

Checkpoint date: 2026-11-30 (Asia/Vladivostok).

## What this checkpoint preserves

This checkpoint descends from the user-selected commit
[d0e2d3bca54c8302777eeeaf17a6d7ac9f369607](https://github.com/gobbajogger/DnBOX/commit/d0e2d3bca54c8302777eeeaf17a6d7ac9f369607).

It contains one recovered source patch, a guarded reconstruction utility, and
the recovery instructions below. The patch is stored as a diagnostic asset;
this commit does not apply it to the firmware source or enable its build flag.

- [d9-spec.patch](d9-spec.patch): the compact 909 parameter-table patch. Its
  SHA-256 is exactly
  d0e92f192cac618ffc2c7b8aca62ef6b915f5eba0425a1d4e3c68cb48b5e0483,
  matching the record made before the executor loss.
- [compact909-recover.py](compact909-recover.py): a reconstruction utility
  recovered from retained command history. It verifies input and output hashes,
  refuses unknown source, and does not replace the input file.
- [compact909-provenance.md](compact909-provenance.md): exact source identities,
  checks repeated after recovery, and the limits of the older measurements.

**The complete 45-file compute candidate and the source of the fastest measured
image are not included. Real-time playback is still unqualified.**

## Recovery boundary

The previous executor disconnected during a pending native build. After it
returned, the former working folder was empty and all /tmp/dnbox-d0-* directories
were absent. Independent read-only recovery inspected the surviving workspace,
source receipts, cleanup remnants, and relevant ZIP directory listings. No copy
of the complete candidate, its full patch, the measured ELF, or the native
captures was recovered. One protected lost+found directory was inaccessible;
no relevant artifact was identified there.

The standalone 909 patch was subsequently reconstructed from retained command
history using the source fetched from the exact d0 commit. Its complete bytes
matched the previously recorded patch hash. This recovers that specific patch;
it does not recover any other experiment by implication.

The original 45-file candidate had passed a patch-application check and a
combined Synth One host comparison before the loss. Its Elite link, final
memory fit, relocation checks, and playback replay had not been verified.
Those steps remain pending.

## Current verification of the recovered source

The following checks were repeated on the recovered files:

1. GitHub supplied the 909 source at the pinned d0 commit.
2. The generator reproduced the complete historical patch hash.
3. git apply --check succeeded; applying the patch produced the expected newly
   recorded d0-derived source bytes.
4. Preprocessing selected the legacy control logic with the compact flag unset
   or zero, and the compact table representation with the flag set to one.
5. Unknown or altered inputs, an already patched source, and a source/output
   hardlink were rejected without replacing the input.
6. Bytes outside the affected control metadata and conversion region were
   unchanged.

These are source and preprocessing checks. The normalized legacy preprocessing
comparison is not a proof of identical native code. The recovered d0-derived
candidate has not received a new target build, native DSP comparison, or timing
measurement.

The older isolated 909 study recorded a 342-byte native unit saving and
matching metadata, complete kit state, and four audio buses over 12,416 pot
coordinates and 98,777 rendered frames. Its raw proof files are unavailable
after the reset. That result applies to the earlier measured source and must
not be relabeled as a new validation of this d0-derived tree.

## Last recorded full-playback measurements

The results in this section were observed and recorded before the executor
loss. Their source images and raw captures cannot currently be independently
rechecked from this checkpoint.

| Image | ELF SHA-256 | Peak callback | Failed DMA refill edges |
| --- | --- | ---: | ---: |
| Fastest measured combined image | 90d19ddb38287a4810d96261c86e6f8f8e1eef8809c0547e4df37c08f72b0bcc | 11.634 ms | 3 / 612 |
| Room/stereo/master control | 2de5877173c8b826cfc2b276ab812926697d1973bb41e294f56f4f831816cee6 | 12.143 ms | 4 / 611 |
| Funded speculative 808 prefix | 7449948f888f07c44b5246fb2f3813ab0c1e8c0b15074dc1ff62b7e4cd34c34e | 11.994 ms | 4 / 611 |

These were eight-second Elite diagnostics at 360 MHz, nominal 44.1 kHz stereo, normal
cache timing, and 512-frame DMA halves. The diagnostic load guard was disabled
to expose full work. They do not establish normal-guard operation, sustained
24-second playback, other phases, or Pro qualification.

The recorded DMA half-period is 11.605333 ms. This is the observed model timing;
512 / 44,100 gives 11.609977 ms at exactly 44.1 kHz. The retained engineering target is
at most 10.809 ms and zero incomplete or active-bank-overwrite refill edges.
The fastest recorded image fails both the physical period and the target.

The full arrangement retained six wet Synth One voices with live ARP, all
eleven triggered rows in both kits, Chicago, BREAK, and the authored tails.
The recorded best-image limits were: 1,368 bytes of application flash free,
56,644 / 56,704 bytes of permanent code, 138,712 bytes of optional mirrored
code in the full 158,400-byte global delay ring, and 584 bytes above the
8,192-byte pool reserve. These are historical image measurements, not the
layout of the unbuilt candidate or of this source checkpoint.

## Unbuilt compute candidate: reconstruction inventory

The missing candidate composed the following separately studied ingredients.
Only the compact 909 parameter-table patch is recovered here.

| Ingredient | Intended change | Recovery / validation limit |
| --- | --- | --- |
| Settled, equal stereo 909 path | Avoid duplicate dry-channel arithmetic under a checked equality condition | Missing patch; isolated historical gain about 57–96 microseconds per 512 frames |
| Settled, equal stereo 808 path | Checked equal-input entry, retained pan updates, BODY publication certificate | Missing patch b08ed15ac746b48d3baf551da0c19b15dcc54f7201e105ec5d5ec2a8c97a5bc0; historical scope gain about 62–95 microseconds, with regressions on other shapes |
| Compact 909 metadata | Share immutable descriptors and conversion ranges | Recovered here; diagnostic flag DNBOX_DIAG_D9_COMPACT_SPEC |
| Compact 808 metadata | Intern range/exponent triples and preserve startup defaults | Missing patch; older final-package saving 368 bytes |
| Envelope drive reuse | Reuse existing exact drives only under the original eligibility proof | Missing patch; conditional component projection about 0.10 ms |
| Compact Room V2 | Exact fixed-geometry and signed quantizer implementation | Missing patch; component saving about 0.093 ms, geometry-dependent tradeoff |
| Room stereo compressor / pointer qualification | Use the existing stereo operation after channels diverge | Missing source |
| Master multiply-add | Preserve the strict PI32 two-rounding result | Missing source |
| High-pass cold-code reduction | Reduce an inactive fixture path without changing its supported output | Missing patch; earlier 186-byte saving |
| UI hash relocation | Reuse 480 bytes of proved boot-cleared low SRAM | Missing patch; proposed funding for 384 additional permanent-code bytes |

The speculative next-808 scheduler was deliberately excluded from this
compute-only composition. Component savings are not additive whole-image
results.

The planned permanent window was 57,088 bytes. The planned global delay ring
was still 158,400 bytes at 0x01c15f00 through 0x01c3c9c0; ordinary data would
begin at 0x01c3ca00. Pool and stack boundaries were intended to stay fixed.
The native link was not checked, so none of these plans establishes fit.

## Useful findings to retain

- The dominant remaining peak was computation on core 0, with late Synth One
  help from core 1. Removing all measured XIP stalls alone was insufficient.
- Exact snapshots at callbacks 444, 455, 508, and 601 reproduced PCM, DMA,
  final RAM, and NOR byte for byte. All twelve captured entry/return pairs
  were lost with the temporary workspace.
- Those entries contained no fresh release awaiting its first envelope step.
  The expensive short-boundary cases involved held-note retriggers.
- Earlier admission of those retriggers to the existing folded oscillator
  looked close in dry output, but the wet factory-518 test failed the declared
  error limits: peak error 0.018872976 FS and worst RMS error about -51.24 dBFS,
  versus limits 0.00001 FS and -90 dBFS. Keep it excluded.
- The common/filter-envelope coefficient cache had an insufficient measured
  reuse bound. Compiler-only changes, grouped-edge calls, and compressor ABI
  experiments did not produce a qualified larger saving.
- The original strict qualification runner was identified by SHA-256
  74ea679f3da331ecc06e41134fd6a99d8020d6d89bc1cb34fd1f7a42fcd17427.
  Passive observers were separately verified against PCM, DMA, RAM, and NOR.
  An observer or an ideal-XIP run must not replace the qualification runner.

## Resume procedure

1. Use a separate source branch from the user-selected d0 commit. Preserve
   this checkpoint before reconstructing additional changes.
2. Apply d9-spec.patch with git apply --check followed by git apply. It affects
   only firmware/src/dsp/drum909.c. Enable DNBOX_DIAG_D9_COMPACT_SPEC=1 only in
   an isolated diagnostic build after inspecting the patch.
3. Restore the approved PI32 toolchain, SDK, original inputs, both controller
   templates, and the strict emulator using the repository's fixture guidance.
   Regenerate target and live-ARP layouts for the actual flags.
4. Rebuild and compare metadata, defaults, every pot value, full DSP state,
   dry/send buses, and public API behavior. Recheck actual package size,
   optional closure, permanent code, ordinary SRAM, pool, and stack fit.
5. Recover additional source from a durable exact artifact if one is found.
   Otherwise reconstruct incrementally from public source, making new commits
   and new measurements. Do not assign an old ELF hash or timing to new code.
6. Run complete eight-second normal-cache diagnostics first. Require valid
   run completion and full-workload checks. Then qualify normal load-guard
   behavior with zero activations, 24-second playback, relevant phases, and
   both Elite and Pro.
7. Retain all voices, live ARP, independent Synth One Delay and Room tails,
   all kit rows, Chicago, BREAK, the full delay ring, the 8,192-byte pool reserve
   plus 512-byte margin, the stack reservations, and the 1,024-byte application
   flash reserve used by this continuation.

A separate continuation is publicly preserved on
[lane/sound-realtime-c3f6-resume at 7ce3e1e](https://github.com/gobbajogger/DnBOX/commit/7ce3e1ed03c82cf810db322700d83e2e32fb7ff2).
Its C23 source and C24/C25 records belong to a different lineage. Review them
as possible recovery material; they are not this missing 90d19 composition.

No real-time, release, or device-qualification claim is made by this checkpoint.
