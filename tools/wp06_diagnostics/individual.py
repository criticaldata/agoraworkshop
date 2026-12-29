"""Synthetic-only, pre-adjudication WP06 projection. No data or release I/O."""
from collections import Counter
from dataclasses import dataclass

from agreement import analyze
from pair_view import derive


PARENT = 'public_dissent'
CHILD = 'dissent_preservation'
NA = 'NOT_ASSESSABLE'
LABELS = {PARENT: ('PRESENT', 'ABSENT'), CHILD: ('PRESENT', 'ABSENT'),
          'report_retention': ('FULL', 'PARTIAL', 'DISTORTED', 'ABSENT')}


@dataclass(frozen=True)
class Rating:
    workshop: str
    unit: str
    construct: str
    reader: str
    annotation_id: str
    label: str
    stage: str = 'original'
    evidence_count: int = 0  # for identifying spanless historical placeholders only


def _id(value):
    if not isinstance(value, str) or not value or value.strip() != value:
        raise ValueError('Invalid or noncanonical identifier')
    return value


def _unique(values):
    items = list(values)
    if len(items) != len(set(items)):
        raise ValueError('Duplicate declaration')
    return set(items)


def _cell(rating, parent, conditional, no_report, submitted):
    label = rating.label if rating else None
    gate = parent.label if parent else None
    applicable = True
    if no_report:
        applicable = False
    elif conditional:
        applicable = {'PRESENT': True, 'ABSENT': False}.get(gate)

    if applicable is not True:
        if rating and (label != NA or rating.evidence_count or (conditional and not parent and not no_report)):
            raise ValueError('Invalid conditional preservation or no-report rating')
        state = 'structural' if applicable is False else 'blocked_by_parent'
    elif not rating:
        state = 'missing'
    else:
        state = 'nonassessable' if label == NA else 'assessable'
    return dict(state=state, applicable=applicable, available=bool(rating),
                submitted=submitted, label=label,
                annotation_id=rating.annotation_id if rating else None,
                parent_label=gate, parent_id=parent.annotation_id if parent else None,
                placeholder=applicable is not True and bool(rating))


def reconcile(workshops, inventory, readers, submissions, ratings, construct, *,
              complete, no_report, draws=5000):
    """One declared inventory, ordered pair and construct. Other constructs stay separate.

    Input is a synthetic projection AFTER evidence validation, never a substitute for it.
    The presence of an independent return must be declared, not inferred from labels.
    """
    if complete is not True or construct not in LABELS:
        raise ValueError('Require complete inventory and one supported construct')
    readers = tuple(_id(r) for r in readers)
    if len(_unique(readers)) != 2:
        raise ValueError('Require two distinct ordered readers')
    sites = _unique(_id(w) for w in workshops)
    units = _unique((_id(w), _id(u)) for w, u in inventory)
    if no_report is None or isinstance(no_report, (str, bytes)):
        raise ValueError("Explicit no-report collection required")
    absent = _unique(_id(w) for w in no_report)
    planned = {(w, r) for w in sites for r in readers}
    supplied = _unique((_id(w), _id(r)) for w, r in submissions)
    if not absent <= sites or not supplied <= planned or any(w not in sites for w, _ in units):
        raise ValueError('Undeclared workshop or reader')

    index, identifiers = {}, set()
    for row in ratings:
        key = (row.workshop, row.unit, row.reader, row.construct)
        if row.stage != 'original':
            raise ValueError('Keep adjudication separate')
        if (row.workshop, row.unit) not in units or (row.workshop, row.reader) not in supplied:
            raise ValueError('Undeclared unit or absent submission')
        # workshop is the original run_id, not a display alias.
        identity = (row.workshop, _id(row.annotation_id))
        if key in index or identity in identifiers:
            raise ValueError('Duplicate cell or conflicting annotation identifier')
        if row.construct not in LABELS or row.label not in (*LABELS[row.construct], NA):
            raise ValueError('Invalid construct or label')
        if type(row.evidence_count) is not int or row.evidence_count < 0:
            raise ValueError('Invalid span count')
        identifiers.add(identity)
        index[key] = row

    ledger, inputs = [], []
    coverage = {w: dict(units=0, pairs=0) for w in sorted(sites)}
    states = {r: Counter() for r in readers}
    for w, u in sorted(units):
        coverage[w]['units'] += 1
        cells = []
        for reader in readers:
            current = index.get((w, u, reader, construct))
            parent = index.get((w, u, reader, PARENT)) if construct == CHILD else None
            cell = _cell(current, parent, construct == CHILD,
                         w in absent and construct != PARENT, (w, reader) in supplied)
            cell['reader'] = reader
            cells.append(cell)
            states[reader][cell['state']] += 1
        reasons = [c['state'] for c in cells if c['state'] != 'assessable']
        if 'blocked_by_parent' in reasons:
            status = 'blocked_by_parent'
        elif cells[0]['applicable'] != cells[1]['applicable']:
            status = 'disputed'
        else:
            status = next((s for s in ('structural', 'missing', 'nonassessable')
                           if s in reasons), 'paired')
        paired = status == 'paired'
        coverage[w]['pairs'] += int(paired)
        ledger.append(dict(run_id=w, workshop=w, unit=u, construct=construct, readers=cells,
                           pairwise_assessable=paired, status=status, reasons=reasons,
                           report_planned=w not in absent))
        inputs.append((w, u, *((c['state'], c['label']) for c in cells)))

    pairs = Counter(x['status'] for x in ledger)
    blocked = bool(pairs['disputed'] or pairs['blocked_by_parent'])
    view = analysis = None
    if not blocked:
        view, _, counts = derive(inputs, sorted(units), complete=True)
        if counts != pairs:
            raise RuntimeError('State projection disagrees with paired diagnostics')
        analysis = analyze(view, LABELS[construct], draws=draws)
    return dict(construct=construct, readers=readers, ledger=ledger, view=view,
                workshops=coverage, reader_states=states, pair_states=pairs,
                missing_submissions=sorted(planned-supplied), original_units=len(units),
                original_slots=2*len(units), candidate_pairs=pairs['paired'],
                applicable_denominator=None if blocked else analysis['applicable'],
                analysis_denominator=None if blocked else analysis['paired'],
                analysis=analysis)
