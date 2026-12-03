# Unlike held Synth One CPU envelope (emulator-only)

An optional diagnostic that executes the exact same pinned Pro guest instructions, but charges fewer modeled CPU instruction ticks only inside three native functions: shape_kind0_correction [02006d70,02006eea), shape_morph [02006eea,020070c6), and voice_run_generic [020070c6,02007d68). Their live RAM aliases require the exact verified s1_hot_delta 0xffc07e80. Both oscillator helpers have only direct calls from the pinned generic voice body. No generic library trig, cache penalties, timer/DMA rate, guard, hardware I/O or guest memory code is accelerated. Configured window 4.35–8.6 s. Nominal generic instruction costs report by CPU and region; amount rounded with per-core/per-region fractional carry and conservatively clipped at one already-paid tick per retired instruction. If a decoded paired op spans two regions, discount neither. Data cache/load miss cost continues through the original bus debit separately.

C0 discount adjusts only normal CPU0 Soc elapsed ticks; C1 discount adjusts only usual Core1Bus spent/budget, so peer instructions are re-budgeted by the normal dual-core scheduler. Exact hardware-like deadlines remain; strict interpreted runner only. Modeling fixed clock and preserving DSP code do not themselves prove audio parity: relative I/O event timing or removal of guard activation can change a failing baseline's captured playback. No metadata or feature of the native delivery build changes.

Host accounting verified red (2 expected failures with a no-op placeholder), green (3/3 after correction), and a mock real bridge (1,000 nominal → 600 per core with 40% applied). Overlay dry-applies to the previous strict preflight emulator. Only a zero-percent A/A and one 40% #657+#900 Pro arm are authorized initially. 20/30 and #867+#900 require coordination.

Scripts: build.sh uses cached no-LTO refs; run.sh pins package, ELF, NOR input hashes and never overwrites existing output; audit_debits.py checks positive body samples on both cores and actual removed/nominal ticks. Preserve exact independent DMA cadence/geometry and score guard/XRUN separately. No native performance, fit, firmware parity, hardware or Nightly inference.

## First authorization: original-phase Pro #657+#900

The zero-percent control is byte-identical to the archived pinned -0-8500 replay in all four raw artifacts, with 12.884 ms peak, 154 XRUN, one guard activation, 306/669 independently failed refills, and the hard load verified. A/A measured eligible generic-body ticks C0 1,938,318,066 and C1 2,158,227,920 (C0 correction helper 23,483,924; C1 morph helper 24,257,608). Zero debit and nonempty region measurements passed. The no-LTO executable was built with default rust-lld from the same cached dependencies using a space-bounded isolated source tree.

The one 40% arm finishes at **11.283 ms, 0 XRUN, 0/669 DMA failures**, with one guard activation still applied at end and 474 µs beyond 10.809 ms. Therefore it is **not release-qualified**, despite no physical-DMA misses in this emulator trace. Actual virtual instruction savings were 40.0000% on all visited regions; all 12 held voices, Room, Delay, both complete kits and BREAK load verified. The independent witness checked exact 671-edge cadence. NOR unchanged. DAC diverges from the dropping A/A after playback timing changes, and no independent same-speed audio reference is claimed. Lower 20/30%, #867+#900, phases and long runs have not been executed. No assumptions of monotonic guard/route behavior.

Details: pct40-debit.txt and pct40.json. Native executable was not modified; no hardware or Git actions.

### Archived evidence and stopping point

The 40% arm is the final artificial run. The built probe rejects 55%; no relink or additional simulation was attempted. Its residual is **474 µs above 10.809 ms plus the separate requirement that the guard not activate or apply**. This is the minimum measured timing gap at the observed worst refill, not a predicted native speedup percentage or an attainability claim.

pct40-raw.tar.gz holds the exact RAM, independent DMA, DAC, NOR and full runtime log. Archive SHA256 92b8b822c7bc9df645048f9c37e193d07a4dacbc81257963b4b6634acfee07b9. Every member was byte-compared after decompression; re-running score_run.py reproduced pct40.json exactly. pct40-full.sha256 pins the raw members, emulator binary and patch; pct40-debit.txt records the exact separate-CPU debit distribution. Hold this lane for a real optimized firmware candidate.
