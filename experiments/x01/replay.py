"""Build an offline visual replay with the actual deterministic probe sequences."""
import json
from pathlib import Path
import run

root = Path(__file__).parent
d = json.loads((root/'results.json').read_text())
q = d['selected_eighths']
cases = []
for k in range(15):
    probes = run.SOURCE[k:]+run.SOURCE[:k]
    cases.append([[run.trace(probes, q, m, t) for m in ((), run.source_tree(q))] for t in range(16)])
assert cases[7][5] == list(d['shift7_truth5'].values())
print((root/'view.html').read_text().replace('/*DATA*/', json.dumps(cases, separators=(',',':'))))
