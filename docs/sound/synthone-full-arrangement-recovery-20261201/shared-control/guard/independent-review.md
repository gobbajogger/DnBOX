# Follow-up review of shared control placement

**Source finding closed. GO for native qualification of frozen source 682c09fa.** The single S1C_SHARED_CONTROLS condition guards the declaration at s1c.c:601, prepared call at 771 and generic call at 871. On PI32 it requires OUTLINE_KR, STEADY_VOICE, SETUP_SRAM, INLINE_DISPATCH and absence of GENERIC_XIP. Defining GENERIC_XIP as zero also excludes the helper, matching the section-placement macro.

When excluded, the prepared wrapper calls the original inline controls with (prepared=1, mono=0, ft=0), then runs the original late-fold and KR16 postlude. Generic voices retain their previous countdown gate, captured mono/filter arguments and inline control implementation. No shared direct call survives an excluded native configuration.

Selection receipt 6b96998f records 96 extracted declaration/call rows, including 47 excluded native rows, and identical full normalized preprocessing for the default native-define and host configurations compared with the previously host-tested shared source. This qualifies the conditional source selection. Final linked closure, image savings, combined stack, target PCM/state and stock-clock full-arrangement results require native evidence for the frozen build. The review ran no compiler, tests or guest.
