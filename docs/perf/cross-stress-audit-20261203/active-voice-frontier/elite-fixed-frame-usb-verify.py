#!/usr/bin/env python3
"""Verify fixed USB ingress receipts for the pinned Elite six-note tape.

Exit 0: exact modeled ACK equality. Exit 2: valid pair without exact ACK
equality. Exit 1: malformed/incomplete evidence. No IRQ equivalence inferred.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

HZ_MS = 2_880_000
LO, HI = 4404 * HZ_MS, 4434 * HZ_MS
TAPE = [(ms * HZ_MS, bytes.fromhex(word)) for ms, word in (
    (4405, '913058'), (4408, '913458'), (4411, '913758'),
    (4414, '913b58'), (4417, '913e58'), (4420, '914158'))]


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def receipt(path, score_path, variant):
    source = path.read_bytes()
    windows, footers, rows = [], [], []
    for line in source.decode().splitlines():
        a = line.split(',')
        if a[0] == 'dnbox-elite-usb':
            rows.append(a[1:])
        elif a[0] == 'dnbox-elite-usb-window':
            windows.append(list(map(int, a[1:])))
        elif a[0] == 'dnbox-usb-fixed-final':
            footers.append(list(map(int, a[1:])))
    need(windows == [[variant, LO, HI, len(rows), 0]] and 0 < len(rows) <= 512,
         'expected one complete exact-window observer footer')
    need(len(footers) == 1 and len(footers[0]) == 5, 'missing/duplicate tape footer')
    now, total, released, pending, due = footers[0]
    need(now >= HI and total == released + pending and released >= 6 and pending >= 0
         and due == 0, 'incomplete fixed tape delivery')

    frames, sends, out, acks = [], [], [], []
    expected, inflight, queued = 0, [], []
    prev = LO
    for kind, tick_s, *args in rows:
        tick = int(tick_s)
        need(prev <= tick < HI, 'nonmonotone or out-of-window tick')
        prev = tick
        if kind == 'fix-send':
            requested, nominal, frame = map(int, args[:3])
            word = bytes.fromhex(args[3])
            need(len(args) == 4 and expected < len(TAPE)
                 and (requested, word) == TAPE[expected], 'changed tape word/time/order')
            need(nominal - HZ_MS < requested <= nominal <= tick,
                 'send was not in the first eligible nominal frame')
            expected += 1
            event = dict(tick=tick, requested=requested, nominal=nominal,
                         frame=frame, bytes=word.hex())
            sends.append(event)
            inflight.append(event)
        elif kind == 'fix-frame':
            nominal, frame, n = map(int, args)
            need(n == len(inflight) and all((x['tick'], x['nominal'], x['frame']) ==
                 (tick, nominal, frame) for x in inflight), 'invalid release count/frame')
            need(0 <= tick-nominal < HZ_MS, 'frame rebase/invalid overshoot')
            if frames:
                need((nominal, frame) == (frames[-1]['nominal'] + HZ_MS,
                     frames[-1]['frame'] + 1), 'nonconsecutive frame/nominal clock')
            else:
                need(nominal in (LO-HZ_MS, LO), 'leading part of window missing')
            frames.append(dict(tick=tick, nominal=nominal, frame=frame, released=n))
            queued.extend('09' + r['bytes'] for r in inflight)
            inflight.clear()
        elif kind == 'out':
            frame_s, ep, reply, hex_words = args
            frame = int(frame_s)
            raw = bytes.fromhex(hex_words)
            need(ep == '1' and reply in ('ack', 'nak') and 0 < len(raw) <= 64
                 and len(raw)%4 == 0, 'unexpected EP1 response/packet')
            need(bool(frames) and (tick, frame) == (frames[-1]['tick'], frames[-1]['frame'])
                 and (not out or frame != out[-1]['frame']), 'OUT not bound to unique frame')
            words = [raw[i:i+4].hex() for i in range(0, len(raw), 4)]
            need(bool(queued) and words == queued[:16], 'OUT bytes/order/queue mismatch')
            r = dict(tick=tick, nominal=frames[-1]['nominal'], frame=frame,
                     endpoint=1, reply=reply, bytes=raw.hex())
            out.append(r)
            if reply == 'ack':
                acks.append(r)
                del queued[:len(words)]
        else:
            need(kind in ('gate', 'poll') and len(args) == 5, 'unknown observer event')
    need(expected == 6 and not queued and not inflight and len(frames) >= 30
         and frames[-1]['nominal'] >= HI-HZ_MS, 'missing notes, ACKs or frame evidence')
    score_raw = score_path.read_bytes()
    score = json.loads(score_raw)
    pcm_sha = score.get("pcm_sha", score.get("pcm")) if isinstance(score, dict) else None
    need(isinstance(score, dict) and isinstance(pcm_sha, str)
         and bool(re.fullmatch(r'[a-f0-9]{64}', pcm_sha)), 'score lacks PCM SHA256')
    return dict(log_sha256=hashlib.sha256(source).hexdigest(), sends=sends, out=out,
                acks=acks, pcm_sha=pcm_sha, frames=frames, tape=dict(total=total, released=released,
                pending=pending, due=due), score=score,
                score_file_sha256=hashlib.sha256(score_raw).hexdigest())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('canonical_log', 'canonical_score', 'scalar_log', 'scalar_score'):
        p.add_argument(arg, type=Path)
    a = p.parse_args()
    try:
        c = receipt(a.canonical_log, a.canonical_score, 0)
        s = receipt(a.scalar_log, a.scalar_score, 1)
        need(c['tape'] == s['tape'] and c['sends'] and s['sends'],
             'mismatched full tape footer')
    except (ValueError, OSError, TypeError) as error:
        print(f'invalid fixture witness: {error}', file=sys.stderr)
        return 1

    def no_ticks(events):
        return [{k: v for k, v in e.items() if k != 'tick'} for e in events]
    sends_match = no_ticks(c['sends']) == no_ticks(s['sends'])
    nominal_ack_match = sends_match and no_ticks(c['acks']) == no_ticks(s['acks'])
    retries_match = no_ticks(c['out']) == no_ticks(s['out'])
    exact_ack_match = nominal_ack_match and c['acks'] == s['acks']
    qualified = exact_ack_match and retries_match
    print(json.dumps(dict(
        ingress='exact-ack' if qualified else
                'nominal-only' if nominal_ack_match and retries_match else 'mismatch',
        exact_ack_match=exact_ack_match, nominal_ack_match=nominal_ack_match,
        retry_frames_and_payload_match=retries_match,
        exact_attempt_match=c['out'] == s['out'],
        irq_boundary_equivalence_proven=False,
        score_file_exact_match=c['score_file_sha256'] == s['score_file_sha256'],
        pcm_digest_match=c['pcm_sha'] == s['pcm_sha'],
        canonical=c, scalar=s), indent=2))
    return 0 if qualified else 2


if __name__ == '__main__':
    sys.exit(main())
