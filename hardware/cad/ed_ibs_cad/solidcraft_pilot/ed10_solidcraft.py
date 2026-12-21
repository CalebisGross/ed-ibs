"""SolidCraft CLI v0.69.0 ED-10 side-by-side pilot driven from DeviceSpec."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from ..baseline.ed10_yoke import Ed10Dims

DEFAULT_SC_BIN = Path.home() / ".cache" / "ed-ibs" / "solidcraft" / "v0.69.0" / "solidcraft-cli"


def find_solidcraft_cli() -> Path | None:
    env = os.environ.get("SOLIDCRAFT_CLI")
    if env and Path(env).is_file():
        return Path(env)
    if DEFAULT_SC_BIN.is_file():
        return DEFAULT_SC_BIN
    which = shutil.which("solidcraft-cli")
    return Path(which) if which else None


def side_arm_script(dims: Ed10Dims, step_path: Path, dxf_path: Path) -> dict[str, Any]:
    h = dims.side_height_mm
    w = dims.side_width_mm
    t = dims.side_plate_t_mm
    cx = dims.trunnion_from_bottom_mm
    mx = h - dims.top_block_t_mm / 2.0

    cmds: list[dict[str, Any]] = [
        {
            "command": "solid.box",
            "params": {
                "length": h,
                "width": w,
                "height": t,
                "corner": [0.0, -w / 2.0, 0.0],
                "body_name": "ED10_SideArm",
            },
        },
        {
            "command": "solid.cylinder",
            "params": {
                "diameter": dims.trunnion_bore_dia_mm,
                "height": t + 2.0,
                "base": [cx, 0.0, -1.0],
                "axis": "Z",
                "operation": "cut",
                "targets": ["ED10_SideArm"],
            },
        },
    ]
    for sy in (-dims.mount_hole_offset_y_mm, dims.mount_hole_offset_y_mm):
        cmds.append({
            "command": "solid.cylinder",
            "params": {
                "diameter": dims.mount_hole_dia_mm,
                "height": t + 2.0,
                "base": [mx, sy, -1.0],
                "axis": "Z",
                "operation": "cut",
                "targets": ["ED10_SideArm"],
            },
        })
    cmds.extend([
        {
            "command": "file.export_step",
            "params": {"path": str(step_path), "bodies": ["ED10_SideArm"]},
        },
        {
            "command": "file.export_face_dxf",
            "params": {"body": "ED10_SideArm", "point": [h * 0.5, 0.0, t], "path": str(dxf_path)},
        },
    ])
    return {"commands": cmds}


def top_block_script(dims: Ed10Dims, step_path: Path, dxf_path: Path) -> dict[str, Any]:
    bw = dims.top_block_width_mm
    bd = dims.top_block_depth_mm
    bt = dims.top_block_t_mm

    cmds: list[dict[str, Any]] = [
        {
            "command": "solid.box",
            "params": {
                "length": bw,
                "width": bd,
                "height": bt,
                "center": [0.0, 0.0, bt / 2.0],
                "body_name": "ED10_TopBlock",
            },
        },
    ]
    holes = [
        (0.0, 0.0, dims.m12_tap_drill_mm),
        (42.0, 0.0, dims.m8_tap_drill_mm),
        (-(dims.inner_span_mm / 2.0 - 14.0), -dims.mount_hole_offset_y_mm, dims.mount_hole_dia_mm),
        (-(dims.inner_span_mm / 2.0 - 14.0), dims.mount_hole_offset_y_mm, dims.mount_hole_dia_mm),
        (dims.inner_span_mm / 2.0 - 14.0, -dims.mount_hole_offset_y_mm, dims.mount_hole_dia_mm),
        (dims.inner_span_mm / 2.0 - 14.0, dims.mount_hole_offset_y_mm, dims.mount_hole_dia_mm),
    ]
    for hx, hy, hd in holes:
        cmds.append({
            "command": "solid.cylinder",
            "params": {
                "diameter": hd,
                "height": bt + 2.0,
                "base": [hx, hy, -1.0],
                "axis": "Z",
                "operation": "cut",
                "targets": ["ED10_TopBlock"],
            },
        })
    cmds.extend([
        {
            "command": "file.export_step",
            "params": {"path": str(step_path), "bodies": ["ED10_TopBlock"]},
        },
        {
            "command": "file.export_face_dxf",
            "params": {"body": "ED10_TopBlock", "point": [15.0, 15.0, bt], "path": str(dxf_path)},
        },
    ])
    return {"commands": cmds}


def run_ed10_solidcraft_pilot(dims: Ed10Dims, out_dir: Path) -> dict[str, Any]:
    sc = find_solidcraft_cli()
    if sc is None:
        return {"available": False, "reason": "solidcraft-cli not found"}
    out_dir.mkdir(parents=True, exist_ok=True)
    ver = subprocess.run([str(sc), "--version"], check=True, capture_output=True, text=True).stdout.strip()

    outputs: dict[str, Any] = {"available": True, "version": ver, "parts": {}}
    jobs = [
        ("ed10_side_arm", side_arm_script),
        ("ed10_top_block", top_block_script),
    ]
    for name, builder in jobs:
        script_path = out_dir / f"{name}_solidcraft.json"
        step_path = out_dir / f"{name}_solidcraft.step"
        dxf_path = out_dir / f"{name}_solidcraft.dxf"
        payload = builder(dims, step_path, dxf_path)
        script_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        proc = subprocess.run(
            [str(sc), "run", str(script_path)],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"solidcraft-cli failed on {name} (rc={proc.returncode}):\n"
                f"STDOUT:\n{proc.stdout[-1500:]}\nSTDERR:\n{proc.stderr[-1000:]}"
            )
        outputs["parts"][name] = {
            "script": str(script_path),
            "step": str(step_path),
            "dxf": str(dxf_path),
            "step_bytes": step_path.stat().st_size if step_path.exists() else 0,
            "dxf_bytes": dxf_path.stat().st_size if dxf_path.exists() else 0,
        }
    return outputs
