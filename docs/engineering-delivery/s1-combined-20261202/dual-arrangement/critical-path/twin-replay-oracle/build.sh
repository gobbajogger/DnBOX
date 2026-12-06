#!/bin/bash
set -eu
w=$(cd "$(dirname "$0")" && pwd); cd "$w"
base=/tmp/dnperf/twin-preflight-probe-owner/emu
d=/tmp/dnperf/emu/target/release/deps
export PATH=/tmp/dnperf/rust/bin:$PATH
export CARGO_PKG_VERSION=0.5.1
export FM1_GIT=twin-oracle FM1_GIT_DATE=2026-12-02 CARGO_MANIFEST_DIR="$base/crates/fm1-live"
for c in core soc; do 
  mkdir -p "$c"
  for f in "$base"/crates/fm1-"$c"/src/*; do
    [[ $(basename "$f") == lib.rs ]] || ln -sfn "$f" "$c/"
  done
done
python3 prepare.py "$base"
rustc --crate-name fm1_core --crate-type rlib --edition=2021 -C opt-level=3 -C embed-bitcode=yes -C metadata=twin_replay -L dependency="$d" --extern fm1_isa="$(echo "$d"/libfm1_isa-*.rlib)" core/lib.rs -o libfm1_core.rlib
rustc --crate-name fm1_soc --crate-type rlib --edition=2021 -C opt-level=3 -C embed-bitcode=yes -C metadata=twin_replay -L dependency="$d" -L dependency="$w" --extern fm1_core="$w/libfm1_core.rlib" soc/lib.rs -o libfm1_soc.rlib
rustc -L native=/tmp/dnperf/alsa/usr/lib/x86_64-linux-gnu --crate-name fm1_live --edition=2021 -C opt-level=z -C lto=thin -C panic=abort -C strip=symbols -C debuginfo=0  -L dependency="$d" -L dependency="$w" -L native=/tmp/dnperf/emu/target/release/build/minifb-6c474ec4570d3eb7/out --extern fm1_core="$w/libfm1_core.rlib" --extern fm1_soc="$w/libfm1_soc.rlib" $(for n in cpal midir minifb fm1_map; do echo --extern "$n=$(echo "$d"/lib"$n"-*.rlib)"; done) "$base/crates/fm1-live/src/main.rs" -o fm1-live
