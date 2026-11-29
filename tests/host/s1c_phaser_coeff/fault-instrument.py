"""Instrument the private host fault binary at two real worker operations."""
from pathlib import Path
import sys

wrapper, engine, output = map(Path, sys.argv[1:])
text = engine.read_text()
wait = """while (f >= 16 && phaser_job.consumed < f - 8 && !worker_quarantined)
                        plat_cpu2_sync();"""
store = """phaser_job.mask[slot] = s1u_phaser_factors(phaser_job.factors[slot], &s->ph.ph,
                                                              P(PHRATE), s->sr);"""
assert text.count(wait) == text.count(store) == 1
text = text.replace(wait, wait.replace(")\n", ") {\n                        phaser_test_bank_blocked(f);\n") + "\n                    }")
text = text.replace(store, store + "\n                    phaser_test_factor_written(f);")
text = "extern void phaser_test_factor_written(unsigned), phaser_test_bank_blocked(unsigned);\n" + text
prefix = f'#include "{engine}"'
assert wrapper.read_text().count(prefix) == 1
output.write_text(wrapper.read_text().replace(prefix, text))
