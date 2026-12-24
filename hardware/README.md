# Hardware

`source-documents/` holds Caleb's Gemini-hardened design revision (blueprints, BOM, G-code, OpenSCAD, build manual):

- `ed-ibs-blueprints-bom-gcode-openscad.pdf`
- `ed-ibs-build-manufacturing-service-manual.pdf`

These PDFs are design documents under review. They are not machine-ready, not validated, and not certified. Do not edit the PDFs in `source-documents/`.

## Derived Engineering Packages

- `engine/`: Unified `DeviceSpec` configuration schema, coupled multi-physics sizing kernel (analytical beam theory, Gmsh/CalculiX C3D20R 3D FEA, `scikit-fem` cross-check, exact RK4 `EscapementSolver` wrapper, remontoire/indexer/D-30 budgets, N-BK7 Dove ray-trace, Gaussian ABCD, Optiland sequential check, calculation-only IEC 60825-1 MPE/NOHD), and automated spec-conflict auditor (`D-01..D-43` and `D-N1..D-N18`).
- `cad/`: Script-based CadQuery 2.8+ (OCCT B-Rep) parametric CAD generator (zero OpenSCAD), SolidCraft CLI `v0.69.0` `ED-10` side-by-side parity pilot, structured BOM CSV/JSON, and OSH Cut / SendCutSend DFM pre-flight checker.

All generated STEP AP242, 2D DXF, BOM, DFM, and FEA artifacts are **design files and calculated predictions only**. They are not machine-ready, not experimentally validated, and not certified. Known conflicts are tracked in `docs/gemini-revision-deviations.md`, `docs/hardware-docs-review.md`, and `docs/reviews/hardware-docs-vs-spec.md`.
