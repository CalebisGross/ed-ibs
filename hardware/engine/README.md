# ED-IBS Unified Engineering Engine

Declarative `DeviceSpec` configuration schema, coupled multi-physics sizing kernel, headless Gmsh/CalculiX 3D FEA and `scikit-fem` cross-checks, optical ray-trace/Gaussian ABCD/Optiland checks, calculation-only IEC 60825-1 MPE/NOHD estimates, and automated spec-conflict auditor covering `D-01..D-43` and `D-N1..D-N18`.

## Configurations

- `configs/baseline_cob_56.json`: 56 mm clear-bore COB fixture (`D-02`, `ED-04`, `ED-05`, `HR-03`, `HR-05`, `D-30`, `D-31`, `D-39..D-43`).
- `configs/compact_laser_38.json`: Issue #21 / `explore/laser-compact` OD 38.1 x 110 mm RGB laser head + optional moving-head pan/tilt yoke (`D-N1..D-N18`).

## Running

```bash
"$HOME/.local/share/ed-ibs/engineering-venv/bin/python" -m ed_ibs_engine.cli all
"$HOME/.local/share/ed-ibs/engineering-venv/bin/python" -m ed_ibs_engine.cli audit --check-freshness
"$HOME/.local/share/ed-ibs/engineering-venv/bin/pytest" hardware/engine/tests -v
```

## Not claimed

All outputs are `[T]` targets/assumptions, `[C]` calculated predictions, or `[S]` cited sources. No experimental validation, no 0.25 mm gravity-shift pass, no 510 MPa endurance certificate, no dead-center pinspot, no machine-ready CAD, and no laser safety classification or FDA/CDRH variance.
