#!/usr/bin/env python3
"""Compare actual baseline and candidate ED octet and diagnostic word encoders."""
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile

assert len(sys.argv)==3, "usage: editor_wire_test.py BASE_EDITOR_C CANDIDATE_EDITOR_C"
old, new = (Path(n).read_text() for n in sys.argv[1:3])

def fragment(src, a, b):
    return src[src.index(a):src.index(b, src.index(a))]

def function(src, name):
    pat = re.compile(r'^static [^\n]*\b'+name+r'\([^\n]*\)\n\{\n.*?^\}', re.M | re.S)
    return pat.search(src)[0]

funcs = "\n".join(function(new,n) for n in ("ed_b","ed_word","ed_octets"))
assert all(function(old,n)==function(new,n) for n in ("ed_b","ed_word","ed_put7","ed_install_handle"))
old_hdr = fragment(old, "        for (k = 0; k < XDATA_HDR", "        break;")
old_fd = fragment(fragment(old, "    case ED_FDATA:", "    case ED_DIAG:"), "        for (k = 0;", "        break;")
old_word = fragment(fragment(old, "    case ED_DIAG:", "    case ED_INLOG:"), "        for (k = 0; k < nw", "        break;")
for entry, call in [("ED_XDATA","ed_octets(h, XDATA_HDR)"),("ED_FITTAB","ed_octets(h, FITTAB_HDR)"),
                    ("ED_DIAG","ed_word(w[k], 5u)"),("ED_SMP_INFO","ed_word(v[j], 2u)"),("ED_BT_TEST","ed_word(v, 5u)")]:
    match = re.search(r'^    case '+entry+r':(.*?)(?=^    case |\Z)',new,re.M|re.S)
    assert call in match[1], entry
assert "ed_octets((FL_FDATA_SIZE" in new and "|| 1" in fragment(new,"ed_octets((FL_FDATA_SIZE","FL_FDATA_HDR);")

unit = r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
#define ED_COLD
static uint8_t ed_out[732], ref[732];
static uint32_t ed_n;
X_FUNCS
static void old_hdr(const uint8_t *h, int fd, int enabled) {
 uint32_t k;
 #define XDATA_HDR 16u
 #define FL_FDATA_HDR 32u
 #define FL_FDATA_SIZE enabled
 if (fd) { X_FD } else { X_HDR }
}
static void old_words(const uint32_t *w, uint32_t nw) {
 uint32_t k;
 X_WORDS
}
static void save(unsigned *n){*n=ed_n; memcpy(ref,ed_out,732);}
static void verify(unsigned n){assert(ed_n==n && !memcmp(ref,ed_out,732));}
int main(void) {
 uint8_t b[32]; uint32_t w[77]; unsigned n, hits=0;
 for(unsigned off=5;off<=731;++off) for(unsigned seed=0;seed<256;++seed) {
  for(unsigned i=0;i<32;++i)b[i]=(uint8_t)(seed+37u*i);
  for(int mode=0;mode<3;++mode) {
   memset(ed_out,0x47,732); ed_n=off; old_hdr(b,mode!=0,mode==1); save(&n);
   memset(ed_out,0x47,732); ed_n=off;
   ed_octets(mode==2?0:b,mode?32u:16u); verify(n); ++hits;
  }
 }
 uint32_t prng=0xC0202602u;
 for(unsigned off=5;off<=731;++off) for(unsigned num=0;num<=77;++num) {
  for(unsigned i=0;i<77;++i){prng^=prng<<13;prng^=prng>>17;prng^=prng<<5;w[i]=prng;}
  memset(ed_out,0x47,732); ed_n=off; old_words(w,num); save(&n);
  memset(ed_out,0x47,732); ed_n=off;
  for(unsigned i=0;i<num;++i) ed_word(w[i],5u);
  verify(n); ++hits;
 }
 printf("exact wire + buffer equality: %u cases\n",hits);
}
'''.replace("X_FUNCS",funcs).replace("X_FD",old_fd).replace("X_HDR",old_hdr).replace("X_WORDS",old_word)
with tempfile.TemporaryDirectory() as d:
    here = Path(d)
    (here/"focused.c").write_text(unit)
    exe=here/"focused"
    subprocess.run([os.environ.get("CC","cc"),"-std=c11","-O2","-Wall","-Wextra","-Werror",str(here/"focused.c"),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
