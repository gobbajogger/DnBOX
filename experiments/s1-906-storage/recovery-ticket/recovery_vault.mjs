// SPDX-License-Identifier: GPL-3.0-only
// Prototype storage adapter. Use the same trusted installer origin on reopen.
// Never infer a valid saved archive solely from its presence here.
const NAME = "dnbox/split-recovery/v1/";
const MAX_BYTES = 256 * 1024;
const keyFor = (ticket) => {
  if (typeof ticket!=="string" || !/^[0-9a-f]{64}$/.test(ticket)) throw new Error("Invalid recovery ticket");
  return NAME+ticket;
};
const encode = (bytes) => {
  let text="";
  for (let off=0;off<bytes.length;off+=16384)
    text+=String.fromCharCode(...bytes.subarray(off,off+16384));
  return btoa(text);
};
export function persistReceipt(storage,ticket,record) {
  if (!record || !(record.backup instanceof Uint8Array) || record.backup.length===0 ||
      record.backup.length>MAX_BYTES) throw new Error("Invalid verified slot archive");
  const key=keyFor(ticket);
  const s=JSON.stringify({...record,backup:encode(record.backup)});
  storage.setItem(key,s);
  if (storage.getItem(key)!==s) throw new Error("Could not read back saved recovery receipt");
}
export function loadReceipt(storage,ticket) {
  try {
    const s=storage.getItem(keyFor(ticket));
    if (!s || s.length>Math.ceil(MAX_BYTES/3)*4+1024) return null;
    const record=JSON.parse(s);
    if (!record || typeof record.backup!=="string") return null;
    const backup=Uint8Array.from(atob(record.backup),c=>c.charCodeAt(0));
    if (!backup.length || backup.length>MAX_BYTES || encode(backup)!==record.backup) return null;
    return {...record,backup};
  } catch (_) { return null; }
}
