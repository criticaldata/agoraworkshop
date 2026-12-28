"""Prospective exact reference under uniform within-turn selection. Synthetic only."""
from collections import Counter
from fractions import Fraction
from math import comb
from concentration import indices, inventory


def conditional_reference(turns, accepted, visible, *, complete):
    """Return observed index, exposure counts and exact mass by recipient totals.

    visible[t] explicitly lists eligible earlier contributions from other
    speakers. Turns select independently, without replacement within turn,
    conditional on the observed outgoing count. No preferential-uptake test.
    """
    if complete is not True:
        return None
    turns = list(turns)
    links = set(accepted)
    _, observed = inventory(turns, links, complete=True)
    authors = dict(turns)
    roster = tuple(observed)
    if set(visible) != set(authors) or len(roster) < 2:
        raise ValueError("Need a complete visibility map and speaker roster")
    seen = set()
    exposure = dict.fromkeys(roster, 0)
    zero = (0,) * len(roster)
    mass = Counter({zero: 1})
    for t, speaker in turns:
        pool = tuple(visible[t])
        if len(set(pool)) != len(pool) or any(
            u not in seen or authors[u] == speaker for u in pool
        ):
            raise ValueError("Invalid eligible contribution")
        chosen = {u for later, u in links if later == t}
        if not chosen.issubset(pool):
            raise ValueError("Accepted link lacks eligible exposure")
        seen.add(t)
        counts = Counter(authors[u] for u in pool)
        ways = {(): 1}
        for recipient in roster:
            n = counts[recipient]
            exposure[recipient] += n
            ways = {prefix + (j,): weight * comb(n, j)
                    for prefix, weight in ways.items()
                    for j in range(min(n, len(chosen) - sum(prefix)) + 1)}
        updated = Counter()
        for delta, weight in ways.items():
            if sum(delta) == len(chosen):
                for prior, multiplicity in mass.items():
                    updated[tuple(a + b for a, b in zip(prior, delta))] += weight * multiplicity
        mass = updated
    total = sum(mass.values())
    return dict(roster=roster, exposure=exposure, observed=observed,
                raw=indices(list(observed.values()))[0],
                distribution={k: Fraction(v, total) for k, v in mass.items()})
