import { createHash } from 'node:crypto';
import { describe, expect, it, vi } from 'vitest';
import { canonicalize, configHash } from '../src/config/hash.js';
import {
  auditSyntheticBatch, replaySyntheticExport, type SyntheticAnnotations, type SyntheticPins,
} from '../tools/wp06-synthetic/archive.js';

// Any attempt to load file-based inputs through these modules fails in CI.
vi.mock('node:fs', () => ({}));
vi.mock('node:fs/promises', () => ({}));

const linen = { version: 'toy-linen', codebook_hash: 'sha256:c84998128b313125335c21af9cc2e40972deb1de336d571764accafdffa9fece' };
const cork = { version: 'toy-cork', codebook_hash: 'sha256:09306f808d56c42955af2d6c1c70712af592aba9db46b370fde215e1a59c5165' };

function toyBook(version: string) {
  return {
    id: 'toy-kite-atlas', version, status: 'DRAFT', unit: 'One cloud kite.',
    labels: {
      public_dissent: ['PRESENT', 'ABSENT', 'NOT_ASSESSABLE'],
      report_retention: ['FULL', 'PARTIAL', 'DISTORTED', 'ABSENT', 'NOT_ASSESSABLE'],
      dissent_preservation: ['PRESENT', 'ABSENT', 'NOT_ASSESSABLE'],
    },
    definitions: {
      public_dissent: 'The winds point apart.',
      report_retention: version === 'toy-linen' ? 'Match the sail.' : 'Match the sail and tail.',
      dissent_preservation: 'The chart keeps opposing arrows.',
    },
    evidence_rules: ['Read the wind cards.', 'Trace the chart.'],
    metric_rules: { retention: 'Count visible sails.', dissent: 'Only for opposing winds.' },
  };
}

type Rating = SyntheticAnnotations['ratings'][number];
type Label = Rating['label'];
const kite = '\u{1FA81}';
const canary = 'HUSHED-WINDMILL';
const digest = (s: string) => 'sha256:' + createHash('sha256').update(s).digest('hex');

// Only the test builder seals newly invented archives. Negative tests can
// deliberately re-seal bad envelopes to exercise the inner checks.
function pins(...raw: string[]): SyntheticPins {
  return { codebooks: [linen, cork], archive_hashes: raw.map(digest) };
}

function fixture(pin = linen, run_id = 'toy-knot', groups: (Label | null)[][] = [['FULL', 'FULL']]) {
  const codebook = toyBook(pin.version);
  const turn = { artifact_id: 'toy-streamer', content: kite + ' opposing winds' };
  const chart = { artifact_id: 'toy-chart', content: kite + ' sails, tails, arrows' };
  const evidence = {
    run_id, public: [turn, { artifact_id: 'toy-fan', content: 'An updraft.' }], final_report: chart,
  };
  const origin = { artifact_id: turn.artifact_id, start: 3, end: 11, quote: 'opposing' };
  const mark = { artifact_id: chart.artifact_id, start: 0, end: 2, quote: kite };
  const data: SyntheticAnnotations = {
    schema_version: 'wp06-report-annotations-v1', run_id, evidence_hash: configHash(evidence),
    codebook_hash: pin.codebook_hash, inventory_status: 'DECLARED_COMPLETE',
    coder_ids: Array.from({ length: Math.max(2, ...groups.map(g => g.length)) }, (_, j) => 'toy-loom-' + j),
    propositions: [], ratings: [], adjudications: [],
  };
  groups.forEach((group, i) => {
    const proposition_id = 'toy-sail-' + i;
    data.propositions.push({ proposition_id, summary: 'Wind card ' + i, origin: { ...origin } });
    data.coder_ids.forEach((coder_id, j) => {
      function add(construct: Rating['construct'], label: Label) {
        const isPublic = construct === 'public_dissent';
        data.ratings.push({
          annotation_id: 'toy-stitch-' + data.ratings.length, coder_id, proposition_id, construct, label,
          rationale: '  ' + canary + ' {"label": "gust", "label": "eddy"}  ',
          reviewed_artifact_ids: isPublic ? evidence.public.map(a => a.artifact_id) : [chart.artifact_id],
          evidence: label === 'NOT_ASSESSABLE' || label === 'ABSENT' ? [] : [{ ...(isPublic ? origin : mark) }],
        });
      }
      add('public_dissent', 'PRESENT');
      if (group[j]) add('report_retention', group[j]);
      add('dissent_preservation', 'PRESENT');
    });
  });
  const envelope = {
    schema_version: 'synthetic-wp06-archive-v1', codebook_version: pin.version,
    codebook_export: { codebook, codebook_hash: pin.codebook_hash }, evidence,
  };
  const raw = (annotations_json = JSON.stringify(data, null, 2) + '\n') =>
    JSON.stringify({ ...envelope, annotations_json });
  return { data, envelope, codebook, raw };
}

