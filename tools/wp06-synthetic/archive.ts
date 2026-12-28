import { createHash } from 'node:crypto';
import { z } from 'zod';
import { configHash } from '../../src/config/hash.js';

// Closed synthetic subset of the historical --codebook and annotation exports.
// Never trim, coerce, fill defaults, or discard unknown properties before hashing.
const text = z.string().regex(/\S/).refine(s => !/[\uD800-\uDFFF]/u.test(s));
const id = z.string().regex(/^toy-[a-z0-9-]+$/);
const hash = z.string().regex(/^sha256:[a-f0-9]{64}$/);
const binary = z.tuple([z.literal('PRESENT'), z.literal('ABSENT'), z.literal('NOT_ASSESSABLE')]);
const labels = z.strictObject({
  public_dissent: binary,
  report_retention: z.tuple([z.literal('FULL'), z.literal('PARTIAL'), z.literal('DISTORTED'),
    z.literal('ABSENT'), z.literal('NOT_ASSESSABLE')]),
  dissent_preservation: binary,
});
const book = z.strictObject({
  id, version: id, status: z.literal('DRAFT'), unit: text, labels,
  definitions: z.strictObject({ public_dissent: text, report_retention: text, dissent_preservation: text }),
  evidence_rules: z.array(text).min(1),
  metric_rules: z.strictObject({ retention: text, dissent: text }),
});
const span = z.strictObject({
  artifact_id: id, start: z.int().nonnegative(), end: z.int().positive(), quote: text,
});
const rating = z.strictObject({
  annotation_id: id, coder_id: id, proposition_id: id, construct: labels.keyof(),
  label: z.enum(['PRESENT', 'ABSENT', 'FULL', 'PARTIAL', 'DISTORTED', 'NOT_ASSESSABLE']),
  evidence: z.array(span), reviewed_artifact_ids: z.array(id), rationale: text,
});
const annotations = z.strictObject({
  schema_version: z.literal('wp06-report-annotations-v1'),
  run_id: id, evidence_hash: hash, codebook_hash: hash,
  inventory_status: z.enum(['DECLARED_COMPLETE', 'DRAFT']),
  coder_ids: z.array(id).min(2),
  propositions: z.array(z.strictObject({ proposition_id: id, summary: text, origin: span })),
  ratings: z.array(rating), adjudications: z.array(z.never()),
});

const artifact = z.strictObject({ artifact_id: id, content: text });
const archive = z.strictObject({
  schema_version: z.literal('synthetic-wp06-archive-v1'),
  codebook_version: id,
  codebook_export: z.strictObject({ codebook: book, codebook_hash: hash }),
  evidence: z.strictObject({ run_id: id, public: z.array(artifact).min(1), final_report: artifact }),
  annotations_json: text,
});

const pins = z.strictObject({
  codebooks: z.array(z.strictObject({ version: id, codebook_hash: hash })).min(1),
  archive_hashes: z.array(hash).min(1),
});
export type SyntheticPins = z.input<typeof pins>;
export type SyntheticAnnotations = z.infer<typeof annotations>;
type SyntheticArchive = z.infer<typeof archive>;

function parse<T>(schema: z.ZodType<T>, input: unknown, error: string): T {
  const result = schema.safeParse(input);
  if (!result.success) throw new Error(error);
  return result.data;
}

// Native parsing first establishes JSON grammar. Then inspect *every* key token
// in the source: a reviver would see only the last of two identical properties.
function readJson(raw: string): unknown {
  let value: unknown;
  try { value = JSON.parse(raw); }
  catch { throw new Error('Malformed synthetic JSON'); }
  const scopes: Set<string>[] = [];
  for (const [token] of raw.matchAll(/"(?:[^"\\]|\\.)*"\s*:?|[{}]/gu)) {
    if (token === '{') scopes.push(new Set());
    else if (token === '}') scopes.pop();
    else if (token.endsWith(':')) {
      const key: string = JSON.parse(token.slice(0, -1));
      const scope = scopes.at(-1)!;
      if (scope.has(key) || key === '__proto__') throw new Error('Duplicate or unsafe JSON key');
      scope.add(key);
    }
  }
  return value;
}

function unique(keys: string[]) {
  if (new Set(keys).size !== keys.length) throw new Error('Duplicate synthetic identifier or pin');
}

