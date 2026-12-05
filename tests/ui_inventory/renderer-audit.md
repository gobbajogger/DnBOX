# Renderer reachability at PR #1039 baseline

The frozen `b938cb6fb2b43c20cec40de0c0ed1eda912ff9fe` host inventory
discovered 164 entries and observed 112 across 1,705 frames. When an entry
has multiple preprocessor bodies, each body now has its own stable ID. The
specialized replays below use the same firmware baseline and distinguish
input-driven frames, fixture RAM, and source reachability.

| Evidence on this baseline | Newly observed IDs | Frame evidence |
| --- | ---: | --- |
| Production thin-tape host input | 20 | 16 keyboard and SMC input frames |
| Production thin-tape fixture RAM | 5 | One queued Clip Grid and all 17 Clip Keys field frames |
| Native recovery, calibration and startup | 7 | 42 recovery/calibration frames and 18 normal startup states |
| Injected Chicago lock recovery | 1 | Two Chicago frames. Painter elision changes 108 pixels inside the oscillator plot |
| Alternate builds | 5 | Striped SMC, nonfinal tape and the patch-disabled Synth One selector |

The primary walk and production-canvas replay together observed 137 of 164
IDs. The listed supplements document 13 more instances across different scopes.
The remaining 14 entries have source reachability dispositions below and stay
unobserved.

| Previously unobserved entries | Route and evidence |
| --- | --- |
| `fm1_fault`, `enter_uboot`, `safe_main`, `fm1_cstart`, `panel_setup`, `lcd_init` | `native_routes.py` runs these bodies with RAM board endpoints. The baseline replay produced 42 frames with 33 exact archive matches. `fm1_fault` is entered through the registered exception handler in `firmware/hal/fm1_irq.h`, and `fm1_cstart` is the reset assembly entry. The general screenshot runner only replays some display slices. |
| `fm1_main` | `startup_loop.py` exercises the native application loop with accepted emulated JEDEC, timed input, pending-sample recovery and RAM board endpoints. The baseline replay produced 18 named states with three exact archived splashes. |
| `smk_clip_grid_band@banded`, `smk_clip_lcd_draw@banded`, `ck_page_draw@banded` | The primary inventory extracted the full-canvas variants. The production canvas replay selects the banded grid and Clip Keys fields with explicit clip RAM. The existing `ui-clip-keys-render` replay independently compares the full and banded pixels in both palettes. |
| `cv_tape_replay`, `cv_tape_emit_slice`, `cv_tape_tiles`, `cv_tape_main_band`, `cv_tape_commit_header`, `cv_tape_commit_main`, `cv_tape_commit_main_band`, `cv_tape_commit_whole_main`, `cv_tape_commit_knob_scene`, `cv_tape_commit_knobs`, `cv_tape_full_hash`, `cv_tape_lcd_full`, `cv_tape_commit_full`, `cv_tape_commit_popup`, `cv_commit_main_band@banded` | The full-canvas walk compiles without tape. Banded tape routes are exercised by the production canvas replay, including the normal main frame, SMC full/knob overlays and the Clip Keys full strip. |
| `cv_tape_tiles@nonfinal` | The second body is under the alternate `!CV_TAPE_THIN` branch in `canvas_tape_replay.h`. `alternate-nonfinal-tape` reaches it on ordinary frames. |
| `smc_ui_strip_value@striped`, `smc_ui_grid@striped`, `smc_ui_grid_striped` | `smc_mixer.c` compiles these bodies with `X0X_UI_SMALL_CANVAS && !X0X_CANVAS_TAPE`. `alternate-striped` exercises this composition through an SMC fader message. |
| `draw_ask@banded`, `draw_help@banded`, `panel_foot`, `pat_glyph_row` | The host keyboard fixture drives SAVE+REC confirmation, a held TB-3PO button, a drum-MIX encoder turn and HOME after physically generating a bass pattern. The absent BREAK GEN route is also asserted. |
| `cv_integer_trace` | The tape rasterizer dispatches `CVT_TRACE` here. The full-canvas walker draws the graph from the owner's higher-level painter without that replay dispatch. |
| `draw_init_selector` | Compiled and invoked for the dry selector only with `!X0X_SYNTHONE_PATCH`. The normal Elite/Pro build enables the editor. `alternate-init-selector` exercises the selector separately. |
| `s1_panel_value`, `draw_s1_control` | Both belong to the compact editor under `X0X_S1C && X0X_SYNTHONE_PATCH`. The production canvas fixture reaches the editor via the physical sound selector. |
| `draw_wave_glyph` | A malformed sibling cutoff lock selects the fallback through the normal Chicago page. The `wave_fallback_frame.py` elision oracle checks the effect inside the oscillator plot, with the expected sibling value difference confined to its own cell. Ordinary factory cells and individually admitted previews pass the finite-domain checks in `native_routes.py`. The malformed case is fixture-RAM evidence. |
| `ui_position_badge`, `header_pattern_cue`, `matrix_row_hint`, `matrix_next_hint`, `lane`, `drum_strip_glyph`, `chance_native_knob`, `cv_blit_from` | No production invocation or address taken at this revision. `lane` also names fields and locals. The prior audit at `7befa2e8` covers most of these helpers. Current source still defines `chance_native_knob` but the BREAK knob strip uses the shared chance glyph. |
| `nav_arrow`, `header_pattern_badge`, `row_picture`, `dg_tail` | `nav_arrow` and `header_pattern_badge` are only called by the unused `header_pattern_cue`. `row_picture` is only called by the unused `matrix_row_hint`. `dg_tail` only has calls from the unused `drum_strip_glyph`. |
| `chance_draw_prepared` | The lexical path through the `CVT_CHANCE` replay branch exists, but only the uncalled `chance_native_knob` and the replay function itself can emit that command at this revision. The production BREAK painter selects the shared chance glyph. |
| `original_cell_value` | The generic footer would accept bass engine, preset and status refs. `describe_pages` places them in `V_PART`, where `draw_knobs` takes the bass matrix path and returns before the generic footer. `V_SEQ` uses `R_BPATSND`. No invocation was manufactured for this combination. |

Source dispositions leave renderer counts intact. The startup wrappers and
fixture-RAM renders establish host behavior in their stated scope. Independent
visual acceptance, exhaustive branch checks, and device qualification remain
open.
