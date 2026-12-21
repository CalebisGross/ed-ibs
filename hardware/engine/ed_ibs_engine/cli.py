"""Command-line entry point for the ED-IBS unified device engineering engine."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .auditor import run_conflict_audit
from .export_artifacts import export_all_artifacts
from .schema import load_device_spec
from .solvers import analyze_escapement_and_drive, analyze_flexure, analyze_optics

ENGINE_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ENGINE_ROOT.parents[1]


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

    p_solve = sub.add_parser("solve", help="Solve one DeviceSpec config and print JSON summary")
    p_solve.add_argument("config", choices=["baseline-cob-56", "compact-laser-38"])
    p_solve.add_argument("--no-fea", action="store_true")

    args = parser.parse_args(argv)
    if args.cmd == "solve":
        _, res = solve_config(args.config, run_fea=not args.no_fea)
        print(json.dumps(res, indent=2))
        return 0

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
