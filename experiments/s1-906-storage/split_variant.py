# SPDX-License-Identifier: GPL-3.0-only
"""Adapt the unchanged S1PK byte stream to two flash extents for a host test."""
import sys
from pathlib import Path
file = Path(sys.argv[1])
source = file.read_text()
def sub(old, new):
    global source
    if old not in source:
        raise ValueError(old)
    source = source.replace(old, new)
sub('typedef struct { const uint8_t *p; uint32_t at; } s1p_bits;',
    '''typedef struct { const uint8_t *p, *tail; uint32_t split; } s1p_stream;
typedef struct { const s1p_stream *stream; uint32_t at; } s1p_bits;''')
sub('        v = v << 1 | (uint32_t)(b->p[b->at >> 3] >> (7u - (b->at & 7u)) & 1u);',
    '''        uint32_t byte = b->at >> 3;
        const s1p_stream *s = b->stream;
        uint8_t raw = byte < s->split ? s->p[byte] : s->tail[byte - s->split];
        v = v << 1 | (uint32_t)(raw >> (7u - (b->at & 7u)) & 1u);''')
sub('static void s1p_name_tables(const uint8_t *pack, s1p_names *n)',
    'static void s1p_name_tables(const s1p_stream *s, s1p_names *n)')
sub('s1p_bits b = {pack + H16(24), 0};','s1p_bits b = {s, 0};')
sub('static uint32_t s1p_global(const uint8_t *pack, uint32_t index)',
    'static uint32_t s1p_global(const uint8_t *pack, const s1p_stream *s, uint32_t index)')
sub('s1p_bits g = {pack + H16(24), s1p_table(pack, 2)};', 's1p_bits g = {s, s1p_table(pack, 2)};')
sub('int s1pack_read(const uint8_t *pack, unsigned program, char *out, s1pack_emit_fn emit, void *context)',
    '''/* Test-only entry; requires an authenticated S1PK image and a split
 * past all bank/checkpoint metadata. The two pointers may be far apart. */
int s1pack_read_split(const uint8_t *pack, uint32_t prefix, const uint8_t *tail,
                      unsigned program, char *out, s1pack_emit_fn emit, void *context)''')
sub('    if (program >= H16(6)) return -1;\n    s1p_name_tables(pack, &n);\n    b.p = col.p = dict.p = pack + H16(24);',
    '''    uint32_t stream_start = H16(24);
    if (program >= H16(6) || prefix < stream_start || (!tail && prefix < s1pack_total(pack)))
        return -1;
    const s1p_stream stream = {pack + stream_start, tail, prefix - stream_start};
    s1p_name_tables(&stream, &n);
    b.stream = col.stream = dict.stream = &stream;''')
sub('s1p_global(pack, g)', 's1p_global(pack, &stream, g)')
source += '''
int s1pack_read(const uint8_t *pack, unsigned program, char *out, s1pack_emit_fn emit, void *context)
{
    return s1pack_read_split(pack, s1pack_total(pack), 0, program, out, emit, context);
}
'''
file.write_text(source)