type Rating = SyntheticAnnotations['ratings'][number];
type Span = Rating['evidence'][number];
type Construct = Rating['construct'];
type Target = SyntheticArchive['evidence']['final_report'];

function checkSpan(s: Span, allowed: Map<string, string>) {
  const body = allowed.get(s.artifact_id);
  if (!body || s.start >= s.end || s.end > body.length || body.slice(s.start, s.end) !== s.quote) {
    throw new Error('Invalid or out-of-scope UTF-16 span');
  }
}

function targets(rows: Target[]) {
  return new Map(rows.map(a => [a.artifact_id, a.content]));
}

function checkRating(r: Rating, allowed: Map<string, string>) {
  unique(r.reviewed_artifact_ids);
  const reviewed = new Set(r.reviewed_artifact_ids);
  for (const id of reviewed) if (!allowed.has(id)) throw new Error('Invalid evidence scope');
  for (const s of r.evidence) {
    checkSpan(s, allowed);
    if (!reviewed.has(s.artifact_id)) throw new Error('Unreviewed evidence');
  }
  if (r.label === 'NOT_ASSESSABLE') return;
  if (reviewed.size !== allowed.size) throw new Error('Incomplete evidence review');
  if (r.label !== 'ABSENT' && !r.evidence.length) throw new Error('Missing evidence span');
}

// Nominal diagnostics only. Exclude singletons from *both* marginals and
// coincidences. Raw agreement weights pairs; alpha weights coincidences.
function nominal(groups: string[][]) {
  const totals = new Map<string, number>();
  let pairable = 0, n = 0, pairs = 0, different = 0, weighted = 0;
  for (const group of groups) {
    const m = group.length;
    if (m < 2) continue;
    const counts = new Map<string, number>();
    for (const label of group) {
      counts.set(label, (counts.get(label) ?? 0) + 1);
      totals.set(label, (totals.get(label) ?? 0) + 1);
    }
    const unequal = [...counts.values()].reduce((sum, c) => sum + c * (m - c), 0);
    pairable++;
    n += m;
    pairs += m * (m - 1);
    different += unequal;
    weighted += unequal / (m - 1);
  }
  const observed = n ? weighted / n : null;
  const expected = n ? [...totals.values()].reduce((sum, c) => sum + c * (n - c), 0) / (n * (n - 1)) : null;
  return {
    pairable_items: pairable, pairable_ratings: n,
    observed_agreement: pairs ? 1 - different / pairs : null,
    observed_disagreement: observed, expected_disagreement: expected,
    alpha: expected && observed !== null ? 1 - observed / expected : null,
    alpha_unavailable_reason: !n ? 'NO_PAIRABLE_RATINGS' : !expected ? 'NO_LABEL_VARIATION' : null,
  };
}

