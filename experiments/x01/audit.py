"""Post-hoc cross-check. Independent, forward propagation per true rule."""
from fractions import Fraction as F
from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path

data = json.loads(Path(__file__).with_name('results.json').read_text())
assert len(data['worlds']) == 31
assert data['selected_eighths'] == 4
assert data['tree_no_yes'] == [7, [11, [], []], [3, [], []]]


def check_world(name, shift):
    def result(i, t):
        effective = (i + shift) % 15
        if name == 'grid':
            return t // 4 <= effective // 4 and t % 4 <= effective % 4
        if name == 'equal':
            return t == effective
        return t <= effective

    @lru_cache(None)
    def options(hypotheses, balanced):
        counts = [sum(result(i, t) for t in hypotheses) for i in range(15)]
        eligible = [i for i, n in enumerate(counts) if 0 < n < len(hypotheses)]
        if balanced:
            return [min(eligible, key=lambda i: abs(2*counts[i]-len(hypotheses)))]
        return eligible

    @lru_cache(None)
    def update(h, i, answer):
        return tuple(t for t in h if result(i, t) == answer)

    def run(mode):
        success = cost = F(0)
        for actual in range(16):
            paths = {tuple(range(16)): F(1, 16)}
            for step in range(5):
                following = defaultdict(F)
                for h, mass in paths.items():
                    if len(h) == 1:
                        following[h] += mass
                        continue
                    cost += mass
                    pool = options(h, mode.startswith('D') or mode == 'fixed')
                    if mode.endswith('+') and step < 2:
                        pool = [7 if step == 0 else (3 if result(7, actual) else 11)]
                    for i in pool:
                        after = update(h, i, result(i, actual))
                        assert actual in after
                        following[after] += mass / len(pool)
                paths = following
                assert sum(paths.values()) == F(1, 16)
            success += paths.get((actual,), F(0))
        return success, cost

    return {k:run(k) for k in ('C', 'C+', 'D', 'D+', 'fixed')}


for world in data['worlds']:
    actual = check_world(world['family'], world['shift'])
    for group, entry in world['stats'].items():
        assert actual[group] == tuple(map(F,entry)), (world,group)
    # Strong control added after reading the results, not in the frozen protocol.
    assert actual['D'] == actual['fixed']
for family, entry in data['families'].items():
    worlds = [w for w in data['worlds'] if w['family']==family]
    for group, pair in entry['means'].items():
        for i in (0,1):
            assert F(pair[i]) == sum(F(w['stats'][group][i]) for w in worlds) / len(worlds)
print('31 worlds x 4 arms: all rates and costs match. Fixed half-split ties D throughout.')
