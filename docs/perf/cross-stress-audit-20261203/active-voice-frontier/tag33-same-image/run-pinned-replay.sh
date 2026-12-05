#!/usr/bin/env bash
# Immutable fixture layout: FIXTURES/check-{dense,hard,clean}/stage/{run.fwsc,flash.bin}.
# All live writes use private emulator output copies under OUT; never use with a device.
set -euo pipefail
: "${FIXTURES:?}" "${OUT:?}" "${ELF:?}" "${LIVE:?}" "${NM:?}" "${SCORE:?}" "${DENSE_TAPE:?}"
mode=$1; shift
[[ $mode == observe || $mode == fallback ]]
echo "2c05d9eeee8788c4635182b7fa840e52ba7a93e3a801a3913d1482e68a524482  $ELF" | sha256sum -c -
echo "35b300c06c46a50ec1a60eb2da29fb1faba8ce557fb7826c05017f0c002e989e  $LIVE" | sha256sum -c -
python3 - "$ELF" <<'PY'
import sys
b=open(sys.argv[1],'rb').read()
for pc, ins in [(0x020075e8,'80 ec 40 20'),(0x0200787a,'80 ec 48 20')]:
    off=0x1720+pc-0x02000120
    assert b[off:off+4]==bytes.fromhex(ins)
PY
abuf=$("$NM" -nS "$ELF" | awk '$NF=="abuf"{print $1}')
for c; do
  q="$OUT/$mode-$c"; src="$FIXTURES/check-$c"
  mkdir -p "$q/run"
  ln -sfn "$src/stage" "$q/stage"
  echo "cc53c30de33a7802c912310180da5a82596af51903d5d8965684fd6493bfb891  $q/stage/run.fwsc" | sha256sum -c -
  case "$c" in
    dense) seed=3a2caf11bcaccf4be98ee99162aec1e30e7bc7e4efe0649141ca7a295416b004; tape=$(cat "$DENSE_TAPE");;
    hard) seed=d710e2ef2911b2fb2b91a64c5345c1660c953168c7f1bc3d7dea62a3595902a2; tape='4400:913058;4400:923058;4403:913458;4403:923458;4406:913758;4406:923758;4409:913b58;4409:923b58;4412:913e58;4412:923e58;4415:914158;4415:924158';;
    clean) seed=f5930a7c400e195001a612e7185373572b72d1a69e0a2f19d649bb3f3f1d6e70; tape='4400:913058;4403:913458;4406:913758;4409:913b58;4412:913e58;4415:914158';;
    *) exit 2;;
  esac
  echo "$seed  $q/stage/flash.bin" | sha256sum -c -
  cd "$q/run"
  cp "$q/stage/flash.bin" flash.bin
  env FM1_DNBOX_TAG33_LAB="$mode" FM1_STRICT=1 FM1_NO_SKIP=1 FM1_BENCH_KEYS='3550:SEQ PLAY,3600:SEQ PLAY^' FM1_USB_SEND="$tape" FM1_DUMPRAM="$PWD/ram.bin" FM1_DNBOX_PCM="$PWD/dac.s16le" FM1_DNBOX_DMA_TRACE="$PWD/dma.jsonl" FM1_DNBOX_ABUF="$abuf" "$LIVE" --fwsc "$q/stage/run.fwsc" --flash flash.bin --mhz 360 --shot 8500 --usb --lcd-only >console.log 2>run.log
  python3 -B "$SCORE" "$ELF" "$q" "$tape" >"$q/score.json"
  cmp flash.bin "$q/stage/flash.bin"
  for f in ram.bin dac.s16le dma.jsonl; do
    if [[ $mode == observe ]]; then gzip -dc "$src/run/$f.gz" | cmp "$f" -; fi
    gzip -f "$f"
  done
  rm flash.bin
done
