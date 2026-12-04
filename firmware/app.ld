/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 Leo Kuroshita (@kurogedelic), Hügelton Instruments */
/* Felucca memory map.
 * Code + constants execute in place from XIP (app.bin offset 0 = 0x02000120).
 * 0x01C00000..0x01C01800 holds .ram_text (code that must run while the flash
 * is busy: the flash driver) and .c1_text (the second core's loop).
 * 0x01C01800..0x01C07F00 is the SMK-37's Bluetooth controller image RAM (hal/x0x_ble_abi.h);
 * RAMHOT: copied Synth One prepared-voice code, executable only when it adjoins the
 * checked Bluetooth controller. Its original bytes are also the XIP fallback.
 * RAM  : .data/.bss (96 KiB). Core 1's mailbox (fm1_c1_mb, 64-byte aligned) opens .data at the RAM
 *        start (a zero image copied at boot like the rest of .data): in .bss its alignment left a 60-byte hole.
 * POOL : big zero-initialised buffers (FX lines, canvases), section .pool
 * C1STK: core 1's user and exception stacks (fm1_cpu1.S), below core 0's stack guard: not in
 *        RAM (.bss) any more, and an overflow runs into the unused pool tail, not into .data.
 * XPOOL: 9 KiB of the old main stack, above C1STK: the audio jobs' buffers either core writes
 *        (section .xpool, zeroed at boot). Core 1 may not write core 0's stacks (fm1_guard.h).
 * STACKS with 256-byte guard bands; NOINIT survives resets and UBOOT entry.
 * BLERAM: the Bluetooth mailbox and the app's BLE host (section .ble_ram, not cleared).
 * 0x01C7FD50.. is reserved: boot_info, boot-state mailbox, vector table.
 * XDATA: flash 0xAD000..0xAEFFF (FL_XDATA, plain XIP window): a 16 B header, then the FONT_S/M/XS/B
 *        bitmaps. Not part of app.bin: tools/build.py writes it as xdata.bin, installed by the loader. */