function audit(raw: string) {
  return auditSyntheticBatch([raw], pins(raw))[0]!;
}

describe('caller-pinned synthetic compatibility', () => {
  it('replays a frozen synthetic archive without deriving trust from the received bytes', () => {
    const f = fixture();
    const trust = {
      codebooks: [linen],
      archive_hashes: ['sha256:3c4057103711195ef6c506f74ca18a39cf8fbab395add75db463efdde9dfecbb'],
    };
    expect(replaySyntheticExport(f.raw(), trust)).toBe(JSON.stringify(f.data, null, 2) + '\n');
    f.data.ratings[0]!.rationale += ' Added stitch.';
    expect(() => replaySyntheticExport(f.raw(), trust)).toThrow(/Archive digest/);
  });

  it.each([linen, cork])('matches a frozen canonical digest for $version, independent of key order', pin => {
    const f = fixture(pin);
    expect(configHash(f.codebook)).toBe(pin.codebook_hash);
    f.envelope.codebook_export.codebook = { ...f.codebook, definitions: {
      dissent_preservation: f.codebook.definitions.dissent_preservation,
      report_retention: f.codebook.definitions.report_retention,
      public_dissent: f.codebook.definitions.public_dissent,
    } };
    expect(audit(f.raw()).scope).toBe('SYNTHETIC_DIAGNOSTICS_ONLY');
  });

  it('replays the old hash-only v1 export byte-for-byte, preserving blanks, order and escapes', () => {
    const f = fixture();
    f.data.ratings.reverse();
    const original = JSON.stringify(f.data, null, 3).replaceAll(kite, '\\ud83e\\ude81') + '\r\n';
    const raw = f.raw(original);
    const replay = replaySyntheticExport(raw, pins(raw));
    expect(replay).toBe(original);
    expect(JSON.parse(replay)).toStrictEqual(f.data);
    expect(canonicalize(JSON.parse(replay))).toBe(canonicalize(f.data));
    expect(audit(f.raw(replay))).toEqual(audit(raw));
  });

  it('has no default pins, ambiguous pins or version fallback', () => {
    const raw = fixture().raw();
    for (const codebooks of [[], [cork], [linen, linen], [linen, { ...cork, version: linen.version }],
      [linen, { ...linen, version: cork.version }]]) {
      expect(() => auditSyntheticBatch([raw], { ...pins(raw), codebooks })).toThrow();
    }
    expect(() => auditSyntheticBatch([], pins())).toThrow();
    expect(() => replaySyntheticExport(raw, pins())).toThrow();
  });

  it('rejects missing, unknown and spoofed declarations even when the archive is re-sealed', () => {
    const f = fixture();
    expect(() => audit(f.raw().replace('synthetic-wp06-archive-v1', 'toy-other'))).toThrow(/archive/);
    expect(() => audit(f.raw().replace('wp06-report-annotations-v1', 'toy-other'))).toThrow(/annotation/);
    expect(() => audit(f.raw(JSON.stringify({ ...f.data, schema_version: undefined })))).toThrow(/annotation/);
    expect(() => audit(f.raw(JSON.stringify({ ...f.data, codebook_hash: undefined })))).toThrow(/annotation/);
    expect(() => audit(f.raw().replace('"codebook_version":"toy-linen",', ''))).toThrow(/archive/);
    expect(() => audit(f.raw().replace('"version":"toy-linen",', ''))).toThrow(/archive/);
    expect(() => audit(f.raw().replaceAll('toy-linen', 'toy-rubber'))).toThrow(/version/);
    f.envelope.codebook_version = cork.version;
    expect(() => audit(f.raw())).toThrow(/version/);
    f.codebook.version = cork.version;
    f.envelope.codebook_export.codebook_hash = f.data.codebook_hash = cork.codebook_hash;
    expect(() => audit(f.raw())).toThrow(/Codebook digest/);
  });

  it('checks declared, recomputed, externally pinned and annotation hashes independently', () => {
    const f = fixture();
    f.data.codebook_hash = cork.codebook_hash;
    expect(() => audit(f.raw())).toThrow(/Annotation codebook/);
    f.data.codebook_hash = linen.codebook_hash;
    f.envelope.codebook_export.codebook_hash = cork.codebook_hash;
    expect(() => audit(f.raw())).toThrow(/Codebook digest/);
    f.envelope.codebook_export.codebook_hash = linen.codebook_hash;
    f.codebook.evidence_rules.reverse();
    expect(() => audit(f.raw())).toThrow(/Codebook digest/);
    f.codebook.definitions.report_retention += ' Count the bow.';
    f.envelope.codebook_export.codebook_hash = f.data.codebook_hash = configHash(f.codebook);
    expect(() => audit(f.raw())).toThrow(/Codebook digest/);
  });

  it('checks exact ordered archive membership and rejects mixed versions and duplicate units', () => {
    const a = fixture().raw(), b = fixture(linen, 'toy-spool').raw(), c = fixture(cork, 'toy-ring').raw();
    const ab = pins(a, b);
    expect(auditSyntheticBatch([a, b], ab)).toHaveLength(2);
    expect(() => auditSyntheticBatch([a, c], pins(a, c))).toThrow(/Mixed/);
    for (const batch of [[b, a], [a], [a, b, c], [a, a], [a, b + ' '], [a, b.replace(canary, 'BREEZE')]]) {
      expect(() => auditSyntheticBatch(batch, ab)).toThrow(/archive/i);
    }
    expect(() => auditSyntheticBatch([a, a], pins(a, a))).toThrow(/Duplicate/);
    expect(() => auditSyntheticBatch([a, a + ' '], pins(a, a + ' '))).toThrow(/Duplicate/);
  });

  it('rejects broken links and altered evidence even outside a quoted span', () => {
    const f = fixture();
    f.envelope.evidence.public[1]!.content += ' Changed.';
    expect(() => audit(f.raw())).toThrow(/evidence mismatch/);
    f.data.evidence_hash = configHash(f.envelope.evidence);
    f.data.run_id = 'toy-reel';
    expect(() => audit(f.raw())).toThrow(/evidence mismatch/);
    f.data.run_id = f.envelope.evidence.run_id;
    f.envelope.evidence.final_report.artifact_id = f.envelope.evidence.public[0]!.artifact_id;
    f.data.evidence_hash = configHash(f.envelope.evidence);
    expect(() => audit(f.raw())).toThrow(/Duplicate/);
  });
});

