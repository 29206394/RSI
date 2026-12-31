"""Finite synthetic experiment X01. Python >= 3.10, standard library only."""
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parent
N, BUDGET = 16, 5
ALL = (1 << N) - 1
ASSETS = json.loads((ROOT / "assets.json").read_text())
# Every bit identifies one candidate, never the actual answer.
SOURCE = tuple((1 << (i + 1)) - 1 for i in range(15))
EQUALITY = tuple(1 << i for i in range(15))
GRID = tuple(sum(1 << (4 * a + b) for a in range(x + 1) for b in range(y + 1))
             for x in range(4) for y in range(4) if (x, y) != (3, 3))


def worlds():
    yield "same", 0, SOURCE
    for name, base, first in (("shift", SOURCE, 1), ("grid", GRID, 0)):
        for k in range(first, 15):
            yield name, k, base[k:] + base[:k]
    yield "equal", 0, EQUALITY


def choices(space, probes, q, replay):
    """The selector sees possible predictions only. None means uniform choice."""
    if replay:
        return (replay[0],)
    n = space.bit_count()
    scores = {}
    for i, yes in enumerate(probes):
        k = (space & yes).bit_count()
        if 0 < k < n:
            # q is in eighths. Integer comparison avoids rounding at ties.
            scores[i] = 0 if q is None else abs(8 * min(k, n - k) - q * n)
    assert scores
    return tuple(scores) if q is None else (min(scores, key=scores.get),)


def trace(probes, q, tree, truth):
    """Independent deterministic replay for inspection and regression tests."""
    space, events = ALL, []
    while space.bit_count() > 1 and len(events) < BUDGET:
        (i,) = choices(space, probes, q, tree)
        outcome = bool(probes[i] & (1 << truth))
        space &= probes[i] if outcome else ALL ^ probes[i]
        assert space & (1 << truth)
        events.append([i, int(outcome), space.bit_count()])
        tree = tree[1 + int(outcome)] if tree else ()
    return events


def evaluate(probes, q=None, tree=()):
    """Sum over every truth and all random choices, with memoized subproblems.
    Return exact distribution of (success, queries) under the uniform prior.
    """
    assert len(probes) == 15
    patterns = {tuple(bool(p & (1 << t)) for p in probes) for t in range(N)}
    assert len(patterns) == N

    @lru_cache(None)
    def visit(space, used, replay):
        n = space.bit_count()
        assert n and 0 <= used <= BUDGET
        if n == 1 or used == BUDGET:
            return {(n == 1, used): F(1)}
        options = choices(space, probes, q, replay)
        mass = {}
        for i in options:
            yes = space & probes[i]
            no = space ^ yes
            assert not (yes & no) and (yes | no) == space
            for answer, subset in enumerate((no, yes)):
                if not subset:
                    continue
                branch = replay[1 + answer] if replay else ()
                weight = F(subset.bit_count(), n * len(options))
                for key, p in visit(subset, used + 1, branch).items():
                    mass[key] = mass.get(key, 0) + weight * p
        assert sum(mass.values()) == 1
        return mass

    dist = visit(ALL, 0, tree)
    ok = sum((p for (success, _), p in dist.items() if success), F(0))
    cost = sum(k * p for (_, k), p in dist.items())
    if q is not None:
        paths = [trace(probes, q, tree, t) for t in range(N)]
        assert N * ok == sum(path[-1][-1] == 1 for path in paths)
        assert N * cost == sum(map(len, paths))
    return ok, cost


def train():
    trials = []
    for q in range(5):
        ok, cost = evaluate(SOURCE, q)
        assert (ok * N).denominator == (cost * N).denominator == 1
        trials.append(dict(eighths=q, successes=int(ok * N), queries=int(cost * N)))
    best = min(trials, key=lambda x: (-x['successes'], x['queries'], x['eighths']))
    return trials, best['eighths']


def source_tree(q):
    root = choices(ALL, SOURCE, q, ())[0]
    children = []
    for subset in (ALL ^ SOURCE[root], SOURCE[root]):
        children.append((choices(subset, SOURCE, q, ())[0], (), ()))
    return (root, *children)


def configure(variant, q, tree):
    assets = ASSETS["variants"][variant]
    required = (["fitted_split_fraction"] if variant.startswith("D") else ["uniform_informative"])
    if variant.endswith("+"):
        required.append("old_probe_tree")
    if assets != required or set(assets).intersection(ASSETS["forbidden"]):
        raise ValueError("unexpected assets: " + variant)
    return q if "fitted_split_fraction" in assets else None, tree if "old_probe_tree" in assets else ()


def run():
    trials, q = train()
    tree = source_tree(q)
    groups = ("C", "C+", "D", "D+")
    cases = []
    for family, k, probes in worlds():
        stats = {g: evaluate(probes, *configure(g, q, tree)) for g in groups}
        if family == 'equal':
            assert all(pair[0] == F(5, 16) for pair in stats.values())
        cases.append(dict(family=family, shift=k, stats=stats))
    summaries = {}
    for family in dict.fromkeys(c["family"] for c in cases):
        batch = [case["stats"] for case in cases if case["family"] == family]
        mean = {g: [sum(row[g][i] for row in batch) / len(batch) for i in (0, 1)]
                for g in groups}
        c, cp, d, dp = (mean[g][0] for g in groups)
        summaries[family] = dict(worlds=len(batch), means=mean,
            effects=dict(method=d-c, memory_C=cp-c, memory_D=dp-d, interaction=(dp-d)-(cp-c)))
    examples = {g: trace(SOURCE[7:]+SOURCE[:7], *configure(g, q, tree), 5)
                for g in ('D','D+')}
    return dict(training=trials, training_queries=sum(t["queries"] for t in trials),
                selected_eighths=q, tree_no_yes=tree, shift7_truth5=examples,
                families=summaries, worlds=cases)


if __name__ == '__main__':
    value = run()
    raw = json.dumps(value, default=str, indent=2) + '\n'
    if sys.argv[1:] == ['--check']:
        if raw != (ROOT/'results.json').read_text():
            raise SystemExit('result mismatch')
        print('X01 exact reproduction OK')
    elif sys.argv[1:]:
        raise SystemExit('Usage: python3 run.py [--check]')
    else:
        sys.stdout.write(raw)
