"""Bundle the finite X03 observations into an offline viewer."""
from pathlib import Path
root=Path(__file__).resolve().parent
print((root/'view.html').read_text().replace('/*OBS*/',(root/'results.json').read_text().strip()))