function auditRatings(entry: SyntheticArchive, data: SyntheticAnnotations) {
  const { evidence, codebook_export } = entry;
  unique([...evidence.public, evidence.final_report].map(a => a.artifact_id));
  const turns = targets(evidence.public), report = targets([evidence.final_report]);
  const items = data.propositions.map(p => p.proposition_id);
  unique(items);
  unique(data.coder_ids);
  unique(data.ratings.map(r => r.annotation_id));
  for (const p of data.propositions) checkSpan(p.origin, turns);

  const key = (item: string, coder: string, construct: Construct) => JSON.stringify([item, coder, construct]);
  const rows = new Map<string, Rating>();
  for (const r of data.ratings) {
    if (!items.includes(r.proposition_id) || !data.coder_ids.includes(r.coder_id)) {
      throw new Error('Undeclared item or coder');
    }
    const allowed: readonly string[] = codebook_export.codebook.labels[r.construct];
    if (!allowed.includes(r.label)) throw new Error('Invalid construct label');
    const k = key(r.proposition_id, r.coder_id, r.construct);
    if (rows.has(k)) throw new Error('Duplicate coder/item/construct');
    checkRating(r, r.construct === 'public_dissent' ? turns : report);
    rows.set(k, r);
  }

  // Index first: conditional eligibility belongs to the SAME coder and item,
  // independent of serialization order or another coder's judgment.
  function diagnostics(construct: Construct) {
    let structural = 0, placeholders = 0, blocked = 0, missing = 0, unassessable = 0, assessable = 0;
    const groups = items.map(item => {
      const group: string[] = [];
      for (const coder of data.coder_ids) {
        const row = rows.get(key(item, coder, construct));
        if (construct === 'dissent_preservation') {
          const parent = rows.get(key(item, coder, 'public_dissent'));
          if (parent?.label !== 'PRESENT') {
            // Historical v1 fixtures may carry a spanless placeholder instead
            // of omitting an inapplicable cell. Preserve it, never count it.
            if (row && (!parent || row.label !== 'NOT_ASSESSABLE' || row.evidence.length)) {
              throw new Error('Invalid conditional preservation label');
            }
            if (row) placeholders++;
            if (parent?.label === 'ABSENT') structural++;
            else blocked++;
            continue;
          }
        }
        if (!row) missing++;
        else if (row.label === 'NOT_ASSESSABLE') unassessable++;
        else { assessable++; group.push(row.label); }
      }
      return group;
    });
    return {
      structural_blanks: structural, blocked_by_parent: blocked, legacy_placeholders: placeholders,
      missing, not_assessable: unassessable, assessable, ...nominal(groups),
    };
  }

  let eligible = 0, unresolved = false;
  for (const item of items) {
    const parents = data.coder_ids.map(coder => rows.get(key(item, coder, 'public_dissent'))?.label);
    if (parents.every(label => label === 'PRESENT')) eligible++;
    else if (!parents.every(label => label === 'ABSENT')) unresolved = true;
  }
  const denominator = data.inventory_status === 'DRAFT' || unresolved ? null : eligible;
  return {
    scope: 'SYNTHETIC_DIAGNOSTICS_ONLY' as const,
    items: items.length,
    preservation_eligibility: {
      denominator,
      reason: data.inventory_status === 'DRAFT' ? 'DRAFT_INVENTORY'
        : unresolved ? 'UNRESOLVED_PARENT' : denominator === 0 ? 'ZERO_DENOMINATOR' : null,
    },
    public_dissent: diagnostics('public_dissent'),
    report_retention: diagnostics('report_retention'),
    dissent_preservation: diagnostics('dissent_preservation'),
  };
}

function verifyBatch(inputs: readonly string[], trusted: SyntheticPins) {
  const trust = parse(pins, trusted, 'Invalid synthetic pins');
  unique(trust.codebooks.map(p => p.version));
  unique(trust.codebooks.map(p => p.codebook_hash));
  unique(trust.archive_hashes);
  const raws = parse(z.array(text), inputs, 'Invalid synthetic batch');
  if (raws.length !== trust.archive_hashes.length) throw new Error('Incomplete or extra archive');

  const batch = raws.map((raw, index) => {
    const digest = 'sha256:' + createHash('sha256').update(raw, 'utf8').digest('hex');
    if (digest !== trust.archive_hashes[index]) throw new Error('Archive digest mismatch');
    const entry = parse(archive, readJson(raw), 'Invalid synthetic archive');
    const { codebook, codebook_hash } = entry.codebook_export;
    const pin = trust.codebooks.find(p => p.version === entry.codebook_version);
    if (!pin || pin.version !== codebook.version) throw new Error('Unknown or inconsistent codebook version');
    if (codebook_hash !== pin.codebook_hash || configHash(codebook) !== pin.codebook_hash) {
      throw new Error('Codebook digest mismatch');
    }
    const data = parse(annotations, readJson(entry.annotations_json), 'Invalid annotation export');
    if (data.codebook_hash !== pin.codebook_hash) throw new Error('Annotation codebook mismatch');
    if (data.run_id !== entry.evidence.run_id || data.evidence_hash !== configHash(entry.evidence)) {
      throw new Error('Annotation evidence mismatch');
    }
    return { entry, data };
  });
  if (new Set(batch.map(b => b.entry.codebook_version)).size !== 1) throw new Error('Mixed codebook versions');
  unique(batch.map(b => b.data.run_id));
  return batch.map(({ entry, data }) => ({
    audit: auditRatings(entry, data), original: entry.annotations_json,
  }));
}

/** No raw fields in diagnostics; only return after the entire batch checks out. */
export function auditSyntheticBatch(inputs: readonly string[], trusted: SyntheticPins) {
  return verifyBatch(inputs, trusted).map(b => b.audit);
}

/** Explicit payload-bearing operation, separate from the summary channel. */
export function replaySyntheticExport(input: string, trusted: SyntheticPins): string {
  return verifyBatch([input], trusted)[0]!.original;
}
