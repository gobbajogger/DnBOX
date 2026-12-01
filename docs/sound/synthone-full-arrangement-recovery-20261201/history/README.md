# Exact local source history

`recovery-through-e21542a.bundle` contains the exact local commits used by
the recovered placement, shape, compound, phase-floor and FMAC native builds,
both rejected broader batch builds, and the local integrated checkpoint
through `5a155df`. The accompanying JSON lists every exported ref, the
549588-byte bundle size, its SHA-256, and the successful Git verification.

The public prerequisite is `a75116c5f96cbd975feb18aff89a18f3b29e4041`.
The published recovery branch already has that commit as an ancestor.
From a clone that includes this prerequisite, restore the exact objects into
separate recovery refs without replacing an existing working branch:

```sh
git bundle verify docs/sound/synthone-full-arrangement-recovery-20261201/history/recovery-through-e21542a.bundle
git fetch docs/sound/synthone-full-arrangement-recovery-20261201/history/recovery-through-e21542a.bundle 'refs/heads/*:refs/remotes/recovered/*'
```

These source histories retain successful and rejected experiments. Their
presence is not an endorsement of a failed candidate. Native source/ELF
hashes, test scope and full-scene failures remain in the separate receipts.
The archive excludes the compiler, SDK and generated firmware images.
