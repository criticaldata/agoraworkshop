import test from 'node:test';
import {spawnSync} from 'node:child_process';
import {symlinkSync} from 'node:fs';
import assert from 'node:assert/strict';
import {cpSync,mkdirSync,mkdtempSync,readFileSync,writeFileSync,rmSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
import {fileURLToPath} from 'node:url';
import {verify,verifyIndexes,MANIFEST,SUMS} from './verify.mjs';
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
test('CLI through a directory alias verifies and fails closed on altered bytes',t=>{
  const d=fixture(t);
  const alias=join(d,'..','via-alias');
  symlinkSync(d,alias,process.platform==='win32'?'junction':'dir');
  const run=()=>spawnSync(process.execPath,[join(alias,'07_integrity_verification','verify.mjs')],{encoding:'utf8'});
  const ok=run();
  assert.equal(ok.status,0);
  assert.equal(JSON.parse(ok.stdout).files,get(d,MANIFEST).files.length);
  writeFileSync(join(d,'README.md'),'changed');
  assert.equal(run().status,1);
});
test('public offline tools match the two registered Git artifacts',()=>{
  const tools=get(src,'07_integrity_verification/OFFLINE_TOOLS.json');
  assert.deepEqual(tools.map(t=>t.path),['ops/evidence/verify_export.py','ops/evidence/test_verify_export.py']);
  for(const t of tools){
    const bytes=readFileSync(join(src,'..',t.path));
    assert.equal(bytes.length,t.bytes);
    assert.equal(digest(bytes),t.sha256);
  }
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

function indexFixture(t){
  const dir=mkdtempSync(join(tmpdir(),'agora-evidence-index-'));
  t.after(()=>rmSync(dir,{recursive:true,force:true}));
  const index=join(dir,'00_master_index');mkdirSync(index);
  const fields=['id','path','access_class','kind'];
  const provenance=[...fields,'source_stage','source_id','acquisition_date','original_recorded_sha256',
    'recovered_sha256','transformation','phase','work_package','verification_status','custodian_role','limitation'];
  const rows=[1,2].map(n=>({id:'EV-00'+n,path:'synthetic/item'+n+'.md',access_class:'B',kind:'DERIVED',
    source_stage:'SYNTHETIC',source_id:'Fixture, "sample"',acquisition_date:'2026-01-01',
    original_recorded_sha256:null,recovered_sha256:null,transformation:'Fixture only',phase:'TEST',
    work_package:'WP04, WP06',verification_status:'TEST_FIXTURE',custodian_role:'Test only',limitation:'No source data'}));
  const catalogs=rows.map(({id,path,access_class,kind,phase})=>({id,path,access_class,kind,phase}));
  const csv=(columns,entries)=>columns.join(',')+'\n'+entries.map(row=>columns.map(key=>{
    const value=row[key]??'';
    return /[",\n]/.test(value)?'"'+value.replaceAll('"','""')+'"':value;
  }).join(',')).join('\n')+'\n';
  const save=(name,content)=>writeFileSync(join(index,name),content);
  const catalog=items=>save('EVIDENCE_CATALOG.json',body({schema:'agora-evidence-catalog-v1',entries:items}));
  const classRows=rows.map(row=>({...row,admitted:'True'}));
  const classes=items=>save('EVIDENCE_CLASSIFICATION.csv',csv([...fields,'admitted'],items));
  const provenanceRows=rows.map(row=>({...row,repository_digest_ref:'EVIDENCE_MANIFEST.json:'+row.id}));
  const sources=items=>save('ARTIFACT_PROVENANCE.csv',csv([...provenance,'repository_digest_ref'],items));
  catalog(catalogs);classes(classRows);sources(provenanceRows);
  return {dir,index,rows,catalog,catalogs,classes,classRows,sources,provenanceRows};
}

test('reconciles synthetic indexes, including quoted provenance fields',t=>{
  const f=indexFixture(t);assert.doesNotThrow(()=>verifyIndexes(f.dir,f.rows));
});
test('rejects a repeated catalogue path and conflicting catalogue kind',t=>{
  const f=indexFixture(t);
  f.catalog([{...f.catalogs[0],kind:'ORIGINAL'},f.catalogs[1]]);
  assert.throws(()=>verifyIndexes(f.dir,f.rows),/catalogue reference or metadata mismatch/);
  // The duplicate is seen on the second row after the first valid row.
  f.catalog([f.catalogs[0],{...f.catalogs[1],path:f.catalogs[0].path}]);
  assert.throws(()=>verifyIndexes(f.dir,f.rows),/Duplicate catalogue ID\/path/);
});
test('rejects inconsistent access and admission in the classification index',t=>{
  const f=indexFixture(t);
  f.classes([{...f.classRows[0],access_class:'A'},f.classRows[1]]);
  assert.throws(()=>verifyIndexes(f.dir,f.rows),/classification reference or metadata mismatch/);
  f.classes([{...f.classRows[0],admitted:'False'},f.classRows[1]]);
  assert.throws(()=>verifyIndexes(f.dir,f.rows),/classification reference or metadata mismatch/);
});
test('rejects omitted and conflicting provenance entries',t=>{
  const f=indexFixture(t);
  f.sources(f.provenanceRows.slice(0,1));
  assert.throws(()=>verifyIndexes(f.dir,f.rows),/Invalid provenance row count/);
  f.sources([{...f.provenanceRows[0],limitation:''},f.provenanceRows[1]]);
  assert.throws(()=>verifyIndexes(f.dir,f.rows),/provenance reference or metadata mismatch/);
});
test('rejects a provenance cross-reference to the wrong manifest record',t=>{
  const f=indexFixture(t);
  f.sources([{...f.provenanceRows[0],repository_digest_ref:f.provenanceRows[1].repository_digest_ref},f.provenanceRows[1]]);
  assert.throws(()=>verifyIndexes(f.dir,f.rows),/provenance reference or metadata mismatch/);
});
test('rejects malformed CSV rather than accepting a shifted record',t=>{
  const f=indexFixture(t);
  writeFileSync(join(f.index,'ARTIFACT_PROVENANCE.csv'),'broken,"quoted"tail\n');
  assert.throws(()=>verifyIndexes(f.dir,f.rows),/Malformed CSV quoting/);
});
