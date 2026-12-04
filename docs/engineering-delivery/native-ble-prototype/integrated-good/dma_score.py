"""Score independent ALNK refill witnesses from a strict 360 MHz replay."""
import json


BANK_BYTES = 4096
CPU_HZ = 360_000_000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def score_dma_trace(path, abuf_address, pcm_halves, *, include_failed_edges=False):
    trace = path.read_bytes()
    require(trace.endswith(b'\n'), 'Truncated DMA trace')
    records = [json.loads(line) for line in trace.splitlines()]
    require(len(records) >= 5, 'Incomplete DMA trace')
    header, *events, end = records
    # The public model counts eighths of a cycle. The archived lab runner
    # counts sixteenths. Both must simulate a 360 MHz CPU clock.
    scale = header['cycle_ticks']
    require(header['event'] == 'dma_witness' and header['schema'] == 1
            and header['clock_unit'] == 'emulator_tick' and scale in (8, 16)
            and header['hz'] == CPU_HZ * scale, 'Unexpected DMA witness clock or schema')
    require(header['abuf_address'] == abuf_address and header['bank_bytes'] == BANK_BYTES,
            'DMA witness did not use the matching ELF output buffer')
    require(end['event'] == 'dma_end', 'DMA trace is missing the end record')

    epoch = None
    previous = None
    received = 0
    scored = 0
    epoch_edges = 0
    incomplete = []
    late = []
    modified = []
    for row in events:
        if row['event'] == 'dma_epoch':
            require(not previous, 'DMA was reconfigured during playback')
            epoch = row
            epoch_edges = 0
            continue
        require(row['event'] == 'dma_edge', 'Unexpected DMA trace record')
        require(epoch and epoch['enabled'] and epoch['geometry_ok'] and row['epoch'] == epoch['epoch']
                and epoch['address'] == abuf_address and epoch['words'] * 4 == BANK_BYTES,
                'DMA flip was not associated with a valid output buffer')
        received += 1
        epoch_edges += 1
        seq = row['seq']
        bank = row['active_half']
        require(row['geometry_ok'] and row['bank_bytes'] == BANK_BYTES and bank in (0, 1)
                and row['retired_half'] == bank ^ 1
                and row['active_address'] == abuf_address + bank * BANK_BYTES,
                f'Unexpected DMA bank geometry at flip {seq}')
        require(row['priming'] == (epoch_edges <= 2), f'Unexpected priming at flip {seq}')
        require(not row['trace_gap'] and row['observed_tick'] >= row['scheduled_tick'],
                f'DMA edge tracking gap at flip {seq}')
        if previous:
            require(seq == previous['seq'] + 1 and bank == previous['retired_half']
                    and row['scheduled_tick'] > previous['scheduled_tick']
                    and row['observed_tick'] >= previous['observed_tick'],
                    f'Nonconsecutive DMA flip {seq}')
        # Priming relaxes refill coverage only. Edge zero denotes the initial
        # bank that played from arm until the first flip.
        if row['retired_active_write'] or (previous and row['retired_fingerprint'] != previous['active_fingerprint']):
            modified.append(seq - 1)
        if not row['priming']:
            scored += 1
            coverage = row['covered_bytes']
            require(0 <= coverage <= BANK_BYTES and row['active_fingerprint'] is not None,
                    f'Invalid DMA coverage evidence at flip {seq}')
            if coverage < BANK_BYTES:
                incomplete.append(seq)
            if coverage:
                first = row['first_write_tick']
                last = row['last_write_tick']
                require(previous['observed_tick'] <= first <= last <= row['observed_tick'],
                        f'Invalid DMA refill timestamps at flip {seq}')
                if last >= row['scheduled_tick']:
                    late.append(seq)
        previous = row

    require(scored > 0 and received == pcm_halves == end['edges'] and not end['trace_gap'],
            'Incomplete evidence for DAC playback')
    require(end['epoch'] == epoch['epoch'] and end['last_seq'] == previous['seq']
            and end['active_half'] == previous['active_half']
            and previous['observed_tick'] <= end['tick'] < end['next_scheduled_tick'],
            'DMA footer does not match the last active bank')
    if end['active_write'] or end['active_fingerprint'] != previous['active_fingerprint']:
        modified.append(previous['seq'])
    failed = sorted(set(incomplete + late + modified))
    result = {
        'dma_refill_verified': not failed,
        'dma_traced_halves': received,
        'dma_scored_halves': scored,
        'dma_incomplete_refills': len(incomplete),
        'dma_late_refills': len(late),
        'dma_modified_active_banks': len(modified),
        'dma_failed_edge_count': len(failed),
        'dma_first_failed_edge': failed[0] if failed else None,
    }
    if include_failed_edges:
        result['failed_edges'] = failed
    return result
