# Corrected permanent-placement profile

Validated diagnostic only. No callback, DMA, or physical-hardware qualification credit.

Source `f4dc922ec54f675852b015ada0fe6500136b743e`; ELF SHA-256 `509951f7a92a0fff3cd55b0fda8bbc13987ffdaf89d9536ade1930755c7933c7`.

Each core: **22,501,093 weights / 500.024288889 ms**. Combined: **45,002,186 weights / 1000.048577778 core-ms**.

Each weight represents 64 model ticks / 8 ticks per physical cycle = 8 configured cycles at 360 MHz. These denominators describe the sampled span.

## CPU0 exclusive functions

| Function/region | Weight | Share of core |
|---|---:|---:|
| `voice_run_generic` | 2,168,017 | 9.635% |
| `shape_morph` | 1,461,251 | 6.494% |
| `s1c_render` | 1,299,603 | 5.776% |
| `input` | 1,024,177 | 4.552% |
| `smc_poll` | 929,580 | 4.131% |
| `osc_pair` | 876,129 | 3.894% |
| `px_blend` | 764,503 | 3.398% |
| `fm1_lcd_wait` | 666,784 | 2.963% |
| `finish_room_span` | 603,758 | 2.683% |
| `smk_wheels` | 585,578 | 2.602% |
| `plat_cpu2_busy` | 585,244 | 2.601% |
| `memcpy` | 583,559 | 2.593% |
| `phaser_ch` | 559,636 | 2.487% |
| `plat_outer_keys` | 371,704 | 1.652% |
| `cv_stroke_aa` | 367,251 | 1.632% |
| `fm1_cstart` | 360,076 | 1.600% |
| `fm_wrap_pi` | 358,786 | 1.595% |
| `fm_sin_pi` | 322,399 | 1.433% |
| `master_process_st` | 315,457 | 1.402% |
| `render_sub` | 313,961 | 1.395% |
| `fm_cosf` | 311,433 | 1.384% |
| `rounded_box` | 299,479 | 1.331% |
| `fm_floorf` | 299,414 | 1.331% |
| `cv_tape_tiles` | 271,478 | 1.207% |
| `smk_ck_poll` | 240,926 | 1.071% |
| `s1u_comp_pair_advance` | 237,865 | 1.057% |
| `fm1_enc_take` | 232,501 | 1.033% |
| `cv_rect` | 219,726 | 0.977% |
| `s1u_widen_run` | 219,089 | 0.974% |
| `s1u_ladder` | 207,556 | 0.922% |

Flash misses: **108,725**. Top lines (multiple names mean ambiguous ownership):

| 64-byte line | Misses | Overlapping functions |
|---|---:|---|
| `0x202d180` | 2,338 | smc_ui_cancel, smc_ui_off |
| `0x202d140` | 2,338 | fm1__pc_out, fm1_enc_take, fm1_input_edges |
| `0x202d1c0` | 2,323 | bidx, plat_division_pad, smc_ui_cancel |
| `0x203d1c0` | 2,320 | input |
| `0x203b140` | 2,318 | smc_poll |
| `0x202f1c0` | 2,318 | engine_bass_off_note, plat_outer_keys |
| `0x203b1c0` | 2,317 | smc_poll |
| `0x203d200` | 2,317 | input |
| `0x203d180` | 2,317 | input |
| `0x202f180` | 2,317 | plat_outer_keys |
| `0x203b240` | 2,317 | smc_poll |
| `0x203b180` | 2,317 | smc_poll |
| `0x203d140` | 2,317 | input |
| `0x203b200` | 2,317 | smc_poll |
| `0x202f140` | 2,317 | plat_outer_keys |

## CPU1 exclusive functions

