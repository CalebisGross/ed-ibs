from __future__ import annotations
try:
    import optiland
    print('optiland', getattr(optiland, '__version__', '?'))
    from optiland import optic
    print('optiland.optic import OK')
except Exception as e:
    print('optiland smoke FAIL:', type(e).__name__, e)
