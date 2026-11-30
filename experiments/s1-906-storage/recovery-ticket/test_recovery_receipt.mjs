import assert from "node:assert/strict";
import {makeReceipt, matchReceipt} from "./recovery_receipt.mjs";

const product = "SMK-37 Pro_900";
const image = Uint8Array.of(1,2,3);
const backup = Uint8Array.of(4,5,6);
const first = await makeReceipt(product,image,backup);
const second = await makeReceipt(product,image,backup);
assert.notEqual(first.ticket,second.ticket);
const reloaded = structuredClone(first.record);
assert.equal(await matchReceipt(reloaded,product,image,first.ticket),true);
assert.equal(await matchReceipt(reloaded,product,image,second.ticket),false);
assert.equal(await matchReceipt(reloaded,product,Uint8Array.of(1,2,4),first.ticket),false);
assert.equal(await matchReceipt(reloaded,"SMK-37 Elite_900",image,first.ticket),false);
reloaded.backup[2] ^= 1;
assert.equal(await matchReceipt(reloaded,product,image,first.ticket),false);
assert.equal(await matchReceipt(null,product,image,first.ticket),false);
await assert.rejects(makeReceipt(product,image,new Uint8Array()),/backup/);
console.log("PASS: unique receipts, reject different loader/backup/package/model and missing receipt");
