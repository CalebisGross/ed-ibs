from __future__ import annotations
try:
    import prysm
    from prysm import geometry, polynomials
    print('prysm', prysm.__version__)
    print('prysm geometry/polynomials import OK')
except Exception as e:
    print('prysm smoke FAIL:', type(e).__name__, e)
