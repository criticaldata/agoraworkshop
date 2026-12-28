"""Synthetic diagnostics for unit-weight incoming uptake."""
from math import comb


def indices(counts):
    if len(counts) < 2 or any(type(x) is not int or x < 0 for x in counts):
        raise ValueError("Need non-negative integer counts and K >= 2")
    n, k = sum(counts), len(counts)
    if not n:
        return None, None
    c = (k * sum(x*x for x in counts) - n*n) / ((k-1)*n*n)
    return c, (n*c-1)/(n-1) if n > 1 else None


def inventory(turns, accepted, *, complete):
    """Ordered (turn, speaker) records. Caller attests inventory completeness."""
    if not complete:
        return None
    rank = {t: i for i, (t, _) in enumerate(turns)}
    if len(rank) != len(turns):
        raise ValueError("Duplicate turn")
    speaker = dict(turns)
    opportunities = dict.fromkeys(speaker.values(), 0)
    received = opportunities.copy()
    for i, (_, source) in enumerate(turns):
        for _, target in turns[:i]:
            if source != target:
                opportunities[target] += 1
    for later, earlier in set(accepted):
        if (earlier not in rank or later not in rank or rank[earlier] >= rank[later]
                or speaker[later] == speaker[earlier]):
            raise ValueError("Invalid ordered pair")
        received[speaker[earlier]] += 1
    return opportunities, received


def exact(n, p):
    if n < 1 or len(p) != 3 or min(p) < 0 or abs(sum(p)-1) > 1e-12:
        raise ValueError("Invalid trinomial design")
    for a in range(n+1):
        for b in range(n-a+1):
            c = n-a-b
            w = comb(n,a)*comb(n-a,b)*p[0]**a*p[1]**b*p[2]**c
            yield w, indices([a,b,c])