| Function/region | Weight | Share of core |
|---|---:|---:|
| `[controller_XIP_unsymbolized]` | 10,934,968 | 48.597% |
| `fm1_c1_main` | 1,491,511 | 6.629% |
| `d9_render` | 1,178,223 | 5.236% |
| `voice_run_generic` | 1,124,227 | 4.996% |
| `shape_morph` | 666,268 | 2.961% |
| `osc_pair` | 518,723 | 2.305% |
| `fx_reverb` | 474,174 | 2.107% |
| `d9_render_sd` | 368,785 | 1.639% |
| `fx_delay` | 319,234 | 1.419% |
| `bank_block` | 273,721 | 1.216% |
| `original_chicago_voice_span` | 265,325 | 1.179% |
| `tom_tick_mode` | 255,869 | 1.137% |
| `cy_body` | 227,961 | 1.013% |
| `lane_mix` | 224,795 | 0.999% |
| `cy_combine` | 222,759 | 0.990% |
| `tom_body_run` | 221,004 | 0.982% |
| `bd_tick` | 215,326 | 0.957% |
| `sd_tick` | 198,288 | 0.881% |
| `memcpy` | 192,845 | 0.857% |
| `cy_sustain` | 186,864 | 0.830% |
| `split_upper` | 150,243 | 0.668% |
| `d9_emit_block` | 147,814 | 0.657% |
| `d9_render_clap` | 146,154 | 0.650% |
| `cb_run` | 130,018 | 0.578% |
| `settled_output` | 127,459 | 0.566% |
| `lane_meter` | 103,601 | 0.460% |
| `hp1_run` | 100,314 | 0.446% |
| `voice_run` | 90,351 | 0.402% |
| `shaper` | 85,160 | 0.378% |
| `dl_tap` | 76,191 | 0.339% |

Flash misses: **18,234**. Top lines (multiple names mean ambiguous ownership):

| 64-byte line | Misses | Overlapping functions |
|---|---:|---|
| `0x2060580` | 104 | original_voice_gain_prepare |
| `0x2010580` | 103 | original_fma_compact_bits |
| `0x2020380` | 87 | render_peer_chicago, retire_peer_chicago |
| `0x200d380` | 76 | core2_fx, core2_jobs |
| `0x200cc80` | 68 | run_job |
| `0x20201c0` | 61 | mix_targets |
| `0x2020180` | 60 | mix_909_in_place, mix_targets |
| `0x2020e00` | 59 | drum808_render_st_masked |
| `0x2020000` | 59 | d9_render_st_masked |
| `0x200c940` | 59 | run_job |
| `0x2021000` | 59 | kit_sends, original_miami_backend_status |
| `0x200c900` | 59 | run_job |
| `0x20871c0` | 59 | [controller_XIP_unsymbolized] |
| `0x201b1c0` | 59 | cl_tick, hp1_run, ma_tick |
| `0x200c980` | 59 | run_job |

## Precisely identified polling bodies

| Body | CPU0 share | CPU1 share | Scope |
|---|---:|---:|---|
| `s1_main_ready_poll_body` | 1.7027% | 0.0000% | Main-core ready polling. Callee busy/sync/timer costs are excluded. |
| `s1_worker_backpressure_body` | 0.0000% | 0.0126% | Worker release-window polling plus the normal check on every tile; sync callee excluded. |
| `lcd_wait_body` | 2.9566% | 0.0000% | Display completion polling, distinct from audio peer waiting. |

`plat_cpu2_busy`, `plat_cpu2_sync`, timer reads, and `plat_cpu2_wait` are separately counted in the full JSON. Their caller context cannot be recovered from a flat profile, so they are not all assigned to the S1 loop.

## Limits

- Flat, exclusive weighted-PC profile; no caller stack or inclusive function attribution.
- CPU0 records pre-step PC; CPU1 records its current PC after that step, using the same elapsed quantum count.
- The unmodified profiler tests the requested window between 20,000-step chunks. Exact observed endpoints are absent.
- Only permanent SRAM PCs are normalized by hot_delta here; lease_delta=0 means the retired lease executes its XIP image.
- The app ELF has no DWARF line table. Instruction PCs are exact; C source lines are not automatically inferred.
- Controller XIP samples are identified by the staged image's header/address range, not credited as idle or removable work.
- Flash line histograms combine instruction-fetch and read32-data misses. A 64-byte line can span multiple symbols.
- Cache-line overlap labels do not prove which byte caused a miss; ambiguous lines are not fractionally allocated.
- Final guard count is one and full_drum_tails is false. Guard onset within/before the window is unknown.
- No DMA witness was recorded. Profiling changes stepping; these totals cannot qualify a callback deadline or physical hardware.
