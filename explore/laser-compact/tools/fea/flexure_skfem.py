"""Tiny flexure bending demo with scikit-fem. Modeled only."""
from __future__ import annotations
import numpy as np

def main():
    try:
        from skfem import MeshLine, ElementLineP1, Basis, asm, DiscreteField
        from skfem.models.poisson import laplace, unit_load
        print('skfem import OK')
    except Exception as e:
        print('skfem FAIL', e)
        return
    # Laplace stand-in just to prove asm works headless
    m = MeshLine(np.linspace(0, 1, 21))
    basis = Basis(m, ElementLineP1())
    A = asm(laplace, basis)
    b = asm(unit_load, basis)
    print('assembled A shape', A.shape, 'b sum', float(b.sum()), '[modeled]')

if __name__ == '__main__':
    main()
