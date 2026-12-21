# ED-10 Dual B-Rep Kernel Parity Report (CadQuery vs SolidCraft)

- SolidCraft CLI: `solidcraft-cli 0.69.0`
- CadQuery: `2.8.0` (OCCT 7.9.3)
- Overall parity gate: `PASS`

| Part | Vol CQ (mm^3) [C] | Vol SC (mm^3) [C] | Rel Err | Sym Diff (mm^3) | BBox Err (mm) | Holes | DXF Match | Pass |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ed10_side_arm | 45704.50 | 45704.50 | 2.87e-15 | 0.0000 | 0.0000 | 3/3 (ok) | ok | PASS |
| ed10_top_block | 176902.45 | 176902.45 | 1.15e-15 | 0.0000 | 0.0000 | 6/6 (ok) | ok | PASS |

Design files only. Not machine-ready, validated, or certified.
