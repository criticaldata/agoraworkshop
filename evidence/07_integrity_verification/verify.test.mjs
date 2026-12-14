import test from 'node:test';
import assert from 'node:assert/strict';
import {cpSync,mkdtempSync,readFileSync,writeFileSync,rmSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
import {fileURLToPath} from 'node:url';
import {verify,MANIFEST,SUMS} from './verify.mjs';
const src=fileURLToPath(new URL('..',import.meta.url));
const digest=b=>createHash('sha256').update(b).digest('hex');
const get=(d,p)=>JSON.parse(readFileSync(join(d,p)));
const body=o=>JSON.stringify(o,null,2)+'\n';
function sums(d,m){
  writeFileSync(join(d,MANIFEST),body(m));
  const checks=[...m.files.map(x=>[x.path,x.sha256]),[MANIFEST,digest(body(m))]].sort((a,b)=>a[0]<b[0]?-1:1);
  writeFileSync(join(d,SUMS),checks.map(([p,h])=>h+'  '+p+'\n').join(''));
}
function fixture(t){
  const here=mkdtempSync(join(tmpdir(),'agora-evidence-verifier-'));
  t.after(()=>rmSync(here,{recursive:true,force:true}));
  cpSync(src,join(here,'evidence'),{recursive:true});
  return join(here,'evidence');
}
function update(d,p,fn){
  const x=get(d,p);fn(x);const s=body(x);writeFileSync(join(d,p),s);
  const m=get(d,MANIFEST), record=m.files.find(x=>x.path===p);
  record.bytes=Buffer.byteLength(s);record.sha256=digest(s);sums(d,m);
}
test('admitted catalogue verifies',()=>{
  const r=verify(src);
  assert.equal(r.invocations,1332);
  assert.equal(r.runCount,55);
});
test('rejects altered content',t=>{
  const d=fixture(t);const p=join(d,'README.md');let b=readFileSync(p);b[0]=64;writeFileSync(p,b);
  assert.throws(()=>verify(d),/Digest mismatch/);
});
test('rejects invalid hash',t=>{
  const d=fixture(t),m=get(d,MANIFEST);m.files[0].sha256='invalid';sums(d,m);
  assert.throws(()=>verify(d),/Invalid size or SHA-256/);
});
test('rejects restricted class',t=>{
  const d=fixture(t),m=get(d,MANIFEST);m.files[0].access_class='C';sums(d,m);
  assert.throws(()=>verify(d),/Unauthorized class/);
});
test('rejects an original payload mislabeled for repository',t=>{
  const d=fixture(t),m=get(d,MANIFEST);m.files[0].kind='ORIGINAL';sums(d,m);
  assert.throws(()=>verify(d),/original payload/);
});
test('rejects path traversal',t=>{
  const d=fixture(t),m=get(d,MANIFEST);m.files[0].path='../validation.txt';sums(d,m);
  assert.throws(()=>verify(d),/Unsafe relative path/);
});
test('rejects duplicate evidence IDs',t=>{
  const d=fixture(t),m=get(d,MANIFEST);m.files[1].id=m.files[0].id;sums(d,m);
  assert.throws(()=>verify(d),/Duplicate\/invalid artifact ID/);
});
test('rejects fabricated pilot closure even after re-hash',t=>{
  const d=fixture(t);update(d,'04_phase1a/protected_archive_references.json',x=>x.status='CLOSED');
  assert.throws(()=>verify(d),/Fabricated scientific closure/);
});
test('rejects unreviewed original archive',t=>{
  const d=fixture(t);writeFileSync(join(d,'payload.age'),'not an archive');
  assert.throws(()=>verify(d),/Unlisted files/);
});
test('rejects a synthetic credential signature without storing it in fixture source',t=>{
  const d=fixture(t);update(d,'09_missing_evidence/gap_status.json',x=>x.noise='gh'+'p_'+'z'.repeat(40));
  assert.throws(()=>verify(d),/Sensitive pattern/);
});
test('rejects false gap closure',t=>{
  const d=fixture(t);update(d,'09_missing_evidence/gap_status.json',x=>x.items[0].status='RESOLVED');
  assert.throws(()=>verify(d),/Unverified gap closure/);
});
test('rejects duplicate-count claims',t=>{
  const d=fixture(t);update(d,'03_september_calibration/historical_counts.json',x=>x.combined.invocation_overlap=1);
  assert.throws(()=>verify(d),/Invocation overlap/);
});
