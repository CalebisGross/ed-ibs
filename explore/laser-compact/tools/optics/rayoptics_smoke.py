"""Minimal rayoptics smoke test."""
from __future__ import annotations
try:
    import rayoptics
    print('rayoptics', getattr(rayoptics, '__version__', '?'))
    from rayoptics.environment import open_model
    print('rayoptics.environment import OK')
except Exception as e:
    print('rayoptics smoke FAIL:', type(e).__name__, e)
