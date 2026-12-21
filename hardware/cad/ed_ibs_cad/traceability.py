"""Dimension traceability registry for ED-IBS parametric CAD."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class TracedDim:
    part: str
    name: str
    value: float | int | str
    unit: str
    tag: str
    source_ref: str
    decision_id: str | None = None
    note: str = ""

    def __post_init__(self) -> None:
        if self.tag not in {"T", "C", "S"}:
            raise ValueError(f"Invalid tag {self.tag!r}; '[V]' is forbidden.")


@dataclass
class TraceRegistry:
    dims: list[TracedDim] = field(default_factory=list)

    def add(
        self,
        part: str,
        name: str,
        value: float | int | str,
        unit: str,
        tag: str,
        source_ref: str,
        decision_id: str | None = None,
        note: str = "",
    ) -> float | int | str:
        self.dims.append(TracedDim(part, name, value, unit, tag, source_ref, decision_id, note))
        return value

    def write_json(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "notice": "Design files only. Not machine-ready, validated, or certified.",
            "dimension_count": len(self.dims),
            "dimensions": [asdict(d) for d in self.dims],
        }
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
