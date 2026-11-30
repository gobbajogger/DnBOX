// SPDX-License-Identifier: GPL-3.0-only
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {logicalImage, packageSplitBank, SPLIT_SAMPLE_MAP} from "./fm1pkg.js";
import {Updater} from "./fm1ota.js";

const paths = process.argv.slice(2);
assert.equal(paths.length, 2);
const src = readFileSync(new URL("./x0x_breaks.js", import.meta.url), "utf8");
const i = src.indexOf("export async function installKeepingSlots(");
const j = src.indexOf("\n}\n\n// A break pack",i);
const body = src.slice(i, j + 2).replace(/^export /, "");
for (const path of paths) {
  const image = logicalImage(new Uint8Array(readFileSync(path)));
  const pack = await packageSplitBank(image);
  assert.equal(pack.length,85380);
  const damaged = image.slice();
  const prefix = Buffer.from(pack.slice(0,69632));
  const offset = Buffer.from(image).indexOf(prefix);
  assert.ok(offset>0);
  damaged[offset+100] ^= 1;
  await assert.rejects(packageSplitBank(damaged), /Damaged|digest/);
  await assert.rejects(new Updater(null).resume(image), /verified matching backup/);
  await assert.rejects(new Updater(null).install(image,"SMK-37 Pro_900"), /verified sample backup/);
  for (const mode of ["good", "too-big", "not-verified", "changed-after"]) {
    const state = {saves:0, writes:0, reads:0};
    const layout = {slots:SPLIT_SAMPLE_MAP.map(([off,size])=>({off,size,nz:1}))};
    const snapshot = {layout,images:[new Uint8Array(mode==="too-big"?65537:60237),new Uint8Array(50061),null]};
    const deps = {
      packageSplitBank, SPLIT_SAMPLE_MAP,
      readSlotLayout: async()=>layout,
      flashMap: ()=>layout.slots,
      packageSlotMap: ()=>layout.slots,
      atRisk: ()=>[],
      backupSlots: async()=>{
        state.reads++;
        if (mode==="changed-after" && state.reads===2) return {...snapshot,images:[Uint8Array.of(2), ...snapshot.images.slice(1)]};
        return snapshot;
      },
      makeArchive:()=>Uint8Array.of(1), readArchive:()=>true,
      archiveStamp:()=>({created:"test",name:"test.x0xslots"}),
    };
    const install = new Function(...Object.keys(deps),body+"\nreturn installKeepingSlots;")(...Object.values(deps));
    const dev = {name:"test",id:{model:"SMK-37 Pro",text:"SMK-37 Pro_900"},link:{close(){}}};
    const up = {find:async()=>dev,install:async(_i,_p,_s,{beforeUpgrade})=>{
      assert.equal(await beforeUpgrade(dev), true);
      state.writes++; return "ok";
    }};
    const go = install(up,image,dev.id.text,"smk",{save:async()=>{state.saves++;return mode==="not-verified"?undefined:true;}});
    if (mode==="good") {
      assert.deepEqual(await go,{product:"ok",move:null});
      assert.deepEqual(state,{saves:1,writes:1,reads:2});
    } else {
      await assert.rejects(go,/preserved in place|not confirmed|changed after backup/);
      assert.equal(state.writes,0);
    }
  }
}
console.log("PASS both packages: exact split bank, corrupt payload refusal, no resume/bypass, preserved verified backups only");
