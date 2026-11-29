#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
base=$(realpath "$1"); trial=$(realpath "$2"); src=$(realpath "$3")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$src"
cp "$base" "$tmp/b.c"
cp "$trial" "$tmp/v.c"
for t in b v; do
cat >> "$tmp/$t.c" <<'C'
void hat_direct_init(d8_hat_t *v,int mode) { hat_init(v,mode); }
void hat_direct_hit(d8_hat_t *v,float decay,float a) { hat_trigger(v,decay,a); }
void hat_direct_choke(d8_hat_t *v) { hat_choke(v); }
int hat_direct_run(d8_hat_t *v,float *out,const float *x,int m)
{
#ifdef TRIAL
    return v->mode==1 ? hat_run_open(v,out,x,m) : hat_run_closed(v,out,x,m);
#else
    return hat_run(v,out,x,m);
#endif
}
C
done
for opt in -O0 -O2; do
  flags=("$opt" -std=c11 -DX0X_HOST -ffp-contract=off -fno-fast-math -Ifirmware/src -Ifirmware/src/dsp -Ibuild/gen)
  cc "${flags[@]}" -c "$tmp/b.c" -o "$tmp/b.o"
  cc "${flags[@]}" -DTRIAL -c "$tmp/v.c" -o "$tmp/v.o"
  nm -g --defined-only "$tmp/v.o" | awk 'NF==3{print $3,"trial_"$3}' > "$tmp/map"
  objcopy --redefine-syms "$tmp/map" "$tmp/v.o"
  cc "${flags[@]}" "$here/check-hat.c" "$tmp/b.o" "$tmp/v.o" firmware/src/dsp/x0x_param.c -lm -o "$tmp/check"
  "$tmp/check"
done
