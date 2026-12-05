#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
s=e54b8f647f8afb187b9e5774686dca3f9ba10f8d
e=d4afcda318d3e66decfc51bf6e24b2272f6bc86b
pub=147d2cd56f21b811bc961b8eb079a20ea7841614
pkg=4d4b567a01a190a3fcdc8fe922fc52180477b213c68154ea720a86ecef711345
(
 curl -fLSs --retry 2 --max-time 150 "https://codeload.github.com/gobbajogger/DnBOX/tar.gz/$s" |
 tar -xz --strip-components=1 -C "$d/base" --wildcards '*/firmware/*' '*/tools/*' '*/docs/engineering-delivery/*' '*/assets/*' '*/ble/*' '*/host/*' '*/tests/*' '*/reference/*' '*/experiments/original_synth/*' '*/experiments/wobble/*'
) & a=$!
(
 curl -fLSs --retry 2 --max-time 90 "https://codeload.github.com/joakimeriksson/fm1-emu/tar.gz/$e" |
 tar -xz --strip-components=1 -C "$d/emu"
) & b=$!
(
 curl -fLSs --retry 2 --max-time 45 "https://raw.githubusercontent.com/gobbajogger/DnBOX-nightly/$pub/artifacts/nightly-dev/$pkg/DnBOX-0.0.31-SMK37-Pro.fwsc" > "$d/fixture/published-pro.fwsc"
 echo "$pkg  $d/fixture/published-pro.fwsc" | sha256sum -c
)& c=$!
wait "$a";wait "$b";wait "$c"
