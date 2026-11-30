// SPDX-License-Identifier: GPL-3.0-only
// Deterministic synthetic sample slots for the existing split-loader resume test.
// These are not the owner's samples. No MIDI or device interfaces are opened.
import {mkdirSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {userSlotRaw} from '../../../web/x0x_breaks.js';

const destination = process.argv[2];
if (!destination) throw new Error('Usage: node make-resume-fixtures.mjs OUTPUT_DIRECTORY');
mkdirSync(destination, {recursive:true});
for (const [slot, lengths, capacity, expected] of [
  [1, [20000, 20000, 19725], 65536, 60237],
  [2, [24000, 25549], 53248, 50061],
]) {
  const parts = lengths.map((length, zone) => ({
    adpcm:Uint8Array.from({length}, (_, i) => (i * 17 + zone * 29 + slot) & 255),
    n:length * 2, rate:22050,
  }));
  const {hdr, data} = userSlotRaw(`TEST${slot}`, parts, capacity);
  const bytes = new Uint8Array(512 + data.length).fill(255);
  bytes.set(hdr); bytes.set(data, 512);
  if (bytes.length !== expected) throw new Error('Unexpected fixture size');
  writeFileSync(join(destination, `slot${slot}.bin`), bytes);
  console.log(`Synthetic slot ${slot}: ${parts.length} zones, ${bytes.length} bytes`);
}
