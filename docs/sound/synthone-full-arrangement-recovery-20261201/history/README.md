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
