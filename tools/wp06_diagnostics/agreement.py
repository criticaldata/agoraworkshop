"""Supplemental paired diagnostics. See README for denominators and scope."""
from collections import Counter, defaultdict
from random import Random


def ratio(n, d):
    return n / d if d else None


def estimate(counts, labels):
    n = sum(counts.values())
    if not n:
        return dict(agreement=None, alpha=None, ac1=None)
    errors = n - sum(counts[x, x] for x in labels)
    margins = Counter()
    for pair, weight in counts.items():
        for label in pair:
            margins[label] += weight
    cross = sum(m * (2*n-m) for m in margins.values())
    chance = cross / ((2*n)**2 * (len(labels)-1))
    return dict(agreement=1-errors/n,
                alpha=1-2*errors*(2*n-1)/cross if cross else None,
                ac1=1-errors/n/(1-chance))


def analyze(rows, labels, draws=5000, seed=20261226):
    """One construct and ordered reader pair. Rows are (cluster, unit, A, B, state)."""
    labels = tuple(labels)
    if len(set(labels)) != len(labels) or len(labels) < 2 or not all(labels):
        raise ValueError("Supply distinct prespecified categories")
    if draws < 1:
        raise ValueError("Positive bootstrap size required")
    groups = defaultdict(Counter)
    seen, coverage = set(), Counter()
    for group, unit, a, b, state in rows:
        if not group or not unit or (group, unit) in seen:
            raise ValueError("Missing or duplicated unit")
        seen.add((group, unit))
        if state not in ('paired', 'structural', 'missing', 'nonassessable'):
            raise ValueError("Unknown state")
        if state == 'paired':
            if a not in labels or b not in labels:
                raise ValueError("Unexpected label")
            groups[group][a, b] += 1
        elif a is not None or b is not None:
            raise ValueError("Mask both labels for excluded rows in this derived view")
        coverage[state] += 1
    keys = sorted(groups)
    total = sum(groups.values(), Counter())
    n = coverage['paired']
    eligible = len(seen) - coverage['structural']
    profile = {}
    for x in labels:
        left = sum(total[x, y] for y in labels)
        right = sum(total[y, x] for y in labels)
        profile[x] = dict(reader_a=ratio(left, n), reader_b=ratio(right, n),
                          pooled=ratio(left+right, 2*n),
                          specific=ratio(2*total[x, x], left+right))
    point = estimate(total, labels)
    intervals = {}
    if len(keys) >= 2:
        rng = Random(seed)
        samples = defaultdict(list)
        for _ in range(draws):
            counts = sum((groups[rng.choice(keys)] for _ in keys), Counter())
            for metric, value in estimate(counts, labels).items():
                if value is not None:
                    samples[metric].append(value)
        for metric in point:
            values = sorted(samples[metric])
            bounds = None
            if len(values) == draws and values[0] != values[-1]:
                bounds = [values[round(p*(draws-1))] for p in (.025, .975)]
            intervals[metric] = dict(valid=len(values), bounds=bounds)
    return dict(states=dict(coverage), applicable=eligible, paired=n,
                excluded_rate=ratio(eligible-n, eligible), labels=labels,
                matrix=[[total[x, y] for y in labels] for x in labels],
                prevalence=profile, estimates=point, clusters=len(keys),
                leave_one_out={k: estimate(total-groups[k], labels) for k in keys},
                exploratory_ci95=intervals, draws=draws, seed=seed)
