# Browser and packaged image checks

Apply browser-installer.patch last, after the two seeded native patches and
installer-path.patch. The CLI phase is unchanged by this patch. Browser code
parses both optional entries, checks their CRCs and exact shared SHA-256, and
requires the new fixed slot layout. Only a verified exported backup and a
byte-for-byte fresh read before entering OTA can authorize the split bank.
An oversized slot, changed sample, missing backup, or generic unattended
resume stops before delivery. The legacy install flow is unchanged.

The browser fixture used both actual 906-entry development packages on the
host, without connecting a device. It accepted correct packages, rejected
damage, blocked direct and unverified resume paths, and simulated first
install admission with backup, sample movement afterward, oversized sample
and unverified backup. Existing nightly prewrite and backup-exact-source
checks passed. The strict NIGHTLY package validator now recognizes only an
exact pair with the matching slot layout; both packages passed it locally.
This does not alter the published website or its approval list.

On both exact packaged app images the 24-second offset-zero test with global
mixer delay send 85 verified all heavy voices, all 11 rows of each drum kit,
live Synth One ARP, Delay and Room, BREAK and Chicago. The independent DMA
and clock witnesses each scored 2,006 refills per model with zero failures.
Elite peaked at 10,042 µs and Pro at 9,978 µs; no active-bank writes, guard
activations, extra queue, or loaded silent blocks. This is one heavy phase
on each board, not the full release matrix. No device update was done.

Outstanding: release version/source and full matrix, reviewed browser
installer deployment, and recovery UX that binds a persisted backup to
the original target after disconnect. The current branch contains patches
and evidence only. No binary, protected regions or live nightly changed.