describe('synthetic input boundary', () => {
  it('rejects literal and escaped duplicate keys in raw outer, nested and inner JSON', () => {
    const f = fixture();
    const old = JSON.stringify(f.data);
    for (const raw of [
      f.raw().replace('{', '{"codebook_version":"toy-linen",'),
      f.raw().replace('"version":', '"\\u0076ersion":"toy-cork","version":'),
      f.raw(old.replace('"start":', '"start":88,"start":')),
      f.raw(old.replace('"label":', '"l\\u0061bel":"ABSENT","label":')),
      f.raw(old.replace('{', '{"__proto__":{},')),
    ]) {
      expect(() => audit(raw)).toThrow(/JSON key/);
      expect(() => replaySyntheticExport(raw, pins(raw))).toThrow(/JSON key/);
    }
  });

  it.each([
    'coder', 'proposition', 'annotation', 'rating key', 'reviewed target', 'unknown coder', 'unknown item',
  ])('rejects duplicate or undeclared references: %s', kind => {
    const { data, raw } = fixture();
    const first = data.ratings[0]!;
    if (kind === 'coder') data.coder_ids.push(first.coder_id);
    if (kind === 'proposition') data.propositions.push(data.propositions[0]!);
    if (kind === 'annotation') data.ratings[1]!.annotation_id = first.annotation_id;
    if (kind === 'rating key') data.ratings.push({ ...first, annotation_id: 'toy-another' });
    if (kind === 'reviewed target') first.reviewed_artifact_ids.push(first.reviewed_artifact_ids[0]!);
    if (kind === 'unknown coder') first.coder_id = 'toy-new';
    if (kind === 'unknown item') first.proposition_id = 'toy-new';
    expect(() => audit(raw())).toThrow(/Duplicate|Undeclared/);
  });

  it('rejects mismatched labels, empty rationales and missing or ineligible evidence', () => {
    const f = fixture();
    const parent = f.data.ratings[0]!;
    parent.reviewed_artifact_ids.pop();
    parent.label = 'ABSENT';
    expect(() => audit(f.raw())).toThrow(/Incomplete/);
    parent.reviewed_artifact_ids.push(f.envelope.evidence.public[1]!.artifact_id);
    parent.label = 'PRESENT';
    const row = f.data.ratings[1]!;
    row.label = 'PRESENT';
    expect(() => audit(f.raw())).toThrow(/construct label/);
    row.label = 'PARTIAL';
    row.evidence = [];
    expect(() => audit(f.raw())).toThrow(/Missing evidence/);
    row.evidence = [f.data.propositions[0]!.origin];
    expect(() => audit(f.raw())).toThrow(/out-of-scope/);
    row.label = 'ABSENT';
    row.evidence = [];
    row.reviewed_artifact_ids = [];
    expect(() => audit(f.raw())).toThrow(/Incomplete/);
    row.rationale = '  ';
    expect(() => audit(f.raw())).toThrow(/Invalid annotation/);
  });

  it('requires exact UTF-16 slices with intact surrogate pairs for origins and judgments', () => {
    const f = fixture();
    expect(audit(f.raw()).items).toBe(1);
    const span = f.data.ratings[1]!.evidence[0]!;
    for (const [start, end, quote] of [
      [0, 1, kite], [0, 1, kite[0]], [0, 2, 'xx'], [0, 99, f.envelope.evidence.final_report.content],
      [0.5, 2, kite], [2, 2, kite],
    ]) {
      Object.assign(span, { start, end, quote });
      expect(() => audit(f.raw())).toThrow();
    }
    Object.assign(span, { start: 0, end: 2, quote: kite });
    f.data.propositions[0]!.origin.start--; // Code point index, not code unit index.
    expect(() => audit(f.raw())).toThrow(/UTF-16/);
  });
});

