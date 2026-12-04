#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
ln -sf /usr/lib/x86_64-linux-gnu/libasound.so.2 "$d/alsa/lib/libasound.so"
mkdir -p "$d/alsa/lib/pkgconfig"
cat > "$d/alsa/lib/pkgconfig/alsa.pc" <<PC
Name: ALSA
Description: System ALSA ABI
Version: 1.2.0
Libs: -L$d/alsa/lib -lasound
Cflags:
PC
export PATH="$d/rust/bin:$PATH" CARGO_HOME="$d/cargo" PKG_CONFIG_PATH="$d/alsa/lib/pkgconfig"
cd "$d/emu"
cargo build --release --locked -p fm1-live
