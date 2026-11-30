# Exact-candidate native fit failure

Source: `f52b50459626f3bf5e0c24dced773b858638b1ab`.
Tree: `ffa6acd81caf371b56ebafb577fe52fe03280ab2`.
Profile: retained native direct profile, version `0.0.31`; compiler, SDK and
payload pins passed. Isolated source and shared inputs remained unchanged.

Both authorized native attempts failed the application link. The linker did
not emit an application ELF or application binary. Maps, actual command traces,
logs, generated font input and loader ELF/binaries are retained. Composition and
emulator execution were not attempted because the native fit prerequisite failed.

| Map measurement | Elite | Pro |
|---|---:|---:|
| XIP load span | 552,768 B | 552,760 B |
| XIP region capacity | 552,672 B | 552,672 B |
| **XIP overflow** | **96 B** | **88 B** |
| `.text` output section | 548,776 B | 548,768 B |
| `.text` growth from prior final map | +652 B | +652 B |
| Ordinary RAM used / capacity | 99,092 / 99,840 B | 99,092 / 99,840 B |
| Ordinary RAM free | 748 B | 748 B |
| Pool used / capacity | 123,984 / 132,864 B | 123,984 / 132,864 B |
| Pool free above 8,192 B reserve | 688 B | 688 B |
| XDATA used / capacity | 8,078 / 8,192 B | 8,078 / 8,192 B |
| Application tail used / capacity | 1,266 / 1,312 B | 1,266 / 1,312 B |

These are linker-map values, not emitted application artifact sizes. The prior
application binaries were padded by the build procedure; comparing their byte
counts directly with a failing link's raw load span would mix measurements.
The unpadded load span and `.text` section both grew by exactly 652 B. Ordinary
RAM, pool, XDATA and tail output sections are unchanged from the previous final
`8c92eaa1ea45924d7f121b9de7d7db2be8247b0f` maps. This does not turn the failed link
into a qualified native build.

## Stable function and table deltas

The same deltas appear in both model maps. These are emitted-section size
differences; LTO inlining and call-site changes mean they are not isolated
causal measurements of each source edit.

| Function / input section | Before | Candidate | Delta |
|---|---:|---:|---:|
| `division_pad_value` | 0 | 168 | +168 |
| `division_pad_ref` | 0 | 136 | +136 |
| `division_pad_index` | 58 | 174 | +116 |
| `engine_set` | 4 | 104 | +100 |
| `leds` | 1,602 | 1,700 | +98 |
| `draw_303` | 1,834 | 1,930 | +96 |
| `original_display_value` | 0 | 90 | +90 |
| `pref_get` | 1,202 | 1,284 | +82 |
| `division_pad_input` | 224 | 288 | +64 |
| `roll_notes` | 0 | 58 | +58 |
| `matrix_value` | 114 | 26 | -88 |
| `pref_value` | 188 | 108 | -80 |
| Old pad / shape label tables, combined | 115 | 0 | -115 |
| Old `division_pad_label` / `division_value_index`, combined | 52 | 0 | -52 |
| `draw_header` | 2,824 | 2,810 | -14 |
| `division_pad_owner` | 108 | 96 | -12 |

`draw_gen_roll` became `draw_piano_roll` at the same 254 B. Compiler-numbered
symbols also changed suffixes without changing sizes; do not count those raw
removed/added pairs as growth. Complete raw section deltas and all source map
hashes are in `map-delta.json`.

The actual compiler traces retain `X0X_WOBBLE=0`, `X0X_DEV_WOBBLE=1`,
`DNBOX_UI_TAPE_DMA_OVERLAY=1` and `DNBOX_UI_TAPE_THIN_RASTER=1`. No feature flags,
memory capacities or minimum reserves were changed to obtain these results.
Both logs also contain an unused `y0` warning in `ui.c`; the blocking failure
is the XIP overflow.

## Evidence

- `native-build.json`: exact source/tree, input pins, commands, artifact hashes,
  model outcomes and post-run preservation checks.
- `native-elite.map`, `native-pro.map`: failed-link maps.
- `native-elite-commands.jsonl`, `native-pro-commands.jsonl`: actual native
  compiler and linker invocations.
- `logs/native-elite.log`, `logs/native-pro.log`: complete build diagnostics.
- `map-delta.json`: previous-final and candidate map hashes, output-section
  comparisons, raw changed input sections, and derived fit measurements.

No additional build is authorized until the integrated optimization is committed.