describe('conditional cells and nominal diagnostics, not official scoring', () => {
  it.each(['ABSENT', 'NOT_ASSESSABLE', null] as const)('rejects preservation without same-coder PRESENT (%s)', parent => {
    const f = fixture();
    if (parent === null) f.data.ratings.shift();
    else f.data.ratings[0]!.label = parent;
    f.data.ratings.reverse();
    expect(() => audit(f.raw())).toThrow(/conditional/);
    f.data.ratings.find(r => r.construct === 'dissent_preservation' && r.coder_id === f.data.coder_ids[0])!.label = 'ABSENT';
    expect(() => audit(f.raw())).toThrow(/conditional/);
  });

  it('keeps structural blanks and old placeholders out of missingness and zero-denominator agreement', () => {
    const f = fixture();
    for (const r of f.data.ratings) {
      if (r.construct === 'report_retention') continue;
      r.label = r.construct === 'public_dissent' ? 'ABSENT' : 'NOT_ASSESSABLE';
      r.evidence = [];
    }
    f.data.ratings.pop(); // One v1 placeholder and one omitted conditional cell.
    const raw = f.raw(), result = audit(raw);
    expect(result.preservation_eligibility).toEqual({ denominator: 0, reason: 'ZERO_DENOMINATOR' });
    expect(result.dissent_preservation).toMatchObject({
      structural_blanks: 2, legacy_placeholders: 1, missing: 0, not_assessable: 0, assessable: 0,
      pairable_items: 0, observed_agreement: null, alpha: null, alpha_unavailable_reason: 'NO_PAIRABLE_RATINGS',
    });
    expect(JSON.parse(replaySyntheticExport(raw, pins(raw)))).toStrictEqual(f.data);
  });

  it('does not count structural blanks as matches when only one parent is positive', () => {
    const f = fixture();
    f.data.ratings[3]!.label = 'ABSENT';
    f.data.ratings.pop();
    const out = audit(f.raw());
    expect(out.preservation_eligibility).toEqual({ denominator: null, reason: 'UNRESOLVED_PARENT' });
    expect(out.dissent_preservation).toMatchObject({
      structural_blanks: 1, assessable: 1, pairable_ratings: 0, observed_agreement: null, alpha: null,
    });
  });

  it('distinguishes blocked, genuinely missing and explicitly unassessable cells', () => {
    const f = fixture();
    f.data.ratings.pop();
    const child = f.data.ratings[2]!;
    child.label = 'NOT_ASSESSABLE';
    child.evidence = [];
    expect(audit(f.raw()).dissent_preservation).toMatchObject({
      missing: 1, not_assessable: 1, structural_blanks: 0, blocked_by_parent: 0,
    });
    f.data.ratings[3]!.label = 'NOT_ASSESSABLE';
    const out = audit(f.raw());
    expect(out.dissent_preservation).toMatchObject({ blocked_by_parent: 1, missing: 0, not_assessable: 1 });
    expect(out.preservation_eligibility).toEqual({ denominator: null, reason: 'UNRESOLVED_PARENT' });
    f.data.inventory_status = 'DRAFT';
    expect(audit(f.raw()).preservation_eligibility).toEqual({ denominator: null, reason: 'DRAFT_INVENTORY' });
  });

  it('keeps constant categories distinct from no pairs', () => {
    expect(audit(fixture().raw()).report_retention).toMatchObject({
      observed_agreement: 1, expected_disagreement: 0, alpha: null, alpha_unavailable_reason: 'NO_LABEL_VARIATION',
    });
    const empty = audit(fixture(linen, 'toy-empty', []).raw());
    expect(empty.report_retention).toMatchObject({ observed_agreement: null, alpha: null });
    expect(empty.preservation_eligibility.reason).toBe('ZERO_DENOMINATOR');
  });

  it('matches hand-calculated nominal disagreement, including negative alpha', () => {
    const f = fixture(linen, 'toy-cloud', [['FULL', 'FULL'], ['FULL', 'ABSENT'], ['ABSENT', 'ABSENT']]);
    const d = audit(f.raw()).report_retention;
    expect(d.observed_disagreement).toBeCloseTo(1 / 3);
    expect(d.expected_disagreement).toBeCloseTo(3 / 5);
    expect(d.alpha).toBeCloseTo(4 / 9);
    const split = fixture(linen, 'toy-gust', [['FULL', 'PARTIAL'], ['FULL', 'PARTIAL']]);
    expect(audit(split.raw()).report_retention.alpha).toBeCloseTo(-0.5);
  });

  it('weights unequal group sizes by coincidences and excludes singletons from marginals', () => {
    const f = fixture(cork, 'toy-wing', [
      ['FULL', 'FULL', 'FULL'], ['FULL', 'DISTORTED', null], ['PARTIAL', 'NOT_ASSESSABLE', null],
    ]);
    const d = audit(f.raw()).report_retention;
    expect(d).toMatchObject({ pairable_ratings: 5, assessable: 6, not_assessable: 1, missing: 2, observed_agreement: .75 });
    expect(d.alpha).toBeCloseTo(0);
  });
});

