// SPDX-License-Identifier: GPL-3.0-only
import assert from "node:assert/strict";
import { pathToFileURL } from "node:url";
import { readFileSync } from "node:fs";

const { fittabReadback } = await import(pathToFileURL(process.argv[2]));
const extended = new Uint8Array(readFileSync(process.argv[3]));
const legacy = extended.slice();
legacy.fill(255, 1404);
const prefix = [240, 125, 70, 76, 51];

function link(region, extendedFirmware, present) {
  const seen = [];
  let response;
  return {
    seen, drain() {},
    send(packet) {
      const arg = packet.slice(5, -1);
      seen.push(arg);
      const offset = arg.length && extendedFirmware ? 0x580 : 0;
      const bytes = Array.from(region.slice(offset, offset + 16)).flatMap(x => [x & 127, x >> 7]);
      response = Uint8Array.from([...prefix, present, ...bytes, 247]);
      return true;
    },
    async read() { return response; }
  };
}
const matched = link(extended, true, 1);
await fittabReadback(matched, extended);
assert.deepEqual(matched.seen, [[], [1]]);
await fittabReadback(link(legacy, false, 1), legacy);
for (const failed of [link(legacy, false, 1), link(legacy, true, 1), link(extended, true, 0)])
  await assert.rejects(fittabReadback(failed, extended), e => e.code === "fittab");
console.log("PASS browser post-boot legacy and FTR1 readback; stale sector, legacy responder and failed live CRC rejected");
