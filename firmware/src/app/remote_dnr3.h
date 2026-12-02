/* SPDX-License-Identifier: GPL-3.0-only */
/* DNR3 Remote protocol (REMOTE-FW-PROTOCOL v3.0): the firmware's entry points. The platform (usb.c on
 * the device, the host harness or the web emulator) supplies remote_dnr3_out(). */
#pragma once
#include <stdint.h>

/* 1: the firmware answers DNR3. host/x0x_host.c and x0x.c turn it on before ui.c; other units that
 * pull ui.c or editor.c alone (host fixtures) keep it off and need no remote_dnr3.c. */
#ifndef X0X_REMOTE_DNR3
#define X0X_REMOTE_DNR3 0
#endif

/* SMK-37 device builds: the code is in FL_FDATA (remote_dnr3.c RD_IN_FDATA); every entry is the one
 * app-side call remote_dnr3_call (which: 0 frame, 1 tick, 2 touch, 3 an edit: ui.c dirty_touch, 4 editor.c service). */
#if X0X_REMOTE_DNR3 && BOARD_SMK37 && !defined(X0X_HOST)
#define REMOTE_DNR3_FDATA 1
int remote_dnr3_call(int which, uint32_t a, uint32_t b);
#define remote_dnr3_frame(p, n) remote_dnr3_call(0, (uint32_t)(uintptr_t)(p), (n))
#define remote_dnr3_tick(now) ((void)remote_dnr3_call(1, (now), 0))
#define remote_touch(kind, at) ((void)remote_dnr3_call(2, (uint32_t)(kind), (at)))
/* editor.c ed_service: service the pending USB DNR3 frame before WATCH. 0: no
 * frame for the editor (DNR3 handled or waiting); else DNR3 is off or this is an editor/OTA frame. */
#define remote_dnr3_service() remote_dnr3_call(4, 0, 0)
#else
#define REMOTE_DNR3_FDATA 0
int remote_dnr3_frame(const uint8_t *p, uint32_t n);    /* p: a SysEx frame without F0/F7. 0 handled, -1 not DNR */
void remote_dnr3_tick(uint32_t now_ms);                 /* main loop: lease, revision, notifications */
void remote_touch(int kind, uint32_t at);
#define remote_touch_pref(r) remote_touch(0, (uint32_t)(r)->kind | (uint32_t)(r)->a << 8 | \
                                          (uint32_t)(r)->b << 16 | (uint32_t)(r)->c << 24)
#define remote_touch_edit(part) remote_touch(1, (uint32_t)(part) | 0x7F7F00u)
#endif
#if REMOTE_DNR3_FDATA
int remote_dnr3_out(const uint8_t *frame, uint32_t n); /* returns whether the lease's transport accepted the frame */
#else
void remote_dnr3_out(const uint8_t *frame, uint32_t n); /* host and web emulator: send one frame F0 .. F7 */
#endif
/* firmware: a state change (main loop only). kind = NOTIFY kind, at = its address, one byte each from
 * bit 0 (0 PARAM: kind,a,b,c, a pref_t; 1 STEP: part,pat,step; 127 = any); REMOTE_TOUCH_ALL: everything,
 * the Remote re-reads. Rev bumps once per main-loop pass however many sites touch. */
#define REMOTE_TOUCH_ALL 127