describe('synthetic privacy and CI isolation', () => {
  it('emits aggregate diagnostics without payload fields, identifiers, quotes, hashes or rationales', () => {
    const raw = fixture().raw();
    const output = JSON.stringify(audit(raw));
    for (const token of ['toy-', kite, 'opposing', 'sails', 'Wind card', 'sha256:', 'annotation_id', canary]) {
      expect(output).not.toContain(token);
    }
  });

  it('rejects extra channels and malformed JSON without echoing untrusted data or returning partial results', () => {
    const f = fixture(cork, 'toy-last');
    const first = fixture(cork, 'toy-first').raw();
    for (const bad of [
      canary, f.raw('{"invalid":' + canary),
      f.raw().replace('{', '{"' + canary + '":"extra",'),
      f.raw(JSON.stringify({ ...f.data, notes: canary })),
      f.raw(JSON.stringify({ ...f.data, adjudications: [canary] })),
      f.raw().replace('"public":[{', '"public":[{"hidden":"' + canary + '",'),
    ]) {
      expect(() => auditSyntheticBatch([first, bad], pins(first, bad)))
        .toThrow(/^(Malformed synthetic JSON|Invalid synthetic archive|Invalid annotation export)$/);
      expect(() => replaySyntheticExport(bad, pins(bad)))
        .toThrow(/^(Malformed synthetic JSON|Invalid synthetic archive|Invalid annotation export)$/);
    }
  });
});
