"""Compile the actual scanner tick, substituting only its MMIO/consumer boundary."""
from pathlib import Path
import re, subprocess, sys, tempfile
s = Path(sys.argv[1] if len(sys.argv)>1 else "firmware/hal/smk_input.h").read_text()
m = re.search(r'static void fm1_input_tick\(void\)\n\{\n.*?\n\}', s, re.S)
assert m
preamble = r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#define SMK_ADC_PADA 1
#define SMK_ADC_PADB 8
#define SMK_ADC_MUXC 2
static uint32_t SMK_SPI2_CON, SMK_SPI2_CNT, SMK_ADC_CON, SMK_ADC_RES, smk_muxw;
static uint8_t smk_col, smk_grp, smk_slot, smk_adc_slot, smk_matrix_frames;
static struct { uint8_t raw[16]; uint32_t adc_ok, adc_miss; } fm1_in;
static unsigned phys_col, queued_col, latched, shifted, scans, frames, samples, adc, common, wrong;
static uint32_t smk__slot_addr(uint32_t s) { return s / 3; }
static uint32_t smk__rows(void) {
    scans++;
    if (phys_col != ((smk_col + 15u) % 16)) wrong++;
    return phys_col == CASE_COL - 1u ? 8u : 0u;
}
static void smk__shift(uint32_t next) { shifted++; queued_col = next; SMK_SPI2_CON=33; SMK_SPI2_CNT=4; }
static void smk__latch(void) { latched++; if (SMK_SPI2_CON & 0x8000u) phys_col=queued_col; }
static void smk__common(uint32_t g) { (void)g; common++; }
static void smk__analog(uint32_t s, uint32_t raw) { (void)s; (void)raw; samples++; }
static void smk__adc_start(uint32_t ch) { (void)ch; adc++; }
static void fm1__frame(void) { frames++; }
static void require(int ok, const char *why) { if (!ok) { fprintf(stderr, "%s\n", why); exit(1); } }
static void done(void) { SMK_SPI2_CON=0x8021; SMK_SPI2_CNT=0; }
'''
test = r'''
int main(void) {
    /* Linked replays show a delayed transfer at col 7 (Pro) or col 12 (Elite). */
    phys_col=CASE_COL-1; queued_col=CASE_COL; smk_col=CASE_COL; smk_slot=5; smk_adc_slot=4;
    smk_matrix_frames=4;
    SMK_SPI2_CON=33; SMK_SPI2_CNT=4; SMK_ADC_CON=0x80; SMK_ADC_RES=20;
    for (unsigned i=0;i<3;i++) {
        fm1_input_tick();
        require(!latched && !shifted && smk_col==CASE_COL && smk_slot==5 &&
                smk_adc_slot==4 && !samples && !adc && !scans &&
                !fm1_in.adc_miss && !fm1_in.raw[CASE_COL] && smk_matrix_frames==4,
                "busy transfer changed matrix/ADC phase or strobed PA1");
    }
    done();
    fm1_input_tick();
    require(phys_col==CASE_COL && queued_col==CASE_COL+1 && smk_col==CASE_COL+1 && smk_slot==6 &&
            fm1_in.raw[CASE_COL]==8 && samples==1 && adc==1 &&
            smk_adc_slot==5 && fm1_in.adc_ok==1 && scans==1 && !wrong,
            "first ready tick must sample the pending column and advance once");
    done(); SMK_ADC_CON=0x80;
    fm1_input_tick();
    require(phys_col==CASE_COL+1 && !fm1_in.raw[CASE_COL+1] && samples==2 && !wrong,
            "previous physical column must not become a ghost in the next slot");
    for (unsigned i=CASE_COL+2;i<16;i++) { done(); fm1_input_tick(); }
    require(frames==1 && smk_col==0 && !wrong, "normal frame wrap");
    done(); fm1_input_tick();
    require(common==1 && smk_col==1 && !wrong, "normal group update");
    return 0;
}
'''
with tempfile.TemporaryDirectory() as tmp:
    c=Path(tmp)/'scan.c'; binary=Path(tmp)/'scan'
    c.write_text(preamble+m[0]+test)
    for col in [7,12]:
      for fast in [0,1]:
        subprocess.run(["cc","-Wall","-Wextra","-std=c99","-fsanitize=undefined",
            "-fno-sanitize-recover=all","-DDNBOX_INPUT_STEADY_FRAME=1",
            f"-DDNBOX_INPUT_FAST_ADC_SLOT={fast}",f"-DCASE_COL={col}",str(c),"-o",str(binary)],check=True)
        subprocess.run([binary],check=True)
