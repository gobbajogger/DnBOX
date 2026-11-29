#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Recover the pinned emulator source. The earlier binary is not required to
# compare equivalent runs, but any different executable must be calibrated.
set -eu
if [ "$#" -ne 1 ]; then
    echo "Usage: $0 new-emulator-source-directory" >&2
    exit 2
fi
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
dest=$1
mkdir -- "$dest"
git -C "$dest" init --quiet
git -C "$dest" fetch --no-tags --depth=1 \
    https://github.com/gobbajogger/DnBOX.git refs/pull/892/head
expected=ba83317aa55cbcdb2830c5da97d5f64b763499e2
actual=$(git -C "$dest" rev-parse FETCH_HEAD)
if [ "$actual" != "$expected" ]; then
    printf 'Expected emulator %s, got %s\n' "$expected" "$actual" >&2
    exit 1
fi
git -C "$dest" checkout --quiet --detach "$actual"
git -C "$dest" apply "$here/../../../fixture/emulator-dma-witness.patch"
git -C "$dest" apply "$here/../../service-observer.patch"
