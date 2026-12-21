"""Tests for declarative DeviceSpec schema and provenance tagging."""

import pytest
from ed_ibs_engine.schema import (
    SCHEMA_VERSION,
    TracedValue,
    list_device_configs,
    load_device_spec,
)


def test_lists_both_configs():
    assert list_device_configs() == ["baseline-cob-56", "compact-laser-38"]


def test_loads_baseline_and_compact_specs():
    b = load_device_spec("baseline-cob-56")
    c = load_device_spec("compact-laser-38")
    assert b.schema_version == SCHEMA_VERSION
    assert c.schema_version == SCHEMA_VERSION
    assert b.chassis.clear_bore_mm.num == pytest.approx(56.0)
    assert c.chassis.clear_bore_mm.num == pytest.approx(6.0)
    assert c.chassis.round_od_mm.num == pytest.approx(38.1)
    assert c.mover is not None and c.mover.enabled is True
    assert b.mover is None


def test_rejects_v_tag():
    with pytest.raises(ValueError, match="Invalid tag"):
        TracedValue(1.0, "mm", "V", "fake-source")


def test_roundtrip_dict_contains_not_claimed():
    b = load_device_spec("baseline-cob-56")
    d = b.to_dict()
    assert any("No experimental validation" in s for s in d["not_claimed"])
    assert d["flexure"]["ring_inertia_kg_m2"]["value"] == pytest.approx(4.368e-5)
