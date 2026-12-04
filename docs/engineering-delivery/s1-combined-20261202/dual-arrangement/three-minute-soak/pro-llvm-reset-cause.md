# Pro LLVM boot failure: a relative call from copied code

Same DnBOX source e50ceae7a118fe44b743a7ff13dcf8cf2efed236 with the tracked
[scratch compatibility patch](pro-compiler-compat-scratch.patch), Pro
nightly-direct settings, AC79 V1.2.14, identical late-published Pro OTA loader
(720852f674d93ad2c729a7996253b71932691d5b0611139af50c9d1fbdcdaaa4), controller
(a334208b51f62bc7231ebb76a6de0dfa260033d7f7316e5b92053c540bc1d984), and #867/#900
five-BREAK/dual-kit project journal
(880582f08656213fd65cb9140b98e8cbc9f07b1dade947449d619e1dbb336e93).
Used the strict public emulator d4afcda318d3e66decfc51bf6e24b2272f6bc86b with
the repository's DMA witness, identical timing/tape for both builds, cold virtual
NOR, and FM1_RESET_TRACE=1. No physical flash operations; emulator NOR reports
zero erases/programs. The short probe diagnoses boot, not release performance.

| Build | App | Copied-code audit | Guest result by 5,500 ms |
|---|---:|---|---|
| JieLi 20260730.1 | 550,860 B | 6,997 relative transfers independently verified | 412 witnessed DMA flips, nonzero PCM, no crash record |
| LLVM 23.1.6-2 | 543,588 B | Linear sweep rejects inline table data in osc_pair | DMA disarm before the first flip, reset at 4,887 ms, retained C0 vector 1 / DBG=0x1000 |
| LLVM with jump-table lowering off, diagnostic only | 544,404 B | Real branch outside copied code; first d9_env_exp → fm_log2f | No playback claim |
| LLVM with only the two debug lock helpers inlined, diagnostic only | 543,708 B | Not promoted | Earlier fault bypassed, emulator halts at 0x01C420DC on data bytes |

ROM guard and all build checks stayed enabled for all four links. The exact
LLVM base ELF SHA-256 is
2de620d25c0b4390001ccf7700d4e6ee22095b671ede0193b84687c429d95f0b.
At 0x02005AA4 the code bounds the index to 0–3; `tbb [r0]` at 0x02005AA8
branches through `02 2f 19 27` into valid instruction starts
0x02005AAE/0x02005B08/0x02005ADC/0x02005AF8 in osc_pair.
The flagged 19 27 is data, not an executed instruction. There is a second such
table at 0x02005B8C. The jump-table-free diagnostic exposes 304 relative
transfers that fail the current copied-region rule; disabling tables alone
does not make this compiler usable.

The real failure is visible in the retained crash record, not just an audit:
RETS=0x01C11674, PC=0x01C191C8. Mapping RETS back from the SRAM copy to flash
gives 0x020097F4. The previous instruction in fm1_timer5_body at 0x020097F0
is a relative call to the flash-only fm1__dbg_unlock at 0x02011346. Executing
the same call from SRAM applies the copy delta to its target and jumps outside
the copied code. The reported PC is two bytes into that invalid mapped target.
Making both guard helpers always_inline changes placement only, preserves the
actual guard writes, and changes the fault. It is not a complete fix.

Next: make copied-code relocations valid as a class, rather than patching one
callee at a time. Test local relative calls, legal cross-region calls, load vs
run addresses and region bounds; retain the independent branch audit and the ROM
guard. Then run a matched no-play boot and exact heavy playback on both targets
before claiming a timing result. Keep JieLi as default.
