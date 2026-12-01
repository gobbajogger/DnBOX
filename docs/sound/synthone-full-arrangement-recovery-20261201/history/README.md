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

## Incremental cache and worker sources

`recovery-cache-sources.bundle` adds exact worker-only batch `1cb643d`, original
phaser cache `f56bcc6` and compact cache `7eaab7d` source objects. It is 4411
bytes, SHA-256 `e1dccc2cf84b6da11fb0865a088ad170dc2df562a3686210636a557e12b3f221`.
Its prerequisite is phase-floor `271f496`, restored by the first archive.
The corresponding JSON lists source refs and successful verification. It
contains no recursive copy of this documentation or the first bundle.

After restoring the first archive, import this one using the same separate
recovery namespace:

```sh
git bundle verify docs/sound/synthone-full-arrangement-recovery-20261201/history/recovery-cache-sources.bundle
git fetch docs/sound/synthone-full-arrangement-recovery-20261201/history/recovery-cache-sources.bundle 'refs/heads/*:refs/remotes/recovered/*'
```

The worker-only and original cache images failed flash fit. The compact
cache has separate build and native semantic evidence; archive inclusion
does not qualify full-arrangement timing or promote it into retained source.

## Rejected control outline and shared floor

`recovery-controls-floor-sources.bundle` preserves exact source commits
`ed26b8c` and `73555c6`, incrementally over FMAC `e21542a` from the first
archive. Both candidates pass bounded semantic proof and both-model fit,
but regress both measured full-scene peaks and are not retained.

The bundle is 1881 bytes, SHA-256
`21c1d154d72b48d5d8278ab9be11df27dd19dd5589a57ebd0e7222a0ec697cae`.
Its matching JSON records the original refs and successful verification.
Restore it with the same `git bundle verify` and `git fetch` commands above,
substituting this filename. It contains source objects only and does not
recursively include earlier evidence archives.

## Shared control body and rejected batching

Restore `recovery-shared-control-sources.bundle` over FMAC `e21542a` to obtain the initial shared body `b8aa3f1` and guarded revision `65658f6`. The [archive receipt](recovery-shared-control-sources.json) records the original refs. The bundle SHA-256 is `e2b4f5f807bb0ed9271d791859bdbb249dcea9f9a26683eff7c85f6d99d932e9`. Standalone shared-control timing was never measured.

Then restore `recovery-shared-control-batch-source.bundle` over `65658f6c24946fa7a64aa8882e9b87694a348eb2` to reproduce `071b7de448f31a94411625a1d189025d3e3acd35`. Its sole source change is in `firmware/src/dsp/s1c/s1c.c`. This 1696-byte incremental bundle has SHA-256 `560d8600f3036065f7d3ef5582c3150eace380544a61eb37774d99acc49dc2d1`. The combined candidate regressed both measured callback peaks. [Archive verification](recovery-shared-control-batch-source.json)
