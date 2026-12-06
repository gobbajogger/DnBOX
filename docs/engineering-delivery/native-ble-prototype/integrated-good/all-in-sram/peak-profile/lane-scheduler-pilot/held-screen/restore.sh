#!/bin/bash
set -euo pipefail
d=${DNBOX_RECOVERY_LAB:-/tmp/dnbox-lanefix}
w=${DNBOX_WORKSPACE:-$PWD}
r=3470a65231e0db27f1de8f4d96f360d627ef97ec
base=4cd6e9c40420d17cea7b8f4ed2bf92c77b025ce1
n=docs/engineering-delivery/native-ble-prototype
a=$n/integrated-good/all-in-sram
g=docs/engineering-delivery/synth-one-realtime-handoff
o=docs/engineering-delivery/s1-combined-20261202/dual-arrangement/three-minute-soak
h=$o/wet-dependency-guard
mkdir -p "$d"/{source,fixture,all-sram-plan,radio-object/hal,runtime,llvm,isa,choral,felucca,emu,rust,rust-setup,cache,soak,alsa/lib/pkgconfig}
cd "$d"
pull() { curl -fLsS --retry 1 --max-time 150 "https://codeload.github.com/$1/tar.gz/$2" | tar -xz --strip-components=1 -C "$3"; }
(
 git -C "$w/fw" archive "$base" firmware host tests/host tools assets scripts experiments ble reference |tar -xf - -C source
 git -C "$w/fw" archive "$r" "$n" "$g/guarded-dsp/build-diagnostic.py" "$g/fixture" | tar -xf - -C source
 for p in "$g/guarded-dsp/realtime-playback/public-emulator.patch" "$o/run.py" "$h/exact-control-reuse/fixture.c" "$h/native-bandlimiting-cost/verify.py" "$h/combined-good/score-minute.py"; do git -C "$w/fw" show "$r:$p" >"fixture/${p##*/}"; done
) >source-restore.log 2>&1 & sp=$!
(
 curl -fLsS --retry 1 --max-time 150 https://github.com/jvitkauskas/pi32v2-llvm/releases/download/pi32v2-23.1.6-2/pi32v2-llvm-23.1.6-2-linux-x64.tar.xz -o llvm.tar.xz
 echo 'b9aa6878a3e9863d54f7dea96ec5dd2e4f438b02a1503f7b042fa601bb5e4c22  llvm.tar.xz'|sha256sum -c
 tar -xJf llvm.tar.xz -C llvm --strip-components=1
) >llvm-restore.log 2>&1 & lp=$!
pull jvitkauskas/pi32v2-isa 058b89bb835d12b194a9f13f51ec153c1d6cc24b isa >isa-restore.log 2>&1 & ip=$!
pull Quixotic7/ChoralRootFM1 47a2d8048fb43b35a667135836bce46da7310ad9 choral >choral-restore.log 2>&1 & cp=$!
pull hugelton/felucca-bsp 1469240242ff4bd7a5d8b0fe4ea910cb3c894daa felucca >felucca-restore.log 2>&1 & fp=$!
pull joakimeriksson/fm1-emu d4afcda318d3e66decfc51bf6e24b2272f6bc86b emu >emu-restore.log 2>&1 & ep=$!
(
 pkg=4d4b567a01a190a3fcdc8fe922fc52180477b213c68154ea720a86ecef711345
 curl -fLsS --retry 1 --max-time 60 "https://raw.githubusercontent.com/gobbajogger/DnBOX-nightly/147d2cd56f21b811bc961b8eb079a20ea7841614/artifacts/nightly-dev/$pkg/DnBOX-0.0.31-SMK37-Pro.fwsc" >fixture/published-pro.fwsc
 echo "$pkg  fixture/published-pro.fwsc"|sha256sum -c
) >package-restore.log 2>&1 & pp=$!
(
 while read -r name sha; do
   (mkdir -p "rust-setup/$name"; curl -fLsS --retry 1 --max-time 180 "https://static.rust-lang.org/dist/2026-11-27/$name-1.100.1-x86_64-unknown-linux-gnu.tar.xz" >"rust-setup/$name.tar.xz"; echo "$sha  rust-setup/$name.tar.xz"|sha256sum -c; tar -xJf "rust-setup/$name.tar.xz" -C "rust-setup/$name" --strip-components=1) &
   pids+=("$!")
 done <<'HASH'
rustc e8e8f0a79da23a7526aea34f2da59e96ea8f51e4ef5e5a3831f71f41e63a495e
cargo f0a81f7ea2e3238e85fadb3b9f5bc03111ed368697a04dd350567f6ed836d638
rust-std 27c6ff8ce7d6a968dc98c74e0c214a92a1e7b61d7c2b027189040bc649a4bdc1
HASH
 for pid in "${pids[@]}"; do wait "$pid"; done
 for name in rustc cargo rust-std; do sh "rust-setup/$name/install.sh" --prefix="$d/rust" --disable-ldconfig; done
) >rust-restore.log 2>&1 & rp=$!
wait "$sp"; wait "$pp"; wait "$ep"
(
 waitfile="$d/rust/bin/cargo"
 for i in $(seq 1 200); do [[ -x "$waitfile" ]] && compgen -G "$d/rust/lib/rustlib/x86_64-unknown-linux-gnu/lib/libstd*.rlib" >/dev/null && break; sleep 1; done
 ln -sf /lib/x86_64-linux-gnu/libasound.so.2 "$d/alsa/lib/libasound.so"
 printf 'Name: ALSA\nDescription: Local ALSA binding\nVersion: 1.2.8\nLibs: -L%s/alsa/lib -lasound\n' "$d" >"$d/alsa/lib/pkgconfig/alsa.pc"
 export PATH="$d/rust/bin:$PATH" CARGO_HOME="$d/cargo-home" PKG_CONFIG_PATH="$d/alsa/lib/pkgconfig" LD_LIBRARY_PATH="$d/alsa/lib"
 cd "$d/emu"; f="$d/source/$g/fixture/emulator-dma-witness.patch"
 git apply --include='crates/fm1-live/tests/dnbox_dma.rs' --include='crates/fm1-soc/src/dnbox_dma*.rs' "$f"
 git apply --unidiff-zero "$d/fixture/public-emulator.patch"
 cargo test --locked -p fm1-soc --lib dnbox_dma
 cargo build --locked --release -p fm1-emu -p fm1-live
) >emu-build.log 2>&1 & eb=$!
ln -s source base
cp "source/$n/integrated-good/"{stage.py,dma_score.py} fixture/
python3 -B fixture/run.py --plan performance-60 >fixture/plan.json
jq -r '.events|map((.[0]|tostring)+":"+. [1])|join(";")' fixture/plan.json >fixture/tape.txt
echo '76ad23e7a61bf438c0e39b177d47b533e961270308f8a65023850b928bf1b2be  fixture/tape.txt' |sha256sum -c
python3 -B - "$d" <<'PY'
import hashlib,sys
from pathlib import Path
d=Path(sys.argv[1])
ns={'__file__':str(d/'fixture/stage.py')}
exec((d/'fixture/stage.py').read_text().split('raw=Path(sys.argv[1])')[0],ns)
p=ns['parts']((d/'fixture/published-pro.fwsc').read_bytes())
pack=(p[104]+p[105])[:85380]
assert hashlib.sha256(pack).hexdigest()=='d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43'
(d/'fixture/s1-906.pack').write_bytes(pack)
for tag,i in ((106,1),(107,2)): (d/f'fixture/slot{i}.img').write_bytes(p[tag])
PY
(
 cd source
 export X0X_S1C=1 X0X_SYNTHONE_PATCH=1
 sh host/build_host.sh --generate-only
 . tests/host/original_build.sh
 flags="-std=c11 -O1 -DX0X_HOST -DX0X_SYNTHONE_PATCH=1 -DX0X_S1C=1 -DDNBOX_DIAG_S1_906_SPLIT=1 -DDNBOX_S1_906_BREAK1_SIZE=0x10000u -DDNBOX_S1_906_BREAK2_SIZE=0xD000u -DDNBOX_DIAG_S1_906_BREAK1_SIZE=0x10000u -DDNBOX_DIAG_S1_906_BREAK2_SIZE=0xD000u -D_POSIX_C_SOURCE=200809L -I. -Ifirmware/src -Ifirmware/src/app -Ifirmware/src/dsp -Ibuild/gen"
 cc $flags $ORIGINAL_FLAGS "$d/fixture/fixture.c" $ORIGINAL_SOURCES -lm -o "$d/fixture/make-project"
 for p in 867 900; do
  q=$((1767-p)); DNBOX_FIXTURE_PRESET_B="$q" "$d/fixture/make-project" 2 2 2 "$d/fixture/$p-$q.objects" "$d/fixture/s1-906.pack" 1 "$p" 85
 done
 sha256sum "$d/fixture/"*.objects
) >fixture-build.log 2>&1 & fb=$!
wait "$lp"; wait "$ip"; wait "$cp"; wait "$fp"
ln -sf "$d/llvm/lib/clang/23/lib/pi32v2/libclang_rt.builtins.a" runtime/libclang_rt.builtins-pi32v2.a
llvm/bin/clang --target=pi32v2 -O2 -ffreestanding -c isa/tools/llvm/runtime/sync.c -o runtime/sync.o
llvm/bin/llvm-ar rcs runtime/libpi32v2.a runtime/sync.o
sh isa/tools/dropin/make_dropin.sh "$d/llvm/bin" "$d/runtime" "$d/dropin"
cp -a "$w/prereqs/toolchain/pi32v2/include/." dropin/pi32v2/include/
python3 - <<'PY'
from pathlib import Path
p=Path('dropin/common/lib/pi32v2-dropin/jlwrap.py')
s=p.read_text()
a='    if not relocatable and "--version" not in args and "-v" not in args:'
assert s.count(a)==1
p.write_text(s.replace(a,'    if any(a.endswith("/x0x.elf") for a in args):\n        cmd.append("--emit-relocs")\n'+a))
PY
ro="$d/source/$n/llvm-combined-pro/radio-object"
cp "$ro"/hal/fm1_irq.h "$d"/radio-object/hal/
cp choral/firmware/hal/{fm1_ble.h,fm1_ble_rf.h,fm1_rf_cal.h,fm1_vco_pick.h} "$d"/radio-object/hal/
cp source/firmware/hal/{fm1_cc.h,fm1_time.h} "$d"/radio-object/hal/
sed 's/uint8_t ble_rf_prog/uint8_t BLE_RF_RES ble_rf_prog/' felucca/chip/ble_rf_tables_v15.h >radio-object/hal/ble_rf_tables.h
llvm/bin/clang -target pi32v2 -mcpu=r3 -DBOARD_SMK37=1 -Os -ffunction-sections -fdata-sections -fno-builtin -Wall -Wno-unused-function -I"$d/radio-object/hal" -I"$d/choral/firmware/src" -c "$ro/dnbox_native_radio_deferred.c" -o radio-object/deferred.o
echo 'ca3bb4871a61e395da8ca9fb84922696aad697104a2f00475cfcac270cdbde98  radio-object/deferred.o' | sha256sum -c
cp "source/$a"/{domains.py,census.py,reserve-permanent.py,emit.py,verify-final.py,disp.py} all-sram-plan/
cp "source/$a/peak-profile/sine-prescale/slope-flags.txt" sine-flags.txt
sed "s|@DNBOX_LAB_ROOT@|$d|g; s/_dnbox_diag_fixups_start + 0x480;/_dnbox_diag_fixups_start + 0x4c0;/" "source/$a/all-in.patch" >all-in.patch
wait "$fb"
(
 cd source
 patch -p1 <"$d/all-in.patch"
 patch -p1 <"$d/source/$a/peak-profile/sine-prescale/prescale.patch"
 patch -p1 <"$d/source/$a/peak-profile/lane-scheduler-pilot/measured-mix.patch"
)
export AC79_SDK="$w/prereqs/sdk" PYTHONPATH="$d/isa"
run="$d/relink-lab.sh"
make_arm(){
 local lab=$1 arm=$2 p="$1/all-sram-plan"
 export DNBOX_LAB="$lab"
 touch "$p"/{markers,fixups,veneers}.ld
 bash "$run" "$arm" discover >"$lab/$arm-discover.log" 2>&1
 python3 "$p/domains.py" "$lab/source/build/lane-$arm-discover/smk37/x0x.elf" --emit "$p/markers.ld" >"$lab/$arm-domain.json"
 bash "$run" "$arm" blank >"$lab/$arm-blank.log" 2>&1
 local e="$lab/source/build/lane-$arm-blank/smk37/x0x.elf"
 python3 "$p/domains.py" "$e" --check >"$lab/$arm-domains-blank.json"
 python3 "$p/census.py" "$e" >"$p/census-blank.json"
 python3 "$p/reserve-permanent.py" "$e" >"$p/branches.json"
 python3 "$p/emit.py"
 bash "$run" "$arm" verified >"$lab/$arm-verified.log" 2>&1
}
dest="$d/control"
mkdir -p "$dest/source" "$dest/all-sram-plan"
for n in firmware host tests tools assets scripts experiments reference ble docs; do cp -a "$d/source/$n" "$dest/source/$n"; done
for n in dropin fixture radio-object sine-flags.txt isa cache; do ln -sf "$d/$n" "$dest/$n"; done
sed -i "s|$d/all-sram-plan|$dest/all-sram-plan|g" "$dest/source/tools/build.py" "$dest/source/tools/native_ble_layout.py"
cp "$d/all-sram-plan/"*.py "$dest/all-sram-plan/"
make_arm "$d" candidate & cb=$!
make_arm "$dest" control & ob=$!
wait "$rp"; wait "$eb"; wait "$cb"; wait "$ob"
printf 'Ready for matched playback at %s\n' "$(date -u +%T)"

