#!/bin/bash
set -euo pipefail
R=/tmp/dnperf; O=$(cd "$(dirname "$0")" && pwd)
cfg="${1:?profile}"; model="${2:?board}"; a="${3:?lane A}"; b="${4:?lane B}"; out="$(realpath -m "${5:?fresh destination}")"
case "$a:$b" in
    627:827) name=p627-wet-827-directpair; pin=15b1253b769d0e8822015e3e5ee4959b7560cd113adb359e6a171f92d13dd0a3;;
    827:627) name=p827-627-wet-directpair; pin=9b41ba1950efe936813cb8a87b100faa8699d0d2ac64262a8cb90be2cba2e6f6;;
    *) exit 2;;
esac
[[ ! -e "$out" && "$cfg" != */* && "$cfg" != "." && "$cfg" != ".." ]]
printf "%s  %s\n" "$pin" "$O/$name.objects" | sha256sum -c -
patch="/workspace/scratch/3a7051e761a0/dnbox-bank-screen-worker/stage-single-case.patch"
tool="$(mktemp "$O/stage.XXXXXX.py")"
trap 'rm -f "$tool"' EXIT
patch -s -o "$tool" "$R/stage-mixed.py" "$patch"
PYTHONDONTWRITEBYTECODE=1 DNPERF_STAGE_ROOT="$R" python3 -B "$tool" stage "$cfg" "$model" \
  --project "$O/$name.objects" --output-dir "$out"
sha256sum "$O/$name.objects" "$out/run.fwsc" "$out/flash.bin"
