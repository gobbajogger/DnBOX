import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createHash} from 'node:crypto';
import {pathToFileURL} from 'node:url';
const codec=process.env.DNR3_CODEC ? pathToFileURL(process.env.DNR3_CODEC) : new URL('../../remote206-audit/web/web/product-site/remote/dnr3.mjs',import.meta.url);
assert.equal(createHash('sha256').update(fs.readFileSync(codec)).digest('hex'),'eb905f942dbac8b0eb39f292e457ebdc76c9ef2a0d139771db97151d2e3fc16b','unexpected DNR3 codec');
const d=await import(codec.href);
const roots=[48,52,55,59,62,65];
const notes=roots.flatMap((key,i)=>[1,2].map(ch=>({t:4400+3*i,b:Buffer.from([0x90+ch,key,88])})));
function one(t,op,seq,fields={},bad=false) {
  const b=Buffer.from(d.encodeRequest(op,seq,fields));
  if(bad) b[b.length-2]^=1;
  return {t,b,op,seq,bad};
}
const frames=[one(4875,d.OP.HELLO,99,{client_proto:3}),
 ...Array.from({length:20},(_,i)=>one(5000+125*i,d.OP.STATE,100+i)),
 one(7510,d.OP.STATE,120,{},true),one(7750,d.OP.STATE,121)];
if(process.argv[2]==='fixture') {
 console.log(notes.concat(frames).map(f=>f.t+':'+f.b.toString('hex')).join(';'));
} else if(['receipt','report'].includes(process.argv[2])) {
 const strict=process.argv[2]==='receipt';
 const evidence=[];
 for(const line of fs.readFileSync(0,'utf8').split('\n')) {
  const m=line.match(/^\[\s*(\d+) ms\] usb (in|out):\s*(.*)$/);
  if(!m)continue;
  const b=Buffer.from(m[3].replace(/\s/g,''),'hex');
  if(!b.subarray(0,5).equals(Buffer.from([0xf0,0x7d,0x44,0x4e,3])))continue;
  const seq=b[6]+128*b[7];
  if(seq<99||seq>121)continue;
  evidence.push({t:Number(m[1]),dir:m[2],b,seq});
 }
 const joined=frames.map(f=>{
  const sent=evidence.filter(x=>x.seq===f.seq&&x.dir==='out');
  const ack=evidence.filter(x=>x.seq===f.seq&&x.dir==='in');
  assert.equal(sent.length,1,'sent '+f.seq);
  assert(sent[0].b.equals(f.b),'sent bytes '+f.seq);
  if(!strict && !ack.length) return {seq:f.seq,op:f.op,requested_ms:f.t,enqueue_ms:sent[0].t,missing_reply:true};
  assert.equal(ack.length,1,'replied '+f.seq);
  const r=d.decodeReply(ack[0].b);
  assert.equal(r.op,f.op);
  assert.equal(r.status,f.bad?d.STATUS.BAD:d.STATUS.OK,'status '+f.seq);
  assert(ack[0].t>=sent[0].t && ack[0].t-sent[0].t<1000,'polling clock');
  if(f.bad)assert.deepEqual(r.fields,{});
  else if(f.op===d.OP.HELLO){ assert.equal(r.fields.proto,3); assert.equal(r.fields.board,Number(process.argv[3]));}
  else assert.equal(r.fields.playing,1);
  return {requested_ms:f.t,enqueue_ms:sent[0].t,reply_ms:ack[0].t,...r};
 });
 const state=joined.filter(x=>x.op===d.OP.STATE&&x.status===0);
 for(const key of ['clk_src','ch','ppat','pattern_crc'])for(const x of state)assert.deepEqual(x.fields[key],state[0].fields[key],key);
 assert(new Set(state.map(x=>x.fields.step_pos[0])).size>=3,'sequencer not observed moving');
 const absent=joined.filter(x=>x.missing_reply).map(x=>x.seq);
 const summary={scope:'usb-control-state-query-with-native-playback',state_replies:state.length,
  distinct_first_part_steps:[...new Set(state.map(x=>x.fields.step_pos[0]))],
  max_guest_polling_roundtrip_ms:Math.max(...joined.filter(x=>!x.missing_reply).map(x=>x.reply_ms-x.enqueue_ms)),replies:joined};
 if(!strict)Object.assign(summary,{every_expected_reply:absent.length===0,missing_reply_seq:absent});
 console.log(JSON.stringify(summary,null,2));
} else throw Error('expected fixture or receipt');
