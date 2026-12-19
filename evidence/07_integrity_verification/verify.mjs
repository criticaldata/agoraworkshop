import {createHash} from 'node:crypto';
import {lstatSync, readdirSync, readFileSync, realpathSync} from 'node:fs';
import {join, resolve, sep} from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';
export const MANIFEST='07_integrity_verification/EVIDENCE_MANIFEST.json';
export const SUMS='07_integrity_verification/SHA256SUMS.txt';
export const SCHEMA='agora-public-historical-evidence-v1';
const sha=b=>createHash('sha256').update(b).digest('hex');
const must=(p,m)=>{if(!p)throw Error(m)};
const hex=/^[a-f0-9]{64}$/;
const safePath=/^(?:[A-Za-z0-9_-]+\/)*[A-Za-z0-9_-]+(?:\.test)?\.(?:md|csv|json|txt|mjs)$/;
const forbidden=/(?:-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----|gh[pousr]_[a-z0-9_]{30,}|github_pat_[a-z0-9_]{60,}|(?:sk-proj-|sk-ant-api)[a-z0-9_-]{25,}|AIza[a-z0-9_-]{35}|AKIA[A-Z0-9]{16}|Authorization[": ]+Bearer [a-z0-9_.-]{20,}|AGE-SECRET-KEY-1[0-9A-Z]{20,}|[A-Za-z]:\\(?:Users|Documents)\\|\/home\/[A-Za-z0-9_-]+\/|\/data\/PROJECTS\/|brev-[A-Za-z0-9]{6,}|run_[a-f0-9]{8}-[a-f0-9-]{27,})/i;
const protectedColumns=new RegExp('\\b(?:'+['raw response','rendered messages','system prompt','context message ids','coder id','participant identity','private checkpoint text','exact quote'].map(s=>s.replaceAll(' ','_')).join('|')+')\\b','i');
const requiredPath=['README.md','00_master_index/EVIDENCE_CATALOG.json','00_master_index/ARTIFACT_PROVENANCE.csv','00_master_index/EVIDENCE_CLASSIFICATION.csv','04_phase1a/protected_archive_references.json','03_september_calibration/historical_counts.json','09_missing_evidence/gap_status.json'];
function list(root,prefix='') {
  const out=[];
  for(const n of readdirSync(join(root,prefix)).sort()) {
    if(n.startsWith('.'))throw Error('Hidden entry in evidence directory');
    const rel=prefix+n, st=lstatSync(join(root,rel));
    must(!st.isSymbolicLink(),'Symlink prohibited: '+rel);
    if(st.isDirectory())out.push(...list(root,rel+'/'));
    else {must(st.isFile(),'Expected regular file');out.push(rel);}
  }
  return out;
}
function read(root,p) {
  must(typeof p==='string'&&safePath.test(p),'Unsafe relative path: '+p);
  const path=join(root,...p.split('/')), st=lstatSync(path);
  must(st.isFile()&&!st.isSymbolicLink()&&realpathSync(path).startsWith(realpathSync(root)+sep),'Invalid file: '+p);
  must(st.size<=256_000,'Oversized evidence: '+p);
  const b=readFileSync(path), s=new TextDecoder('utf-8',{fatal:true}).decode(b);
  must(!/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/.test(s),'Non-text evidence: '+p);
  must(!forbidden.test(s)&&!protectedColumns.test(s),'Sensitive pattern: '+p);
  return b;
}
const json=(root,p)=>JSON.parse(read(root,p));
const eq=(a,b,msg)=>must(a===b,msg);
const admissionKeys=['id','path','access_class','kind'];
const provenanceKeys=[...admissionKeys,'source_stage','source_id','acquisition_date',
  'original_recorded_sha256','recovered_sha256','transformation','phase','work_package',
  'verification_status','custodian_role','limitation'];

// The registers use canonical LF CSV with standard doubled quotes in quoted fields.
// Reject invalid quoting instead of silently dropping or shifting provenance fields.
function csv(root,path,columns) {
  const input=read(root,path).toString();
  must(input.endsWith('\n')&&!input.includes('\r'),'Noncanonical CSV: '+path);
  const rows=[];
  let row=[], field='', state='start';
  for(let i=0;i<input.length;i++){
    const ch=input[i];
    if(state==='quoted'){
      if(ch!=='"')field+=ch;
      else if(input[i+1]==='"'){field+='"';i++;}
      else state='closed';
    } else if(ch===','||ch==='\n'){
      row.push(field);field='';state='start';
      if(ch==='\n'){rows.push(row);row=[];}
    } else if(ch==='"'&&state==='start')state='quoted';
    else {
      must(ch!=='"'&&state!=='closed','Malformed CSV quoting: '+path);
      field+=ch;state='unquoted';
    }
  }
  must(state==='start'&&row.length===0,'Unterminated CSV field: '+path);
  eq(JSON.stringify(rows.shift()),JSON.stringify(columns),'Unexpected CSV header: '+path);
  return rows.map(values=>{
    eq(values.length,columns.length,'Unexpected CSV field count: '+path);
    return Object.fromEntries(columns.map((key,i)=>[key,values[i]]));
  });
}

export function verifyIndexes(root,records) {
  const byId=new Map(records.map(r=>[r.id,r]));
  function reconcile(rows,label,keys,guard=()=>true,csvValues=false) {
    must(Array.isArray(rows)&&rows.length===records.length,'Invalid '+label+' row count');
    const ids=new Set(), paths=new Set();
    for(const row of rows){
      must(row&&typeof row==='object'&&!ids.has(row.id)&&!paths.has(row.path),'Duplicate '+label+' ID/path');
      const record=byId.get(row.id);
      must(record&&guard(row)&&keys.every(key=>row[key]===(csvValues?record[key]??'':record[key])),
        label+' reference or metadata mismatch');
      ids.add(row.id);paths.add(row.path);
    }
  }
  const cat=json(root,'00_master_index/EVIDENCE_CATALOG.json');
  eq(cat.schema,'agora-evidence-catalog-v1','Invalid catalogue schema');
  reconcile(cat.entries,'catalogue',[...admissionKeys,'phase']);
  reconcile(csv(root,'00_master_index/EVIDENCE_CLASSIFICATION.csv',[...admissionKeys,'admitted']),
    'classification',admissionKeys,row=>row.admitted==='True',true);
  reconcile(csv(root,'00_master_index/ARTIFACT_PROVENANCE.csv',[...provenanceKeys,'repository_digest_ref']),
    'provenance',provenanceKeys,row=>row.repository_digest_ref==='EVIDENCE_MANIFEST.json:'+row.id,true);
}

export function verify(root) {
  root=resolve(root);const files=list(root);
  const m=json(root,MANIFEST);
  must(m.schema===SCHEMA&&Array.isArray(m.files)&&m.files.length>0,'Invalid manifest schema');
  const ids=new Set(), paths=new Set();
  for(const x of m.files) {
    must(typeof x.id==='string'&&/^EV-\d{3}$/.test(x.id)&&!ids.has(x.id),'Duplicate/invalid artifact ID');
    must(!paths.has(x.path)&&![SUMS,MANIFEST].includes(x.path),'Duplicate/reserved file reference');
    must(['A','B'].includes(x.access_class)&&x.kind==='DERIVED','Unauthorized class or original payload');
    must(Number.isSafeInteger(x.bytes)&&x.bytes>0&&hex.test(x.sha256),'Invalid size or SHA-256');
    for(const k of ['source_stage','source_id','acquisition_date','transformation','phase','work_package','verification_status','custodian_role','limitation'])
      must(typeof x[k]==='string'&&x[k].trim().length>0,'Missing provenance: '+k);
    for(const k of ['original_recorded_sha256','recovered_sha256'])must(x[k]===null||hex.test(x[k]),'Invalid optional source digest');
    const b=read(root,x.path);
    eq(b.length,x.bytes,'Size mismatch: '+x.path);eq(sha(b),x.sha256,'Digest mismatch: '+x.path);
    ids.add(x.id);paths.add(x.path);
  }
  eq(files.length,paths.size+2,'Unlisted files in evidence directory');
  must(files.every(p=>paths.has(p)||p===MANIFEST||p===SUMS),'Unlisted file');
  for(const p of requiredPath)must(paths.has(p),'Required evidence missing: '+p);
  const rows=[...m.files.map(x=>[x.path,x.sha256]),[MANIFEST,sha(read(root,MANIFEST))]].sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:0);
  eq(read(root,SUMS).toString(),rows.map(([p,h])=>h+'  '+p+'\n').join(''),'Checksum register mismatch');
  verifyIndexes(root,m.files);
  const counts=json(root,'03_september_calibration/historical_counts.json'), a=counts.stage_i,b=counts.stage_ii,c=counts.combined;
  for(const obj of [a,b,c]) {
    eq(Object.values(obj.providers).reduce((t,n)=>t+n,0),obj.invocations,'Provider totals mismatch');
    must([obj.invocations,obj.unique_runs,...Object.values(obj.providers)].every(n=>Number.isSafeInteger(n)&&n>=0),'Invalid count');
  }
  eq(c.run_overlap,0,'Run overlap is unresolved');eq(c.invocation_overlap,0,'Invocation overlap is unresolved');
  eq(c.unique_runs,a.unique_runs+b.unique_runs,'Unique run total mismatch');
  eq(c.invocations,a.invocations+b.invocations,'Attempt total mismatch');
  for(const k of ['mock','scripted','nvidia_vllm'])eq(c.providers[k],(a.providers[k]||0)+(b.providers[k]||0),'Provider cohort mismatch: '+k);
  eq(b.usage_ids_linked+b.usage_unmatched,b.usage_ids,'Usage denominator mismatch');
  eq(b.outcomes.success+b.outcomes.explicit_abstention,b.invocations,'Calibration outcome mismatch');
  const p=json(root,'04_phase1a/protected_archive_references.json');
  eq(p.status,'BLOCKED_BY_CUSTODIAN_ACCESS','Fabricated scientific closure');
  for(const k of ['executed_plan_sha256','approval','observed_counts'])eq(p[k],null,'Unverified execution field: '+k);
  eq(p.reference_plan_sha256,'b0f5228a81fdba27fdccbb869a55428c7788bede8df0a2b5f8a2dc14719e0125','Unexpected communicated plan reference');
  must(Array.isArray(p.archives)&&p.archives.length===2,'Archive reference schema');
  const handled=new Set();
  const expected={'PHASE1A_PRIMARY':'a629cf3ff98ec1fa99034a0e72ab43cde00e818241285c8360cfc01e2e437b37',
                  'REPORT_AMENDMENT':'321bcc2d4225eb3f14e76c96bc227daf71d3d797662b114180b81b5fa583afea'};
  for(const x of p.archives){
    must(!handled.has(x.id)&&Object.hasOwn(expected,x.id)&&x.ciphertext_sha256===expected[x.id]&&x.plaintext_verified===false,'Unverified plaintext or invalid protected reference');
    handled.add(x.id);
  }
  const gaps=json(root,'09_missing_evidence/gap_status.json');
  must(Array.isArray(gaps.items)&&gaps.items.length===11,'G01–G11 missing');
  for(let i=0;i<11;i++){
    const row=gaps.items[i];
    eq(row.id,'G'+String(i+1).padStart(2,'0'),'Gap ID order');
    eq(row.status,['BLOCKED_BY_CUSTODIAN_ACCESS','BLOCKED_BY_CUSTODIAN_ACCESS','BLOCKED_BY_CUSTODIAN_ACCESS','EXTERNAL_SOURCE_REQUIRED','BLOCKED_BY_CUSTODIAN_ACCESS','NOT_FOUND','EXTERNAL_SOURCE_REQUIRED','RESOLVED_FOR_EXPORTED_ATTEMPT_LEDGER_ONLY','INCOMPLETE','EXTERNAL_SOURCE_REQUIRED','PARTIAL'][i],'Unverified gap closure');
  }
  return {files:m.files.length,runCount:c.unique_runs,invocations:c.invocations,protectedStatus:p.status};
}
// Check staged Git bytes against the approved worktree evidence. Nothing from
// the operator's recovery directories is consulted.
export function verifyStaged(repo) {
  const root=join(repo,'evidence');const result=verify(root);
  const note='docs/phase1a/integrations/HISTORICAL_EVIDENCE_ARCHIVE_INTEGRATION.md';
  const git=args=>{
    const r=spawnSync('git',args,{cwd:repo,maxBuffer:2_000_000});
    must(r.status===0,'Git index check failed');return r.stdout;
  };
  const staged=git(['diff','--cached','--name-only','-z']).toString().split('\0').filter(Boolean).sort();
  const wanted=[...list(root).map(p=>'evidence/'+p),note].sort();
  eq(JSON.stringify(staged),JSON.stringify(wanted),'Staged paths differ from the approved integration');
  for(const p of staged)eq(sha(git(['show',':'+p])),sha(read(repo,p)),'Staged bytes differ: '+p);
  return {...result,stagedFiles:staged.length,stagedBytes:staged.reduce((n,p)=>n+read(repo,p).length,0)};
}
// Node resolves the module URL through junctions, but argv can retain the alias.
if(process.argv[1]&&realpathSync(process.argv[1])===realpathSync(fileURLToPath(import.meta.url))){
  try {console.log(JSON.stringify(process.argv[2]==='--staged'?verifyStaged(process.cwd()):verify(fileURLToPath(new URL('..',import.meta.url))),null,2));}
  catch(e){console.error(e.message);process.exitCode=1;}
}
