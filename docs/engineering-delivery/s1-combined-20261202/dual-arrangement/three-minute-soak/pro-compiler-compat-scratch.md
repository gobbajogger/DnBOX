# Pro LLVM compatibility experiment

This follows the original [compiler preflight](pro-compiler-llvm-23-1-6-2-preflight.md).
Apply [the source experiment](pro-compiler-compat-scratch.patch) only in an isolated
worktree. Neither the supported compiler nor the safety scripts were changed.

- Pinned source e50ceae7a118fe44b743a7ff13dcf8cf2efed236, AC79 V1.2.14 and identical
  loader, existing BLE controller and playback inputs within each comparison.
- Expressing the bus-guard mask and compressor math with explicit intermediates
  passed host equivalence checks and the unchanged ROM guard. After two copied-code
  placement annotations, matched Pro binaries were 550,856 B (JieLi) and 543,580 B
  (LLVM 23.1.6-2): 7,276 B saved, not a speed measurement.
- The control exercised the heavy arrangement. LLVM still reset at ~4.888 s guest
  time and yielded no comparable playback. The independent PI32 layout decoder
  could not decode bytes 19 27 in osc_pair at 0x02005aac. That is a lead, not proof
  of the reset's cause. Do not relax the decoder, ROM check or playback gates.
