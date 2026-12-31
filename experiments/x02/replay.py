"""Render decimal costs and stage totals offline, without recomputing outcomes."""
from pathlib import Path
import json
root=Path(__file__).resolve().parent
d=json.loads((root/'results.json').read_text())
cases=[d['primary'],d['stress']['2']['stream'],d['stress']['3']['stream']]
print((root/'view.html').read_text().replace('/*STAGES*/',json.dumps(cases,ensure_ascii=False)))
