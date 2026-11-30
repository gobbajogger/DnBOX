// SPDX-License-Identifier: GPL-3.0-only
// Offline prototype. Caller must validate the .fwsc and .x0xslots formats and
// commit/read back the record durably before the first write-triggering packet.
const text = new TextEncoder();
const domain = text.encode("DnBOX Split Bank Recovery v1\0");
const validHex = (s) => typeof s === "string" && /^[0-9a-f]{64}$/.test(s);
const validProduct = (s) => typeof s === "string" && /^SMK-37 (Elite|Pro)_\d+$/.test(s);
const hex = (bytes) => Array.from(bytes, b => b.toString(16).padStart(2,"0")).join("");
const digest = async (bytes) => hex(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)));

async function receiptTicket(record) {
  // All digests are fixed width and the final product includes the exact build ID.
  const rest = text.encode(record.nonce + record.packageHash + record.backupHash + record.product);
  const bound = new Uint8Array(domain.length + rest.length);
  bound.set(domain); bound.set(rest,domain.length);
  return digest(bound);
}

export async function makeReceipt(product, image, verifiedBackup) {
  if (!validProduct(product)) throw new Error("Invalid recovery package model");
  if (!(image instanceof Uint8Array) || !image.length) throw new Error("Missing approved recovery image");
  if (!(verifiedBackup instanceof Uint8Array) || !verifiedBackup.length) throw new Error("Missing verified backup");
  const backup = verifiedBackup.slice();
  const record = {
    v: 1, product, nonce: hex(crypto.getRandomValues(new Uint8Array(32))),
    packageHash: await digest(image), backupHash: await digest(backup), backup
  };
  return { record, ticket: await receiptTicket(record) };
}

export async function matchReceipt(record, wantedProduct, approvedImage, loaderTicket) {
  if (!record || record.v !== 1 || !validProduct(wantedProduct) || record.product !== wantedProduct ||
      !validHex(record.nonce) || !validHex(record.packageHash) || !validHex(record.backupHash) ||
      !validHex(loaderTicket) || !(record.backup instanceof Uint8Array) || !record.backup.length ||
      !(approvedImage instanceof Uint8Array) || !approvedImage.length) return false;
  const [packageHash, backupHash, expected] = await Promise.all([
    digest(approvedImage),digest(record.backup),receiptTicket(record)
  ]);
  return packageHash === record.packageHash && backupHash === record.backupHash && expected === loaderTicket;
}
