"""Opt-in synthetic adapter for one construct and exactly two readers.

Source rows: (workshop, unit, (reader A state, label), (reader B state, label)).
Keep original labels including legacy placeholders in the private ledger.
An unresolved parent or inventory blocks the whole view. The coverage rate
in analyze() is pair-based and must never replace reader-level missingness.
"""
from collections import Counter


def derive(rows, inventory, *, complete):
    if not complete:
        raise ValueError("Unresolved inventory")
    expected = list(inventory)
    if len(set(expected)) != len(expected):
        raise ValueError("Duplicate inventory key")
    pending = set(expected)
    ledger, view = {}, []
    for w, u, left, right in rows:
        if (w,u) not in pending:
            raise ValueError("Unexpected or duplicate unit")
        pending.remove((w,u))
        states = (left[0],right[0])
        for state, value in (left,right):
            if state == "assessable" and value and value != "NOT_ASSESSABLE":
                continue
            if state == "missing" and value is None:
                continue
            if state == "nonassessable" and value == "NOT_ASSESSABLE":
                continue
            if state == "structural" and value in (None,"NOT_ASSESSABLE"):
                continue
            raise ValueError("Invalid status or unresolved parent")
        ledger[w,u] = (tuple(left),tuple(right))
        status = next((s for s in ("structural","missing","nonassessable")
                       if s in states), "paired")
        a,b = (left[1],right[1]) if status == "paired" else (None,None)
        view.append((w,u,a,b,status))
    if pending:
        raise ValueError("Incomplete unit coverage")
    return view, ledger, Counter(row[4] for row in view)
