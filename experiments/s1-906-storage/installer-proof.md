# CLI installer path for the split bank (not released)

Apply `installer-path.patch` after `seeded-native.patch` and
`relocation-closure.patch`. Keep the `DNBOX_DIAG_S1_906_SPLIT=1` build
flag and explicitly set `DNBOX_LOCAL_S1_906_PACK` to the authenticated
local file. No private pack, package, controller, or sample bytes are
committed. The normal build continues to omit the legacy and split banks.

A package has both mandatory extents, types 104 and 105, and the exact
64/52/32 KiB slot map. The CLI refuses a mismatched pair, unknown map,
invalid digest, or bypass of a verified same-session backup. It refuses
to relocate or truncate an oversized active slot. The native loader
checks both active and recovery sample headers before any erase, preflights
both package CRCs, and writes only the two bank extents. It leaves its
existing durable update record in place if any bank-sector write fails.
After a successful install the app validates the CRC across both extents,
and the CLI checks the reported pack header. This prototype does not yet
support CLI resume from a different process using an archived backup.

Both native packages linked: Elite 1,036 B / Pro 1,044 B of XIP free; both
688 B over the 8 KiB pool reserve. No extra queue. Both passed the
independent copied-code audit on 7,059 relative transfers. The CLI package
test passed for both models, including corrupt-bank and missing backup
refusal. The fake-NOR loader installed each model's package and recovered
an injected partial page program in each of the 21 bank sectors (42
interruptions across the two models). It refused a corrupt extent,
missing extents, and oversized live or recovery headers before the first
erase. All five BREAK sample bytes and calibration regions stayed intact
in these simulations. No physical keyboard writes.

This path is not admitted by the nightly package validator or browser
installer. Do not bypass those gates or use an old installer. A fully
loaded playback run on the exact new app build and full release checks
are required before publishing.
