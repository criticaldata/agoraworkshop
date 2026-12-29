"""Optional offline integration test, only synthetic fixtures at pinned Git blobs.

Requires Node 24, npm ci at repository root and local Git objects for #43 and
the frozen scorer. No untrusted archive input or retrieval from the network.
"""
import hashlib
import json
import subprocess
from collections import Counter
from itertools import product
from math import isclose
from pathlib import Path

from individual import CHILD, LABELS, PARENT, Rating, reconcile

ROOT = Path(__file__).resolve().parents[2]
FROZEN = '2ad3d49398b54c82d8b2009f4b8c2641e1e5aac6'
SYNTH = '6e2d1815af19c61c054adebeb7e122a2e6b46ece'


def source(commit, path, sha):
    raw = subprocess.check_output(['git', 'show', commit + ':' + path], cwd=ROOT)
    if hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest() != sha:
        raise ValueError('Unexpected source object')
    return raw.decode('utf-8')


def cases():
    """Exercise the actual synthetic export, not just matching equations."""
    ref = source(FROZEN, 'src/phase1a/wp06/reliability.ts',
                 '013bf288993f1beb0dad71ec9ca2092ce9df3c26')
    hashing = source(SYNTH, 'src/config/hash.ts', '56838f231cb292116d069dd513fdd99fcc2f90a1')
    archive = source(SYNTH, 'tools/wp06-synthetic/archive.ts',
                     '0a717ab041b394f78bdbb3857cf01dcf43b62905')
    toys = source(SYNTH, 'tests/phase1aWp06Synthetic.test.ts',
                  '46328dbd7d56dd9446b1683aed1573b8cf8012a3')
    # Combine pinned units in memory, sharing imports. Do not execute Vitest hooks.
    script = ("import { z } from 'zod';\n" + hashing + ref +
              archive[archive.index('// Closed synthetic subset'):] +
              "\n{\n" + toys[toys.index('const linen'):toys.index('function audit(')] + """
const states = [['PRESENT','PRESENT'], ['PRESENT','ABSENT'], ['PRESENT','NOT_ASSESSABLE'],
  ['PRESENT',null], ['ABSENT',null], ['ABSENT','NOT_ASSESSABLE'],
  ['NOT_ASSESSABLE',null], ['NOT_ASSESSABLE','NOT_ASSESSABLE'], [null,null]];
const out = [];
function emit(f) {
  const input = f.raw(), trust = pins(input);
  const text = replaySyntheticExport(input,trust);
  if (text !== JSON.parse(input).annotations_json) throw Error('Lossy replay');
  const data = JSON.parse(text);
  const stats = {};
  for (const c of Object.keys(f.codebook.labels)) {
    stats[c] = nominalReliability(data.propositions.map(p=>p.proposition_id),
      data.ratings.filter(r=>r.construct===c).map(r=>({
        item_id:r.proposition_id, coder_id:r.coder_id, label:r.label})));
  }
  out.push({data,stats,audit:auditSyntheticBatch([input],trust)[0]});
}
for (const left of states) for (const right of states) {
  const f = fixture();
  f.data.ratings = f.data.ratings.filter(r=>{
    if (r.construct==='report_retention') return true;
    const l = [left,right][f.data.coder_ids.indexOf(r.coder_id)][r.construct==='public_dissent'?0:1];
    if (!l) return false;
    r.label=l;
    if (l!=='PRESENT') r.evidence=[];
    return true;
  });
  emit(f);
}
const scale = [...toyBook(linen.version).labels.report_retention,null];
for (const a of scale) for (const b of scale) emit(fixture(linen,'toy-knot',[[a,b]]));
emit(fixture(linen,'toy-knot',[]));
emit(fixture(linen,'toy-knot',[[null,'FULL'],['PARTIAL','FULL'],['FULL','FULL'],['ABSENT','DISTORTED']]));
console.log(JSON.stringify(out));
}
""")
    return json.loads(subprocess.check_output(
        ['node', '--input-type=module-typescript', '-'], cwd=ROOT, input=script.encode()))


def same(a, b):
    if a is None or b is None:
        assert a is b
    else:
        assert isclose(a, b, rel_tol=0, abs_tol=1e-12), (a, b)


def check(record, construct):
    data = record['data']
    w, readers = data['run_id'], data['coder_ids']
    units = [(w, p['proposition_id']) for p in data['propositions']]
    ratings = [Rating(w, r['proposition_id'], r['construct'], r['coder_id'],
                      r['annotation_id'], r['label'], evidence_count=len(r['evidence']))
               for r in data['ratings']]
    # Both returns are declared by this synthetic test, not inferred from a missing cell.
    d = reconcile([w], units, readers, [(w, r) for r in readers], ratings, construct,
                  no_report=(), complete=data['inventory_status'] == 'DECLARED_COMPLETE')
    a, b = record['stats'][construct], record['audit'][construct]
    counts = sum(d['reader_states'].values(), Counter())
    assert d['original_units'] == a['planned_items'] == len(units)
    assert sum(counts.values()) == d['original_slots'] == 2 * len(units)
    for k, v in [('structural','structural_blanks'), ('blocked_by_parent','blocked_by_parent'),
                 ('missing','missing'), ('nonassessable','not_assessable'), ('assessable','assessable')]:
        assert counts[k] == b[v]
    assert counts['assessable'] == a['assessable_ratings']
    cells = [c for r in d['ledger'] for c in r['readers']]
    assert sum(c['placeholder'] for c in cells) == b['legacy_placeholders']
    assert sum(c['label'] == 'NOT_ASSESSABLE' for c in cells) == a['not_assessable_ratings']
    assert d['candidate_pairs'] == a['pairable_items'] == b['pairable_items']
    if construct == CHILD:
        assert record['audit']['preservation_eligibility']['denominator'] == d['applicable_denominator']
    if d['view'] is None:
        assert construct == CHILD and d['analysis'] is None
        return 'blocked'
    analysis = d['analysis']
    assert analysis['paired'] == d['candidate_pairs']
    assert analysis['applicable'] == len(units)-d['pair_states']['structural']
    estimates = analysis['estimates']
    for ref, other, key in [('observed_agreement','observed_agreement','agreement'),
                            ('krippendorff_alpha','alpha','alpha')]:
        same(estimates[key], a[ref])
        same(estimates[key], b[other])
    sparse = a['pairwise'][0]['confusion_matrix'] if a['pairwise'] else {}
    mapping = {tuple(json.loads(pair)): count for pair, count in sparse.items()}
    labels = LABELS[construct]
    assert analysis['matrix'] == [[mapping.get((x, y), 0) for y in labels] for x in labels]
    return 'projected'


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions must be enabled')
    fixtures = cases()
    assert len(fixtures) == 119
    counts = Counter(check(f, c) for f, c in product(fixtures, LABELS))
    assert counts == {'projected': 296, 'blocked': 61}
    print(json.dumps(dict(exports=len(fixtures), projections=counts, tolerance=1e-12)))
