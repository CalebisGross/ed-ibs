"""Command-line entry point for the ED-IBS unified device engineering engine."""

from __future__ import annotations

import argparse
import json
import math
import sys
import tempfile
from pathlib import Path
from typing import Any

from .auditor import run_conflict_audit
from .export_artifacts import export_all_artifacts
from .schema import load_device_spec
from .solvers import analyze_escapement_and_drive, analyze_flexure, analyze_optics

ENGINE_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ENGINE_ROOT.parents[1]


def _json_equal(a: Any, b: Any, *, rel_tol: float = 1e-5, abs_tol: float = 1e-9, path: str = "$") -> str | None:
    if isinstance(a, bool) or isinstance(b, bool):
        return None if type(a) is type(b) and a == b else f"{path}: {a!r} != {b!r}"
    if isinstance(a, float) or isinstance(b, float):
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            tol_abs = 1e-6 if path.endswith("_rel_err") else abs_tol
            return None if math.isclose(float(a), float(b), rel_tol=rel_tol, abs_tol=tol_abs) else f"{path}: {a!r} != {b!r}"
        return f"{path}: {a!r} != {b!r}"
    if type(a) is not type(b):
        return f"{path}: type {type(a).__name__} != {type(b).__name__}"
    if isinstance(a, dict):
        if set(a.keys()) != set(b.keys()):
            missing = sorted(set(b.keys()) - set(a.keys()))
            extra = sorted(set(a.keys()) - set(b.keys()))
            return f"{path}: keys mismatch missing={missing} extra={extra}"
        for k in a:
            diff = _json_equal(a[k], b[k], rel_tol=rel_tol, abs_tol=abs_tol, path=f"{path}.{k}")
            if diff is not None:
                return diff
        return None
    if isinstance(a, list):
        if len(a) != len(b):
            return f"{path}: list length {len(a)} != {len(b)}"
        for i, (xa, xb) in enumerate(zip(a, b)):
            diff = _json_equal(xa, xb, rel_tol=rel_tol, abs_tol=abs_tol, path=f"{path}[{i}]")
            if diff is not None:
                return diff
        return None
    return None if a == b else f"{path}: {a!r} != {b!r}"


def solve_config(config_id: str, *, run_fea: bool = True):
    spec = load_device_spec(config_id)
    result = {
        "schema_version": spec.schema_version,
        "config_id": spec.config_id,
        "name": spec.name,
        "status": spec.status,
        "not_claimed": list(spec.not_claimed),
        "flexure": analyze_flexure(spec, run_fea=run_fea),
        "escapement": analyze_escapement_and_drive(spec),
        "optics": analyze_optics(spec),
    }
    return spec, result


