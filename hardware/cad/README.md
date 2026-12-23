# ED-IBS Parametric CAD & Manufacturing Pipeline

Script-based CadQuery 2.8+ (OCCT B-Rep) CAD generator driven from `ed_ibs_engine.schema.DeviceSpec`, with zero OpenSCAD and zero opaque meshes.

## Contents

- `ed_ibs_cad/baseline/`: Cut-part first pipeline (`ED-10` yoke + D-41 20 mm top block, `ED-02` bulkheads, `ED-03` sub-plate with D-40 pocket count `4|7|10` and D-11 outward relocation) plus full baseline assemblies for both D-39 OPEN chassis options (`round_od120_wall10`, `square_150x150`).
- `ed_ibs_cad/compact/`: Issue #21 / `explore/laser-compact` Pass 3 laser head + Run 6 moving-head pan/tilt yoke with exact OCCT `BRepExtrema_DistShapeShape` swept-clearance check (`>= 3.0 mm` gate).
- `ed_ibs_cad/solidcraft_pilot/`: Side-by-side SolidCraft CLI `v0.69.0` `ED-10` pilot and OCCT symmetric boolean difference / hole / DXF parity gate.
- `ed_ibs_cad/dfm/`: Structured CSV/JSON BOM generators and OSH Cut / SendCutSend DFM pre-flight checker measuring thickness, minimum hole/slot width, and minimum web directly from OCCT B-Rep solids. Circular holes use the exact OCCT diameter. Convex non-circular cutouts use a rotation-invariant minimum Feret (caliper) width. Non-convex cutouts use the narrowest sustained neck or channel width, so a dumbbell neck, keyhole slot, or L/C/T/Z/cross channel is gated on that narrow opening rather than the largest inscribed circle. Rotated ellipses/triangles and rounded slots are measured from geometry rather than full-circle diameters or an axis-aligned bounding box. Plates thicker than 6.5 mm use finished-size floor `max(2.0 mm, 0.25 * t)` `[T]`; holes below `1.0 * t` are flagged as requiring post-cut drilling/reaming rather than raw laser/waterjet piercing.

## Running

`hardware/cad/generated/` is gitignored so bulky STEP/DXF exports are built on demand and uploaded as the `hardware-cad-artifacts` workflow artifact in CI (`hardware-cad` job).

```bash
"$HOME/.local/share/ed-ibs/engineering-venv/bin/python" -m ed_ibs_cad.cli all
"$HOME/.local/share/ed-ibs/engineering-venv/bin/pytest" hardware/cad/tests -v
```

## Not claimed

All STEP AP242, 2D DXF, BOM, and DFM files are **design files only**. They are not machine-ready, not quoted, not structurally certified, not proof-load tested, and not validated hardware.
