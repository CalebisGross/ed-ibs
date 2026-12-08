"""build123d smoke in its own venv."""
from __future__ import annotations
from pathlib import Path
from build123d import Box, export_stl
out = Path(__file__).with_name('build123d_box.stl')
export_stl(Box(10, 8, 6), str(out))
print('wrote', out)