MEMORY
{
    XIP    (rx)  : ORIGIN = 0x02000120, LENGTH = 0x8DFBC
    RAMTEXT (rwx): ORIGIN = 0x01C00000, LENGTH = 0x1800
    /* The exact tanh table uses 0x1100 bytes of former guarded capacity.
     * The bounded 8192-byte canvas tape returns 0x780 pool bytes to code.
     * In-place 909 sends and the tape's unused DMA suffix return 0xA00
     * ordinary RAM bytes. Packed BREAK checkpoints and a six-row raster
     * return another 0x1AC0 pool bytes. Sharing the transient delay
     * migration bank returns 0x840 more, with 40 B left in the pool.
     * Both stack boundaries stay fixed. */
    RAMHOT (rx)  : ORIGIN = 0x01C08000, LENGTH = 0xC800
    DLYREG (rw)  : ORIGIN = 0x01C08000, LENGTH = 0x332C0
    STATUS (rw)  : ORIGIN = 0x01C3B2C0, LENGTH = 0x40
    RAM    (rw)  : ORIGIN = 0x01C3B300, LENGTH = 0x18600
    POOL   (rw)  : ORIGIN = 0x01C53900, LENGTH = 0x20700
    C1STK  (rw)  : ORIGIN = 0x01C74000, LENGTH = 0x1200
    XPOOL  (rw)  : ORIGIN = 0x01C75200, LENGTH = 0x2400
    NOINIT (rw)  : ORIGIN = 0x01C7C000, LENGTH = 0x400
    BLERAM (rw)  : ORIGIN = 0x01C7C400, LENGTH = 0x1000
    XDATA  (r)   : ORIGIN = 0x020A9000, LENGTH = 0x2000
    FTCONST (r)  : ORIGIN = 0x020FA590, LENGTH = 0xA70
    FTNAMES (r)  : ORIGIN = 0x02097C20, LENGTH = 0x570
    APP_TAIL (r) : ORIGIN = 0x02097000, LENGTH = 0x520
}
SECTIONS
{
    .text : {
        KEEP(*(.text.crt0))
        . = ALIGN(64);
        _s1_hot_load = .;
        *(.text.voice_run_prepared .text.s1u_env_step .text.s1u_ladder_a .text.fm_expf .text.fm_exp2_nf .text.fm_floorf

          .text.fm_exp2f .text.fm_log2f .text.s1u_comp_st .text.s1u_comp_st_refresh .text.s1u_comp_st_advance .text.s1u_comp_pair_refresh .text.s1u_comp_pair_advance .text.s1u_ladder .text.voice_run_prepared_edge .text.voice_update_prepared_controls
          .text.d9_bus .text.d9_emit_block .text.d9_env_exp .text.d9_noise_span .text.d9_render
          .text.d9_render_clap .text.d9_render_sd .text.d9_shape_other .text.d9_tanh .text.d9_tom_stick
          .text.d9_tom_sweep_three .text.d9_tom_finish_tile .text.d9_warm .text.memcpy .text.master_process_st
          .text.d9_tom_seed_partial .text.d9_tom_add_partial
          .text.djf_gsmooth .text.djf_tick .text.fm_db2lin .text.soft_knee .text.fx_reverb
          .text.master_process_st_scalar .text.master_comp_pass .text.master_djf_volume_pass .text.master_output_pass
          .text.s1u_lfo_tick .text.s1u_comp .text.original_chicago_voice_span_guarded .text.voice_run_prepared_steady_edge .text.voice_run_prepared_block
         )
        *(.text.d9_exp_small)
        *(.text.ima_precomputed_decode)
        *(.text.d9_biquad_tick)
        *(.text.d9_env_anchor)
        *(.text.d9_env_tick)
        *(.text.d9_rim_ring)
        *(.text.d9_ceil)
        *(.text.d9_biquad_reset)
        *(.text.d9_env_set)
        *(.text.fm_sin_pi .text.fm_tanhf .text.fm_tanf .text.x0x_glide_block .text.d8_render_guarded
          .text.fm1_audio_irq_body .text.render_sub)
        *(.text.s1_setup_sram.*)
        *(.text.s1_generic_sram.* .text.fm_cosf .text.fm_wrap_pi)
        *(.text.chicago_schedule_sram.*)
        *(.text.realtime_control_sram.*)
        . = ALIGN(4);
        *(.text.busfx_apply)
        *(.text.uac_tap)
        *(.text.uac_out_mix)
        *(.text.uac_render_start)
        *(.text.fm_tanhf)
        *(.text.plat_cpu2_wait)
        *(.text.plat_cpu2_run)
        *(.text.fm1_delay_lease_end)
        *(.text.fm1_delay_limit)
        *(.text.fm1_cpu1_hold)
        *(.text.plat_cpu2_busy)
        *(.text.uac_s16)
        *(.text.fm1_cpu1_halt)
        *(.text.fm1__dbg_unlock)
        *(.text.fm1__dbg_lock)
        *(.text.irq_save)
        *(.text.ua_fill)
        *(.text.plat_ms)
        *(.text.plat_master)
        *(.text.irq_restore)
        *(.text.plat_cpu2_sync)
        /* Synth One's renderer and worker remain executable after the delay
         * lease retires. Their direct callees share this permanent island;
         * the two idle roots retain explicit lease-aware indirect entries. */
        *(.text.render_permanent.*)
        *(.text.split_lfo_active)
        *(.text.finish_room_span)
        *(.text.dly_retime)
        *(.text.dly_move)
        *(.text.phaser_ch)
        *(.text.dly_resample)
        *(.text.s1u_autopan)
        *(.text.s1u_phaser_run .text.s1u_phaser_fixed)
        *(.text.dly_partition)
        *(.text.dly_layout)
        *(.text.memset)
        *(.text.split_lfo_tick)
        *(.text.bass_claim_peer)
        *(.text.prepared_serial_plan)
        *(.text.lfo10 .text.lfo10_code)
        *(.text.lfo01 .text.lfo01_code)
        *(.text.memcmp)
        *(.text.fm_powf)
        *(.text.voice_clear)
        *(.text.fm_sinf)
        *(.text.dly_length)
        *(.text.plat_ticks24)
        /* Shared relative-call closure for the named render profile. */
        *(.text.bfx_flt_shape .text.bfx_flt_shape.*)
        *(.text.tape_after_fx .text.tape_after_fx.*)
        . = ALIGN(4);
        _s1_hot_load_end = .;
        *(.text.delay_lease.*)
        /* Delay-backed placement */
        *(.text.midi_in)
        *(.text.drain)
        /* Shared event helpers must relocate with their direct-call owners. */
        *(.text.mod_apply)
        *(.text.live_rec_legato .text.live_rec_accept)
        *(.text.brk_preview_interrupt)
        *(.text.original_sound_bend_id .text.original_sound_bend_id.*)
        *(.text.original_chicago_backend_init_compact)
        *(.text.original_chicago_voice_compile)
        *(.text.original_miami_backend_init)
        *(.text.seq_rec_bass)
        *(.text.original_fma_finite_bits_reference)
        *(.text.original_fma_compact_bits)
        *(.text.s1pack_read .text.s1pack_read_split .text.s1_part_read)
        *(.text.arp_adopt .text.arp_tempo)
        *(.text.chi_col_*)
        *(.text.original_miami_voice_compile)
        *(.text.bass_preset_boundary_voice)
        *(.text.s1_part_note)
        *(.text.apply_param)
        *(.text.original_chicago_control_owner_edit)
        *(.text.drum909_set)
        *(.text.live_key_drain)
        *(.text.bass_sound_tag_decode)
        *(.text.bass_note_capture)
        *(.text.seq_bass_chord_set)
        *(.text.original_runtime_init)
        *(.text.s1c_stop)
        *(.text.voice_release)
        *(.text.fxbus_set)
        *(.text.original_chicago_program_routing)
        *(.text.juno6_set)
        *(.text.early_chicago_path)
        *(.text.original_chicago_scheduler_note)
        *(.text.bass_sound_tag_encode)
        *(.text.load_init)
        *(.text.emit)
        *(.text.arp_boundary)
        *(.text.original_miami_control_owner_edit)
        *(.text.note_lock_restore)
        *(.text.original_sound_init)
        *(.text.s1_patch_boundary)
        *(.text.original_sound_valid)
        *(.text.rate)
        *(.text.drum808_param)
        *(.text.original_chicago_allocator_acquire)
        *(.text.put.[0-9]*)
        *(.text.brk_midi_drain)
        *(.text.set_pot)
        *(.text.original_chicago_allocator_reset_lists)
        *(.text.original_chicago_tuning_target)
        *(.text.chicago_fast32_lookup)
        *(.text.original_runtime_key)
        *(.text.original_chicago_allocator_note_off)
        *(.text.brk_link_end)
        *(.text.original_miami_selected_voice_init)
        *(.text.bfx_snapshot)
        *(.text.d8_exp2_cr)
        *(.text.cv_fma)
        *(.text.seq_rec_bass_end)
        *(.text.smc_spill_put)
        *(.text.seq_rec_step)
        *(.text.original_chicago_allocator_spawn)
        *(.text.juno6_note_on)
        *(.text.engine_arp_block_encode)
        *(.text.original_runtime_arp_config)
        *(.text.original_sound_value)
        *(.text.original_chicago_allocator_bind)
        *(.text.d9_shape_prep)
        *(.text.original_rec_recover_off)
        *(.text.x0x_pot_exp_value)
        *(.text.original_miami_program_set)
        *(.text.engine_arp_block_decode)
        *(.text.attach)
        *(.text.mot_apply)
        *(.text.original_chicago_program_set)
        *(.text.mot_base)
        *(.text.original_runtime_all_off)
        *(.text.d9_biquad_set)
        *(.text.bfx_send_shape)
        *(.text.apply_base)
        *(.text.comp_coefs)
        *(.text.bass_tagged_cell_validate)
        *(.text.master_set)
        *(.text.arp_clock)
        *(.text.s1_part_param)
        *(.text.original_chicago_output_init_routing)
        *(.text.next_pos)
        *(.text.master_comp1_pots)
        *(.text.engine_bass_note_validate)
        *(.text.chicago_arp_control_prepare)
        *(.text.seq_bass_chord_get)
        *(.text.s1_part_program)
        *(.text.arp_params)
        *(.text.original_rec_cancel_cut)
        *(.text.original_runtime_release_source)
        *(.text.original_runtime_cut_source)
        *(.text.original_pw_width)
        *(.text.s1c_front_set)
        *(.text.parameter)
        *(.text.original_miami_output_apply)
        *(.text.original_runtime_param)
        *(.text.original_chicago_backend_retire)
        *(.text.motion_tick)
        *(.text.original_chicago_packed_lookup)
        *(.text.x0x_pan_gains)
        *(.text.motion_release)
        *(.text.filt_coefs)
        *(.text.brk_local_event)
        *(.text.original_chicago_allocator_physical)
        *(.text.bass_slot_q8)
        *(.text.juno6_init)
        *(.text.perf_apply)
        *(.text.fx_retime)
        *(.text.d8_kspec)
        *(.text.original_sound_adopt_legacy_cell)
        *(.text.arp_hold)
        *(.text.original_sound_control_value)
        *(.text.original_chicago_program_init)
        *(.text.original_miami_program_init)
        *(.text.engine_arp_step_frames)
        *(.text.original_chicago_backend_note)
        *(.text.to_base)
        *(.text.seq_until_event)
        *(.text.runtime_note)
        *(.text.bass_midi_flush)
        *(.text.original_sound_set)
        *(.text.original_chicago_fx2_compact_init)
        *(.text.original_chicago_fx2_compact_active_bypass)
        *(.text.original_chicago_scheduler_damper)
        *(.text.fx_comp_prep)
        *(.text.d8_pmap_at)
        *(.text.seq_step_q8)
        *(.text.seq_rec_skip)
        *(.text.original_chicago_scheduler_bind)
        *(.text.original_chicago_backend_set)
        *(.text.motion_bank_change)
        *(.text.held_chicago_first)
        *(.text.x0x_glide_block)
        *(.text.s1_part_apply_cell)
        *(.text.original_miami_backend_note_on)
        *(.text.original_chicago_allocator_release)
        *(.text.live_off)
        *(.text.original_chicago_mp4_init)
        *(.text.original_chicago_allocator_finish_disable)
        *(.text.miami_decimator_adapter_set)
        *(.text.juno6_chorus_set)
        *(.text.break_decode_before_synth)
        *(.text.original_runtime_retire)
        *(.text.d9_pot_value)
        *(.text.program_valid)
        *(.text.original_sound_display_byte)
        *(.text.drum909_all_off)
        *(.text.brk_src_slice)
        *(.text.seq_bass_sound_clear)
        *(.text.original_chicago_fx2_wrapper_supports)
        *(.text.original_chicago_drive_set)
        *(.text.original_sound_param)
        *(.text.original_chicago_allocator_clear_keys)
        *(.text.s1_part_all_off)
        *(.text.original_miami_program_native)
        *(.text.original_chicago_program_native)
        *(.text.s1c_attach_delay_scratch)
        *(.text.original_miami_backend_set_macro)
        *(.text.motion_bank_retag)
        *(.text.vv_remove)
        *(.text.s1p_sym)
        *(.text.pot_value)
        *(.text.original_xmod_coefficient)
        *(.text.original_miami_control_owner_block_prepare)
        *(.text.breaks_preview_restore)
        *(.text.smc_is_solo_release)
        *(.text.original_prepare_all)
        *(.text.brk_mute_boundary)
        *(.text.valid)
        *(.text.rate_time)
        *(.text.original_sound_s1_set)
        *(.text.original_miami_selected_voice_request_kind)
        *(.text.original_chicago_scheduler_prepare)
        *(.text.juno6_chorus_init)
        *(.text.s1p_eg)
        *(.text.request_play)
        *(.text.master_djf_pots)
        *(.text.hv_remove)
        *(.text.s1c_front_clamp)
        *(.text.put)
        *(.text.original_miami_backend_note_off)
        *(.text.motion_value)
        *(.text.s1_part_bind_delay_scratch)
        *(.text.bass_slide_midi_off)
        *(.text.bass_release)
        *(.text.vv_append)
        *(.text.valid_bpm)
        *(.text.tempo_valid)
        *(.text.release_record)
        *(.text.kit_apply)
        *(.text.juno6_note_off)
        *(.text.swing_q8)
        *(.text.seq_part_len)
        *(.text.s1p_get)
        *(.text.request)
        *(.text.original_sound_is_performance.[0-9]*)
        *(.text.original_sound_engine_id)
        *(.text.original_sound_centered)
        *(.text.engine_arp_cfg_default)
        *(.text.completed)
        *(.text.chi_live_note_off)
        *(.text.separate_from_arena)
        *(.text.original_chicago_backend_all_off)
        *(.text.miami_decimator_adapter_init)
        *(.text.d9_smp_rate)
        *(.text.canonical.[0-9]*)
        *(.text.breaks_set)
        *(.text.part_rate)
        *(.text.original_chicago_allocator_cleanup_voices)
        *(.text.original_chicago_allocator_cleanup_held)
        *(.text.fm_tanf)
        *(.text.d9_rim_retune)
        *(.text.original_miami_backend_all_off)
        *(.text.midi_hz)
        *(.text.hv_append)
        *(.text.seq_bass_poly)
        *(.text.s1p_counts)
        *(.text.turnOffLastNotes)
        *(.text.seq_stop)
        *(.text.seq_clock_waiting)
        *(.text.quantize)
        *(.text.plan_pick)
        *(.text.fm1_irq_mask_restore)
        *(.text.breaks_slice_hold)
        *(.text.original_sound_factory_source)
        *(.text.original_sound_factories)
        *(.text.copy_physical)
        *(.text.breaks_bend)
        *(.text.thresh_db)
        *(.text.original_chicago_fx2_wrapper_tempo)
        *(.text.original_chicago_allocator_all_notes_off)
        *(.text.note_lock_stop)
        *(.text.juno6_all_off)
        *(.text.bleh_notifying)
        *(.text.seq_rec_cancel)
        *(.text.release_ms)
        *(.text.live_held)
        *(.text.fxbus_set_bpm)
        *(.text.fm1_irq_mask_save)
        *(.text.breaks_slice_on)
        *(.text.attack_ms)
        *(.text.S1Sequencer_reset)
        *(.text.s1p_table)
        *(.text.quantize.[0-9]*)
        *(.text.original_sound_edit_mask)
        *(.text.original_runtime_arp_clock)
        *(.text.unit_control.[0-9]*)
        *(.text.smk_apc_transport_led_set)
        *(.text.s1_part_init)
        *(.text.passive)
        *(.text.original_sound_count)
        *(.text.d9_spec)
        *(.text.bass_preset_boundary)
        *(.text.S1Sequencer_setStep)
        *(.text.voice_to_free)
        *(.text.track_sound)
        *(.text.s1p_nth)
        *(.text.rng_next)
        *(.text.held_to_free)
        *(.text.d9_curve)
        *(.text.bass_release_all)
        *(.text.s1_cell_program)
        *(.text.pump_db)
        *(.text.original_sound_s1_program)
        *(.text.makeup_db)
        *(.text.coef_ms)
        *(.text.bpart)
        *(.text.s1p_le)
        *(.text.fl.[0-9]*)
        *(.text.canonical)
        *(.text.runtime_result)
        *(.text.original_master_init)
        *(.text.original_fixed_fx_init)
        *(.text.native)
        *(.text.dpart)
        *(.text.smc_relative)
        *(.text.sign16)
        *(.text.s1_part_bind)
        *(.text.original_sound_put_mask)
        *(.text.original_fast_fmaf)
        *(.text.d8_pow)
        *(.text.bass_and_brk_stop)
        *(.text.smc_ble_role_get)
        *(.text.sign8)
        *(.text.bipolar)
        *(.text.S1Sequencer_init)
        *(.text.miami_decimator_stage_step)
        *(.text.voice_cleanup)
        *(.text.smk_ck_midi_stop)
        *(.text.s1_part_programs)
        *(.text.note_off)
        *(.text.midi)
        *(.text.finish_disable)
        *(.text.dict_f)
        *(.text.arp_clamp)
        *(.text.smk_clip_mode_on)
        *(.text.fm_minf)
        *(.text.fabs_)
        *(.text.current_velocity)
        *(.text.plat_cq_unlock)
        *(.text.midi_note_off)
        *(.text.request_start)
        *(.text.plat_cq_lock)
        *(.text.original_master_mute)
        *(.text.held_cleanup)
        *(.text.breaks_sync_input)
        *(.text.shape.*)
        *(.text.bank_block)
        *(.text.bank_quiet_four)
        *(.text.cb_run)
        *(.text.cp_run)
        *(.text.cy_body)
        *(.text.cy_sustain)
        *(.text.d8_tom_body_guarded)
        *(.text.d8_render_guarded.*)
        *(.text.fm1_input_tick)
        *(.text.fx_delay)
        *(.text.uac_service)
        *(.text.smk__key_event)
        *(.text.smk__pad)
        *(.text.fm1_t5w_check)
        *(.text.smk__padq)
        *(.text.fm1_t5w_begin)
        *(.text.fm1_t5w_repair)
        *(.text.dl_tap)
        *(.text.fx_comp_settled_zero)
        *(.text.sie_rd)
        *(.text.sie_wr)
        *(.text.fm1_t5w_end)
        *(.text.smk_curve)
        *(.text.fx_comp_gr)
        *(.text.fm1_t5w_close)
        *(.text.fx_psin)
        *(.text.sat12_store)
        *(.text.fm1_ticks)
        *(.text.voice_run_generic)
        *(.text.breaks_render)
        *(.text.bass_render_job)
        *(.text.fire_trigger)
        *(.text.silent_advance)
        *(.text.silent_eligible)
        *(.text.drum808_metal_prepare)
        *(.text.breaks_render_main)
        *(.text.drum808_finish_rest)
        *(.text.voice_start_on)
        *(.text.perf_sync)
        *(.text.shape)
        *(.text.kit_mono_909)
        *(.text.drum808_active)
        *(.text.rev_fetch)
        *(.text.d9_render_st_masked)
        *(.text.mix_909_in_place)
        *(.text.mix_targets)
        *(.text.render_peer_chicago)
        *(.text.retire_peer_chicago)
        *(.text.mix_settled_bass)
        *(.text.mix_gain_factor)
        *(.text.engine_bass_preset_pending)
        *(.text.bfx_shape)
        *(.text.mix_808)
        *(.text.bass_303_accent_makeup)
        *(.text.d808_body_run)
        *(.text.chicago_early_b_ok)
        *(.text.break_decode_early)
        *(.text.breaks_silent)
        *(.text.slice_start)
        *(.text.body_wait)
        *(.text.drum808_pan_settle)
        *(.text.c1_take_over)
        *(.text.add_glide)
        *(.text.stage_wait)
        *(.text.drum909_active)
        *(.text.brk_inc)
        *(.text.scale_glide)
        *(.text.drum808_render_st_masked)
        *(.text.drum808_render_st_lanes)
        *(.text.trailing_quiet)
        *(.text.original_miami_backend_voice_active)
        *(.text.original_chicago_backend_active)
        *(.text.perf_release)
        *(.text.original_runtime_owned)
        *(.text.kit_sends)
        *(.text.original_miami_backend_status)
        *(.text.fm_wrap_pi)
        *(.text.gate_update)
        *(.text.brk_weight_at)
        *(.text.original_runtime_s1_early_ok)
        *(.text.zero_bytes)
        *(.text.perf_push)
        *(.text.meter)
        *(.text.s1u_sin)
        *(.text.fm_cosf)
        *(.text.drum909_pan_settle)
        *(.text.job_cost)
        *(.text.clock_trigger)
        *(.text.s1_part_active)
        *(.text.perf_top)
        *(.text.brk_rand_u)
        *(.text.breaks_bank)
        *(.text.arp_engaged)
        *(.text.seq_part_mask)
        *(.text.drum909_render_engine_st_zeroed)
        *(.text.breaks_count)
        *(.text.seq_part_muted)
        *(.text.bank_slot_c)
        *(.text.juno6_active)
        *(.text.s1c_split_enable)
        *(.text.fm_clampf)
        *(.text.brk_rand)
        *(.text.smc_audible_drums)
        *(.text.drum909_advance_noise)
        *(.text.seq_tempo)
        *(.text.plat_midi_passed)
        *(.text.brk_side_slot_c)
        *(.text.rev_next)
        *(.text.glide_set)
        *(.text.guard_apply)
        *(.text.bass_tag_set)
        *(.text.bass_identity_check)
        /* Shared relative-call closure for the named render profile. */
        *(.text.arp_store .text.arp_store.*)
        *(.text.bass_cell_preset .text.bass_cell_preset.*)
        *(.text.bass_request_snapshot .text.bass_request_snapshot.*)
        *(.text.brk_any_slice .text.brk_any_slice.*)
        *(.text.engine_bass_sound_bank .text.engine_bass_sound_bank.*)
        *(.text.fx_comp_zero_words .text.fx_comp_zero_words.*)
        *(.text.live_key_context_retire .text.live_key_context_retire.*)
        *(.text.mod_param .text.mod_param.*)
        *(.text.original_motion_performance .text.original_motion_performance.*)
        *(.text.rec_ev_put .text.rec_ev_put.*)
        *(.text.request_continue .text.request_continue.*)
        *(.text.s1_patch_replaced .text.s1_patch_replaced.*)
        *(.text.s_boff .text.s_boff.*)
        *(.text.valid_control .text.valid_control.*)
        . = ALIGN(4);
        _delay_lease_load_end = .;
        *(.text*) *(.rodata*) . = ALIGN(4); _etext = .;
    } > XIP
    _s1_hot_start = ORIGIN(RAMHOT);
    _s1_hot_limit = _s1_hot_start + (_s1_hot_load_end - _s1_hot_load);
    _delay_lease_exec_end = _s1_hot_limit + (_delay_lease_load_end - _s1_hot_load_end);
    _s1_hot_controller_end = 0x01C07EE0;
    _crt_status = ORIGIN(STATUS);
    ASSERT(_s1_hot_load_end - _s1_hot_load <= LENGTH(RAMHOT), "prepared voice code exceeds RAMHOT")
    /* The contiguous load/run offsets let lease code call permanent code.
     * Only the quiet prefix is executable; the storage keeps all 79,200 words. */
    .delay_ring _s1_hot_limit (NOLOAD) : {
        _delay_ring_start = .;
        KEEP(*(.delay_ring))
        _delay_ring_end = .;
    } > DLYREG
    ASSERT(SIZEOF(.delay_ring) == 158400, "global delay ring has changed size")
    ASSERT(_delay_lease_exec_end <= _delay_ring_end, "delay code exceeds the quiet ring")
    ASSERT(_delay_ring_end <= _crt_status, "global delay ring reaches CRT status")
    .audio_queued _delay_ring_end (NOLOAD) : { KEEP(*(.audio_queued)) } > DLYREG
    ASSERT(ADDR(.audio_queued) + SIZEOF(.audio_queued) <= _crt_status,
           "audio render buffer reaches CRT status")
    /* 1 KiB at the start of RAM that nothing uses: the Bluetooth start checks whether the radio writes
     * there (src/ble.c ble_sink_*). The RAM code starts after it. */
    .ram_sink (NOLOAD) : { _ram_sink = .; . += 0x400; _ram_sink_end = .; } > RAMTEXT
    .ram_text : { _rt_start = .; KEEP(*(.ram_text*)) . = ALIGN(4); } > RAMTEXT AT > XIP
    _rt_load = LOADADDR(.ram_text);
    .c1_text : { _c1_start = .; KEEP(*(.c1_text*)) . = ALIGN(4); _c1_end = .; } > RAMTEXT AT > XIP
    _c1_load = LOADADDR(.c1_text);
    _rt_end = _c1_end;                  /* the guard's RAM code window covers both */
    .data : { . = ALIGN(4); _data_start = .; KEEP(*(.bss.fm1_c1_mb)) *(.data*) *(.sdata*) . = ALIGN(4); _data_end = .; } > RAM AT > XIP
    _data_load = LOADADDR(.data);
    .c1stack (NOLOAD) : { *(.bss.c1stack) } > C1STK
    .bss (NOLOAD) : { _bss_start = .; *(.bss*) *(.sbss*) *(COMMON) . = ALIGN(4); _bss_end = .; } > RAM
    .pool (NOLOAD) : { _pool_start = .; *(.pool .pool.*) . = ALIGN(4); _pool_end = .; } > POOL
    /* Only the legacy debug build owns this region. Normal builds may use the whole pool. */
    .pool_canary 0x01C72000 (NOLOAD) : { KEEP(*(.pool_canary)) } > POOL
    _pool_limit = SIZEOF(.pool_canary) == 0 ? ORIGIN(POOL) + LENGTH(POOL) : ADDR(.pool_canary);
    ASSERT(ORIGIN(POOL) + LENGTH(POOL) == ORIGIN(C1STK), "pool boundary disagrees with core 1 stack")
    ASSERT(_pool_end <= _pool_limit, "pool overlaps the RAM canary or core 1 stack")
    ASSERT(SIZEOF(.pool_canary) == 0 ||
           ADDR(.pool_canary) + SIZEOF(.pool_canary) == ORIGIN(C1STK), "RAM canary has the wrong span")
    .xpool (NOLOAD) : { _xpool_start = .; *(.xpool*) . = ALIGN(4); _xpool_end = .; } > XPOOL
    .noinit (NOLOAD) : { *(.noinit*) } > NOINIT
    .ble_ram (NOLOAD) : { . = ALIGN(64); *(.ble_ram*) } > BLERAM
    ASSERT(_c1_end <= 0x01C01800, "RAM code reaches the Bluetooth controller RAM")
    /* main user stack 10,496 B (was 24,320; 4,608 B went to C1STK and 9,216 B to XPOOL;
     * fm1-emu PERF TEST peak 4,520 B) */
    _guard0 = 0x01C77600; _ustack_lo = 0x01C77700; _ustack_top = 0x01C7A000;
    ASSERT(_c1_sstack_top <= ORIGIN(XPOOL), "core 1's stacks reach XPOOL")
    ASSERT(_xpool_end <= _guard0, "XPOOL reaches core 0's stack guard")
    _guard1 = 0x01C7A000; _sstack_lo = 0x01C7A100; _sstack_top = 0x01C7C000;
    .xdata : { _xdata_start = .; KEEP(*(.xdata.0hdr)) KEEP(*(.xdata.font)) _xdata_end = .; } > XDATA
    ASSERT(_xdata_start == 0x020A9000, "XDATA must start at flash 0xAD000 (fm1_flash_map.h FL_XDATA_LO)")
    /* FITTAB at 0xFE000 has the legacy fit prefix, then the extension header at +0x580. */
    .fittab_const : { *(.fittab_const.dictionary) *(.fittab_const.chicago) *(.fittab_const.miami) } > FTCONST
    ASSERT(ADDR(.fittab_const) == 0x020FA590, "FITTAB const address")
    ASSERT(SIZEOF(.fittab_const) == 0 || SIZEOF(.fittab_const) == 2485 ||
           SIZEOF(.fittab_const) == 3393, "FITTAB const span")
    /* The in-app clone spends the placeholder fit entries on factory names. */
    .fittab_names : {
        *(.fittab_names.compact_miami_name_offsets)
        *(.fittab_names.original_chicago_factory_names)
        *(.fittab_names.compact_miami_names)
    } > FTNAMES
    ASSERT(SIZEOF(.fittab_names) == 0 || SIZEOF(.fittab_names) == 1278, "FITTAB name span")
    /* Encrypted app.bin bytes between the SMK-37 controller and cfg_tool.bin. */
    .app_tail : { *(.app_tail.*) } > APP_TAIL
    /* SMK-37 Elite / Pro: the DNR3 Remote code (app/remote_dnr3.c) in FL_FDATA, flash 0xB9000..0xBAFFF at
     * FL_FDATA_SIZE 0x2000 (fm1_flash_map.h), the end of sample slot 3 in FL_SMPV. Not in app.bin and not in the XIP
     * region: tools/build.py extracts it to fdata.bin (type 103) for the update loader (ldr_fdata). The
     * address is checked against FL_FDATA_LO by tools/build.py. Header first, trailer last. */
    .dnr3 0x020B5000 : AT(0x020B5000) {
        __dnr3_start = .;
        KEEP(*(.dnr3_hdr))
        *(.dnr3_text*) *(.dnr3_rodata*)
        . = ALIGN(4);
        KEEP(*(.dnr3_trailer))
        __dnr3_end = .;
    }
    ASSERT(__dnr3_end <= 0x020B7000, "DNR3 overflows FL_FDATA (flash 0xBB000)")
    /DISCARD/ : { *(.comment) *(.note*) }
}
