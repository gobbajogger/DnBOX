#!/bin/bash
set -euo pipefail
work="$(cd "$(dirname "$0")" && pwd)"
source /tmp/dnperf/env
base="$R/twin-preflight-probe-owner/emu"
exe="$R/rust/bin/rustc"
dep="$R/emu/target/release/deps"
export TMPDIR="$work/tmp"
cd "$base"
export CARGO_MANIFEST_DIR="$base/crates/fm1-core"
"$exe" --crate-name fm1_core --edition=2021 "$work/src/crates/fm1-core/src/lib.rs" --crate-type rlib -C opt-level=3 -C embed-bitcode=yes -C metadata=authstresscore --extern fm1_isa="$dep/libfm1_isa-2faa78854614efde.rlib" -L dependency="$dep" -o "$work/bin/libfm1_core.rlib"
export CARGO_MANIFEST_DIR="$base/crates/fm1-soc"
"$exe" --crate-name fm1_soc --edition=2021 "$work/src/crates/fm1-soc/src/lib.rs" --crate-type rlib -C opt-level=3 -C embed-bitcode=yes -C metadata=authstresssoc --extern fm1_core="$work/bin/libfm1_core.rlib" -L dependency="$work/bin" -L dependency="$dep" -o "$work/bin/libfm1_soc.rlib"
export CARGO_MANIFEST_DIR="$base/crates/fm1-live"
export CARGO_PKG_VERSION=0.5.1 FM1_GIT=unknown FM1_GIT_DATE=""
"$exe" --crate-name fm1_live --edition=2021 "$base/crates/fm1-live/src/main.rs" --crate-type bin -C opt-level=3 -C lto=no -C codegen-units=1 -C strip=debuginfo -L dependency="$work/bin" -L dependency="$dep" -L native="$R/alsa/usr/lib/x86_64-linux-gnu" -L native="$R/emu/target/release/build/minifb-6c474ec4570d3eb7/out" --extern fm1_core="$work/bin/libfm1_core.rlib" --extern fm1_soc="$work/bin/libfm1_soc.rlib" --extern fm1_map="$dep/libfm1_map-868d798b5302e930.rlib" --extern minifb="$dep/libminifb-40070ba02298ba16.rlib" --extern cpal="$dep/libcpal-24ef51c9ce5f928f.rlib" --extern midir="$dep/libmidir-cce27b74c477fc6f.rlib" -o "$work/bin/fm1-live"
# Only remove this worker's reproducible intermediates after linking succeeds.
rm -- "$work/bin/libfm1_core.rlib" "$work/bin/libfm1_soc.rlib"