def _check_freshness(
    base_spec,
    comp_spec,
    base_res: dict[str, Any],
    comp_res: dict[str, Any],
    audit: dict[str, Any],
    out_dir: Path,
    ts_out: Path | None,
    *,
    run_fea: bool,
) -> tuple[bool, list[dict[str, str]]]:
    drifted: list[dict[str, str]] = []
    with tempfile.TemporaryDirectory(prefix="ed-ibs-freshness-") as tmp:
        tmp_dir = Path(tmp) / "generated"
        tmp_ts = Path(tmp) / "generatedSpecs.ts" if ts_out is not None else None
        export_all_artifacts(
            out_dir=tmp_dir,
            ts_out_path=tmp_ts,
            baseline_spec=base_spec,
            compact_spec=comp_spec,
            baseline_result=base_res,
            compact_result=comp_res,
            audit=audit,
        )
        exact_pairs: list[tuple[Path, Path]] = [
            (out_dir / "conflict-audit.json", tmp_dir / "conflict-audit.json"),
            (out_dir / "conflict-audit.md", tmp_dir / "conflict-audit.md"),
        ]
        if ts_out is not None and tmp_ts is not None:
            exact_pairs.append((ts_out, tmp_ts))

        if run_fea:
            for existing, fresh in exact_pairs:
                if not existing.is_file():
                    drifted.append({"file": str(existing), "reason": "missing"})
                elif existing.read_text(encoding="utf-8") != fresh.read_text(encoding="utf-8"):
                    drifted.append({"file": str(existing), "reason": "content mismatch"})
            for name in ("sizing-baseline-cob-56.json", "sizing-compact-laser-38.json"):
                existing = out_dir / name
                fresh = tmp_dir / name
                if not existing.is_file():
                    drifted.append({"file": str(existing), "reason": "missing"})
                    continue
                diff = _json_equal(
                    json.loads(existing.read_text(encoding="utf-8")),
                    json.loads(fresh.read_text(encoding="utf-8")),
                )
                if diff is not None:
                    drifted.append({"file": str(existing), "reason": diff})
        else:
            # Without FEA, only verify the non-FEA TS snapshot and presence of committed audit files.
            if ts_out is not None and tmp_ts is not None:
                if not ts_out.is_file():
                    drifted.append({"file": str(ts_out), "reason": "missing"})
                elif ts_out.read_text(encoding="utf-8") != tmp_ts.read_text(encoding="utf-8"):
                    drifted.append({"file": str(ts_out), "reason": "content mismatch"})
            for existing, _ in exact_pairs[:2]:
                if not existing.is_file():
                    drifted.append({"file": str(existing), "reason": "missing"})
    return len(drifted) == 0, drifted


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ED-IBS unified DeviceSpec multi-physics sizing engine")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_all = sub.add_parser("all", help="Solve both configs, run FEA/optics/audit, and export artifacts")
    p_all.add_argument("--no-fea", action="store_true", help="Skip CalculiX/scikit-fem FEA runs")
    p_all.add_argument("--out-dir", type=Path, default=ENGINE_ROOT / "generated")
    p_all.add_argument(
        "--ts-out",
        type=Path,
        default=REPO_ROOT / "sim" / "src" / "engineering" / "generatedSpecs.ts",
    )

    p_audit = sub.add_parser(
        "audit",
        help="Run spec-conflict audit and optionally check committed artifacts for drift",
    )
    p_audit.add_argument("--no-fea", action="store_true", help="Skip CalculiX/scikit-fem FEA runs")
    p_audit.add_argument(
        "--check-freshness",
        action="store_true",
        help="Verify committed engine artifacts and TS snapshot match regenerated output without modifying tracked files",
    )
    p_audit.add_argument("--out-dir", type=Path, default=ENGINE_ROOT / "generated")
    p_audit.add_argument(
        "--ts-out",
        type=Path,
        default=REPO_ROOT / "sim" / "src" / "engineering" / "generatedSpecs.ts",
    )

    p_solve = sub.add_parser("solve", help="Solve one DeviceSpec config and print JSON summary")
    p_solve.add_argument("config", choices=["baseline-cob-56", "compact-laser-38"])
    p_solve.add_argument("--no-fea", action="store_true")

    args = parser.parse_args(argv)
    if args.cmd == "solve":
        _, res = solve_config(args.config, run_fea=not args.no_fea)
        print(json.dumps(res, indent=2))
        return 0

    if args.cmd == "audit":
        run_fea = not args.no_fea
        base_spec, base_res = solve_config("baseline-cob-56", run_fea=run_fea)
        comp_spec, comp_res = solve_config("compact-laser-38", run_fea=run_fea)
        audit = run_conflict_audit(base_res, comp_res, repo_root=REPO_ROOT)
        summary: dict[str, Any] = {
            "spec_lock_ok": audit["user_specification_lock_ok"],
            "decision_sync_ok": audit["decision_index_sync"]["in_sync"],
            "total_findings": audit["summary"]["total_findings"],
            "conflicts_count": audit["summary"]["conflicts_count"],
            "open_decisions_count": audit["summary"]["open_decisions_count"],
        }
        ok = bool(audit["user_specification_lock_ok"] and audit["decision_index_sync"]["in_sync"])
        if args.check_freshness:
            fresh_ok, drifted = _check_freshness(
                base_spec,
                comp_spec,
                base_res,
                comp_res,
                audit,
                args.out_dir,
                args.ts_out,
                run_fea=run_fea,
            )
            summary["freshness_ok"] = fresh_ok
            summary["drifted_files"] = drifted
            summary["fea_checked"] = run_fea
            ok = ok and fresh_ok
        print(json.dumps(summary, indent=2))
        return 0 if ok else 1

    if args.cmd == "all":
        base_spec, base_res = solve_config("baseline-cob-56", run_fea=not args.no_fea)
        comp_spec, comp_res = solve_config("compact-laser-38", run_fea=not args.no_fea)
        audit = run_conflict_audit(base_res, comp_res, repo_root=REPO_ROOT)
        paths = export_all_artifacts(
            out_dir=args.out_dir,
            ts_out_path=args.ts_out,
            baseline_spec=base_spec,
            compact_spec=comp_spec,
            baseline_result=base_res,
            compact_result=comp_res,
            audit=audit,
        )
        print(json.dumps({
            "exported": paths,
            "spec_lock_ok": audit["user_specification_lock_ok"],
            "decision_sync_ok": audit["decision_index_sync"]["in_sync"],
            "total_findings": audit["summary"]["total_findings"],
        }, indent=2))
        if not audit["user_specification_lock_ok"] or not audit["decision_index_sync"]["in_sync"]:
            return 1
        return 0

    return 2


if __name__ == "__main__":
    sys.exit(main())
