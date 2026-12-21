"""Declarative, versioned DeviceSpec schema for ED-IBS configurations.

Single source of truth shared by:
- the coupled multi-physics sizing kernel (flexure, escapement, optics),
- the CadQuery parametric CAD generator and SolidCraft ED-10 pilot,
- the structured BOM and OSH Cut / SendCutSend DFM pre-flight checker,
- the generated TypeScript snapshot consumed by sim/ later.

Tag discipline: every traced quantity carries tag "T" (target/assumption),
"C" (calculated prediction), or "S" (cited source/catalog). Tag "V" is
rejected because nothing in this repository is hardware-validated.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "1.0.0"
ALLOWED_TAGS = frozenset({"T", "C", "S"})
CONFIG_DIR = Path(__file__).resolve().parents[1] / "configs"

DEFAULT_NOT_CLAIMED = (
    "No experimental validation.",
    "Targets are not validated hardware results.",
    "No 0.25 mm gravity-shift pass.",
    "No endurance certificate at 510 MPa.",
    "No dead-center pinspot.",
    "No machine-ready or certified CAD.",
    "No laser safety classification or FDA/CDRH variance.",
)


@dataclass(frozen=True)
class TracedValue:
    """Single engineering parameter with full source/decision provenance."""

    value: float | int | str | bool
    unit: str
    tag: str
    source_ref: str
    decision_id: str | None = None
    note: str = ""

    def __post_init__(self) -> None:
        if self.tag not in ALLOWED_TAGS:
            raise ValueError(
                f"Invalid tag {self.tag!r} for value {self.value!r} ({self.source_ref}). "
                f"Allowed tags are {sorted(ALLOWED_TAGS)}; '[V]' is forbidden."
            )

    @property
    def num(self) -> float:
        if isinstance(self.value, bool) or not isinstance(self.value, (int, float)):
            raise TypeError(f"Expected numeric value, got {self.value!r}")
        return float(self.value)

    @property
    def integer(self) -> int:
        if isinstance(self.value, bool) or not isinstance(self.value, int):
            raise TypeError(f"Expected integer value, got {self.value!r}")
        return self.value

    def to_dict(self) -> dict[str, Any]:
        return {
            "value": self.value,
            "unit": self.unit,
            "tag": self.tag,
            "source_ref": self.source_ref,
            "decision_id": self.decision_id,
            "note": self.note,
        }


def _tv(raw: dict[str, Any]) -> TracedValue:
    return TracedValue(
        value=raw["value"],
        unit=raw["unit"],
        tag=raw["tag"],
        source_ref=raw["source_ref"],
        decision_id=raw.get("decision_id"),
        note=raw.get("note", ""),
    )


@dataclass(frozen=True)
class MaterialSpec:
    id: str
    name: str
    young_modulus_pa: TracedValue
    poisson_ratio: TracedValue
    density_kg_m3: TracedValue
    allowable_stress_pa: TracedValue
    yield_stress_pa: TracedValue | None = None


@dataclass(frozen=True)
class FlexureSpec:
    material: MaterialSpec
    alt_material: MaterialSpec | None
    leaf_count: TracedValue
    thickness_m: TracedValue
    bp_thickness_m: TracedValue | None
    width_m: TracedValue
    l0_m: TracedValue
    l_long_m: TracedValue
    l_short_spec_m: TracedValue
    amplitude_target_rad: TracedValue
    bp_amplitude_limit_rad: TracedValue | None
    axial_separation_m: TracedValue
    hard_stop_gap_m: TracedValue
    hard_stop_gap_alt_m: TracedValue | None
    use_spec_curb_law: bool
    k_base_n_m_per_rad: TracedValue | None
    l_ref_m: TracedValue | None
    gravity_shift_target_m: TracedValue
    ring_outer_radius_m: TracedValue
    ring_inner_radius_m: TracedValue
    ring_height_m: TracedValue
    ring_mass_kg: TracedValue
    ring_inertia_kg_m2: TracedValue


@dataclass(frozen=True)
class EscapementSpec:
    dt_s: TracedValue
    q_factor: TracedValue
    tooth_count: TracedValue
    facet_count: TracedValue
    facet_tilt_deg: TracedValue
    lift_half_deg: TracedValue
    blank_half_deg: TracedValue
    unlock_amp_deg: TracedValue
    omega_epsilon: TracedValue
    escapement_efficiency: TracedValue
    target_freq_min_hz: TracedValue
    target_freq_max_hz: TracedValue
    bp_freq_min_hz: TracedValue | None
    bp_freq_max_hz: TracedValue | None
    escape_wheel_module_mm: TracedValue
    escape_wheel_od_mm: TracedValue
    escape_wheel_root_dia_mm: TracedValue
    escape_wheel_thickness_mm: TracedValue
    escape_wheel_bore_mm: TracedValue
    escape_wheel_spoke_count: TracedValue
    escape_wheel_spoke_dia_mm: TracedValue
    escape_wheel_spoke_pcd_mm: TracedValue
    escape_wheel_clip_crest: bool


@dataclass(frozen=True)
class RemontoireSpec:
    working_nominal_torque_n_m: TracedValue
    working_clutch_torque_n_m: TracedValue
    bp_nominal_torque_n_m: TracedValue
    bp_clutch_torque_n_m: TracedValue
    bp_ribbon_t_mm: TracedValue
    bp_ribbon_b_mm: TracedValue
    bp_ribbon_L_mm: TracedValue
    working_ribbon_t_mm: TracedValue
    working_ribbon_b_mm: TracedValue
    working_ribbon_L_mm: TracedValue
    wind_up_angle_deg: TracedValue
    wind_band_deg: TracedValue
    prewind_turns: TracedValue
    nivaflex_E_pa: TracedValue
    nivaflex_allowable_static_pa: TracedValue
    spring_steel_E_pa: TracedValue
    trip_energy_share: TracedValue
    trip_angle_deg: TracedValue
    headroom_factor: TracedValue


@dataclass(frozen=True)
class IndexerDriveSpec:
    step_time_s: TracedValue
    settle_time_s: TracedValue
    vca_jitter_s: TracedValue
    lock_radius_m: TracedValue
    carrier_drag_min_n_m: TracedValue
    carrier_drag_max_n_m: TracedValue
    indexed_inertia_baseline_kg_m2: TracedValue
    indexed_inertia_light_kg_m2: TracedValue
    motor_model: str
    motor_nom_torque_n_m: TracedValue
    motor_stall_torque_n_m: TracedValue
    motor_nom_speed_rpm: TracedValue
    motor_kt_n_m_per_a: TracedValue
    motor_resistance_ohm: TracedValue
    motor_rotor_inertia_kg_m2: TracedValue
    gearhead_model: str
    gearhead_3stage_eta: TracedValue
    gearhead_3stage_backlash_deg: TracedValue
    gearhead_3stage_cont_torque_n_m: TracedValue
    gearhead_3stage_max_in_rpm: TracedValue
    reverse_catch_torque_n_m: TracedValue
    cock_hold_target_deg: TracedValue


@dataclass(frozen=True)
class SourceChannelSpec:
    id: str
    part_number: str
    wavelength_nm: TracedValue
    power_w: TracedValue
    beam_major_mm: TracedValue
    beam_minor_mm: TracedValue
    divergence_rad: TracedValue
    housing_od_mm: TracedValue
    housing_len_mm: TracedValue
    azimuth_deg: TracedValue
    radial_offset_mm: TracedValue


@dataclass(frozen=True)
class OpticsSpec:
    source_kind: str  # "cob" | "rgb_laser_diode"
    source_part_number: str
    source_power_w: TracedValue
    source_les_diameter_mm: TracedValue | None
    collimator_aperture_mm: TracedValue | None
    collimator_focal_mm: TracedValue | None
    output_aperture_mm: TracedValue | None
    output_focal_mm: TracedValue | None
    claim_divergence_mrad: TracedValue | None
    working_divergence_deg: TracedValue
    claim_beam_diameter_mm: TracedValue | None
    dove_aperture_mm: TracedValue
    dove_length_mm: TracedValue
    dove_length_options_mm: dict[str, TracedValue]
    dove_part_number: str
    prism_material: str
    channels: tuple[SourceChannelSpec, ...] = ()
    dichroic_plates: tuple[dict[str, Any], ...] = ()
    combiner_z0_mm: TracedValue | None = None
    combiner_z1_mm: TracedValue | None = None
    throw_min_m: TracedValue = field(
        default_factory=lambda: TracedValue(5.0, "m", "T", "docs/user-specification.md §4.2")
    )
    throw_max_m: TracedValue = field(
        default_factory=lambda: TracedValue(50.0, "m", "T", "docs/user-specification.md §4.2")
    )


@dataclass(frozen=True)
class ChassisSpec:
    clear_bore_mm: TracedValue
    chassis_profile_default: str  # "round_od120_wall10" | "square_150x150" | "round_od38p1_wall1p24"
    round_od_mm: TracedValue
    round_wall_mm: TracedValue
    square_size_mm: TracedValue | None
    length_mm: TracedValue
    baseline_reference_od_mm: TracedValue
    baseline_reference_len_mm: TracedValue
    bulkhead_register_od_mm: TracedValue | None
    bulkhead_thickness_mm: TracedValue | None
    subplate_size_mm: TracedValue | None
    subplate_thickness_mm: TracedValue | None
    subplate_pocket_dia_mm: TracedValue | None
    subplate_pocket_depth_mm: TracedValue | None
    subplate_pocket_count_default: TracedValue | None
    yoke_inner_span_mm: TracedValue | None
    yoke_side_plate_mm: TracedValue | None
    yoke_top_block_mm: TracedValue | None
    yoke_trunnion_bore_mm: TracedValue | None
    yoke_trunnion_z_mm: TracedValue | None
    carrier_od_mm: TracedValue
    carrier_id_mm: TracedValue
    carrier_length_mm: TracedValue
    carrier_bearing_id_mm: TracedValue
    carrier_bearing_od_mm: TracedValue
    carrier_bearing_w_mm: TracedValue
    optical_barrel_od_mm: TracedValue | None = None
    optical_barrel_id_mm: TracedValue | None = None
    optical_barrel_len_mm: TracedValue | None = None
    optical_barrel_z0_mm: TracedValue | None = None


@dataclass(frozen=True)
class MoverSpec:
    enabled: bool
    pan_range_deg: TracedValue
    tilt_range_deg: TracedValue
    clear_margin_mm: TracedValue
    yoke_inside_mm: TracedValue
    arm_idler_t_mm: TracedValue
    arm_drive_t_mm: TracedValue
    bridge_h_mm: TracedValue
    bridge_depth_mm: TracedValue
    base_xy_mm: TracedValue
    base_z_mm: TracedValue
    pan_motor_model: str
    pan_motor_size_mm: TracedValue
    pan_motor_len_mm: TracedValue
    pan_motor_holding_n_m: TracedValue
    tilt_motor_model: str
    tilt_motor_size_mm: TracedValue
    tilt_motor_len_mm: TracedValue
    tilt_motor_holding_n_m: TracedValue
    belt_ratio: TracedValue
    belt_efficiency: TracedValue
    slip_ring_model: str
    slip_ring_od_mm: TracedValue
    slip_ring_len_mm: TracedValue
    home_sensor_model: str
    home_repeatability_deg: TracedValue
    imu_model: str
    imu_disagree_threshold_deg: TracedValue
    study_osc_bias_deg: TracedValue
    study_q_assumed: TracedValue
    residual_cm_error_mm: TracedValue
    yoke_and_base_mass_kg: TracedValue
    mass_lumps_g_at_z_mm: tuple[tuple[str, float, float], ...]


@dataclass(frozen=True)
class OpenOptionsSpec:
    """Explicitly parameterized OPEN/sub-OPEN decisions; never silently locked."""

    values: dict[str, Any]


@dataclass(frozen=True)
class DeviceSpec:
    schema_version: str
    config_id: str
    name: str
    description: str
    status: str
    chassis: ChassisSpec
    flexure: FlexureSpec
    escapement: EscapementSpec
    remontoire: RemontoireSpec
    indexer_drive: IndexerDriveSpec
    optics: OpticsSpec
    mover: MoverSpec | None
    open_options: OpenOptionsSpec
    not_claimed: tuple[str, ...] = DEFAULT_NOT_CLAIMED

    def __post_init__(self) -> None:
        if self.schema_version != SCHEMA_VERSION:
            raise ValueError(
                f"DeviceSpec schema_version {self.schema_version!r} != expected {SCHEMA_VERSION!r}"
            )
        # Validate no [V] tags leaked anywhere inside nested dataclasses.
        self._assert_no_v_tag(self)

    @classmethod
    def _assert_no_v_tag(cls, obj: Any) -> None:
        if isinstance(obj, TracedValue):
            if obj.tag not in ALLOWED_TAGS:
                raise ValueError(f"Forbidden tag {obj.tag!r}")
            return
        if hasattr(obj, "__dataclass_fields__"):
            for f in fields(obj):
                cls._assert_no_v_tag(getattr(obj, f.name))
        elif isinstance(obj, (list, tuple)):
            for item in obj:
                cls._assert_no_v_tag(item)
        elif isinstance(obj, dict):
            for val in obj.values():
                cls._assert_no_v_tag(val)

    def to_dict(self) -> dict[str, Any]:
        return _serialize(self)


def _serialize(obj: Any) -> Any:
    if isinstance(obj, TracedValue):
        return obj.to_dict()
    if hasattr(obj, "__dataclass_fields__"):
        return {f.name: _serialize(getattr(obj, f.name)) for f in fields(obj)}
    if isinstance(obj, (list, tuple)):
        return [_serialize(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _serialize(v) for k, v in obj.items()}
    return obj


def _load_material(raw: dict[str, Any]) -> MaterialSpec:
    return MaterialSpec(
        id=raw["id"],
        name=raw["name"],
        young_modulus_pa=_tv(raw["young_modulus_pa"]),
        poisson_ratio=_tv(raw["poisson_ratio"]),
        density_kg_m3=_tv(raw["density_kg_m3"]),
        allowable_stress_pa=_tv(raw["allowable_stress_pa"]),
        yield_stress_pa=_tv(raw["yield_stress_pa"]) if raw.get("yield_stress_pa") else None,
    )


def _opt_tv(raw: dict[str, Any] | None) -> TracedValue | None:
    return _tv(raw) if raw is not None else None


def _load_device_dict(raw: dict[str, Any]) -> DeviceSpec:
    ch = raw["chassis"]
    chassis = ChassisSpec(
        clear_bore_mm=_tv(ch["clear_bore_mm"]),
        chassis_profile_default=ch["chassis_profile_default"],
        round_od_mm=_tv(ch["round_od_mm"]),
        round_wall_mm=_tv(ch["round_wall_mm"]),
        square_size_mm=_opt_tv(ch.get("square_size_mm")),
        length_mm=_tv(ch["length_mm"]),
        baseline_reference_od_mm=_tv(ch["baseline_reference_od_mm"]),
        baseline_reference_len_mm=_tv(ch["baseline_reference_len_mm"]),
        bulkhead_register_od_mm=_opt_tv(ch.get("bulkhead_register_od_mm")),
        bulkhead_thickness_mm=_opt_tv(ch.get("bulkhead_thickness_mm")),
        subplate_size_mm=_opt_tv(ch.get("subplate_size_mm")),
        subplate_thickness_mm=_opt_tv(ch.get("subplate_thickness_mm")),
        subplate_pocket_dia_mm=_opt_tv(ch.get("subplate_pocket_dia_mm")),
        subplate_pocket_depth_mm=_opt_tv(ch.get("subplate_pocket_depth_mm")),
        subplate_pocket_count_default=_opt_tv(ch.get("subplate_pocket_count_default")),
        yoke_inner_span_mm=_opt_tv(ch.get("yoke_inner_span_mm")),
        yoke_side_plate_mm=_opt_tv(ch.get("yoke_side_plate_mm")),
        yoke_top_block_mm=_opt_tv(ch.get("yoke_top_block_mm")),
        yoke_trunnion_bore_mm=_opt_tv(ch.get("yoke_trunnion_bore_mm")),
        yoke_trunnion_z_mm=_opt_tv(ch.get("yoke_trunnion_z_mm")),
        carrier_od_mm=_tv(ch["carrier_od_mm"]),
        carrier_id_mm=_tv(ch["carrier_id_mm"]),
        carrier_length_mm=_tv(ch["carrier_length_mm"]),
        carrier_bearing_id_mm=_tv(ch["carrier_bearing_id_mm"]),
        carrier_bearing_od_mm=_tv(ch["carrier_bearing_od_mm"]),
        carrier_bearing_w_mm=_tv(ch["carrier_bearing_w_mm"]),
        optical_barrel_od_mm=_opt_tv(ch.get("optical_barrel_od_mm")),
        optical_barrel_id_mm=_opt_tv(ch.get("optical_barrel_id_mm")),
        optical_barrel_len_mm=_opt_tv(ch.get("optical_barrel_len_mm")),
        optical_barrel_z0_mm=_opt_tv(ch.get("optical_barrel_z0_mm")),
    )

    fl = raw["flexure"]
    flexure = FlexureSpec(
        material=_load_material(fl["material"]),
        alt_material=_load_material(fl["alt_material"]) if fl.get("alt_material") else None,
        leaf_count=_tv(fl["leaf_count"]),
        thickness_m=_tv(fl["thickness_m"]),
        bp_thickness_m=_opt_tv(fl.get("bp_thickness_m")),
        width_m=_tv(fl["width_m"]),
        l0_m=_tv(fl["l0_m"]),
        l_long_m=_tv(fl["l_long_m"]),
        l_short_spec_m=_tv(fl["l_short_spec_m"]),
        amplitude_target_rad=_tv(fl["amplitude_target_rad"]),
        bp_amplitude_limit_rad=_opt_tv(fl.get("bp_amplitude_limit_rad")),
        axial_separation_m=_tv(fl["axial_separation_m"]),
        hard_stop_gap_m=_tv(fl["hard_stop_gap_m"]),
        hard_stop_gap_alt_m=_opt_tv(fl.get("hard_stop_gap_alt_m")),
        use_spec_curb_law=bool(fl["use_spec_curb_law"]),
        k_base_n_m_per_rad=_opt_tv(fl.get("k_base_n_m_per_rad")),
        l_ref_m=_opt_tv(fl.get("l_ref_m")),
        gravity_shift_target_m=_tv(fl["gravity_shift_target_m"]),
        ring_outer_radius_m=_tv(fl["ring_outer_radius_m"]),
        ring_inner_radius_m=_tv(fl["ring_inner_radius_m"]),
        ring_height_m=_tv(fl["ring_height_m"]),
        ring_mass_kg=_tv(fl["ring_mass_kg"]),
        ring_inertia_kg_m2=_tv(fl["ring_inertia_kg_m2"]),
    )

    es = raw["escapement"]
    escapement = EscapementSpec(
        dt_s=_tv(es["dt_s"]),
        q_factor=_tv(es["q_factor"]),
        tooth_count=_tv(es["tooth_count"]),
        facet_count=_tv(es["facet_count"]),
        facet_tilt_deg=_tv(es["facet_tilt_deg"]),
        lift_half_deg=_tv(es["lift_half_deg"]),
        blank_half_deg=_tv(es["blank_half_deg"]),
        unlock_amp_deg=_tv(es["unlock_amp_deg"]),
        omega_epsilon=_tv(es["omega_epsilon"]),
        escapement_efficiency=_tv(es["escapement_efficiency"]),
        target_freq_min_hz=_tv(es["target_freq_min_hz"]),
        target_freq_max_hz=_tv(es["target_freq_max_hz"]),
        bp_freq_min_hz=_opt_tv(es.get("bp_freq_min_hz")),
        bp_freq_max_hz=_opt_tv(es.get("bp_freq_max_hz")),
        escape_wheel_module_mm=_tv(es["escape_wheel_module_mm"]),
        escape_wheel_od_mm=_tv(es["escape_wheel_od_mm"]),
        escape_wheel_root_dia_mm=_tv(es["escape_wheel_root_dia_mm"]),
        escape_wheel_thickness_mm=_tv(es["escape_wheel_thickness_mm"]),
        escape_wheel_bore_mm=_tv(es["escape_wheel_bore_mm"]),
        escape_wheel_spoke_count=_tv(es["escape_wheel_spoke_count"]),
        escape_wheel_spoke_dia_mm=_tv(es["escape_wheel_spoke_dia_mm"]),
        escape_wheel_spoke_pcd_mm=_tv(es["escape_wheel_spoke_pcd_mm"]),
        escape_wheel_clip_crest=bool(es["escape_wheel_clip_crest"]),
    )

    rm = raw["remontoire"]
    remontoire = RemontoireSpec(
        working_nominal_torque_n_m=_tv(rm["working_nominal_torque_n_m"]),
        working_clutch_torque_n_m=_tv(rm["working_clutch_torque_n_m"]),
        bp_nominal_torque_n_m=_tv(rm["bp_nominal_torque_n_m"]),
        bp_clutch_torque_n_m=_tv(rm["bp_clutch_torque_n_m"]),
        bp_ribbon_t_mm=_tv(rm["bp_ribbon_t_mm"]),
        bp_ribbon_b_mm=_tv(rm["bp_ribbon_b_mm"]),
        bp_ribbon_L_mm=_tv(rm["bp_ribbon_L_mm"]),
        working_ribbon_t_mm=_tv(rm["working_ribbon_t_mm"]),
        working_ribbon_b_mm=_tv(rm["working_ribbon_b_mm"]),
        working_ribbon_L_mm=_tv(rm["working_ribbon_L_mm"]),
        wind_up_angle_deg=_tv(rm["wind_up_angle_deg"]),
        wind_band_deg=_tv(rm["wind_band_deg"]),
        prewind_turns=_tv(rm["prewind_turns"]),
        nivaflex_E_pa=_tv(rm["nivaflex_E_pa"]),
        nivaflex_allowable_static_pa=_tv(rm["nivaflex_allowable_static_pa"]),
        spring_steel_E_pa=_tv(rm["spring_steel_E_pa"]),
        trip_energy_share=_tv(rm["trip_energy_share"]),
        trip_angle_deg=_tv(rm["trip_angle_deg"]),
        headroom_factor=_tv(rm["headroom_factor"]),
    )

    ix = raw["indexer_drive"]
    indexer_drive = IndexerDriveSpec(
        step_time_s=_tv(ix["step_time_s"]),
        settle_time_s=_tv(ix["settle_time_s"]),
        vca_jitter_s=_tv(ix["vca_jitter_s"]),
        lock_radius_m=_tv(ix["lock_radius_m"]),
        carrier_drag_min_n_m=_tv(ix["carrier_drag_min_n_m"]),
        carrier_drag_max_n_m=_tv(ix["carrier_drag_max_n_m"]),
        indexed_inertia_baseline_kg_m2=_tv(ix["indexed_inertia_baseline_kg_m2"]),
        indexed_inertia_light_kg_m2=_tv(ix["indexed_inertia_light_kg_m2"]),
        motor_model=ix["motor_model"],
        motor_nom_torque_n_m=_tv(ix["motor_nom_torque_n_m"]),
        motor_stall_torque_n_m=_tv(ix["motor_stall_torque_n_m"]),
        motor_nom_speed_rpm=_tv(ix["motor_nom_speed_rpm"]),
        motor_kt_n_m_per_a=_tv(ix["motor_kt_n_m_per_a"]),
        motor_resistance_ohm=_tv(ix["motor_resistance_ohm"]),
        motor_rotor_inertia_kg_m2=_tv(ix["motor_rotor_inertia_kg_m2"]),
        gearhead_model=ix["gearhead_model"],
        gearhead_3stage_eta=_tv(ix["gearhead_3stage_eta"]),
        gearhead_3stage_backlash_deg=_tv(ix["gearhead_3stage_backlash_deg"]),
        gearhead_3stage_cont_torque_n_m=_tv(ix["gearhead_3stage_cont_torque_n_m"]),
        gearhead_3stage_max_in_rpm=_tv(ix["gearhead_3stage_max_in_rpm"]),
        reverse_catch_torque_n_m=_tv(ix["reverse_catch_torque_n_m"]),
        cock_hold_target_deg=_tv(ix["cock_hold_target_deg"]),
    )

    op = raw["optics"]
    channels = tuple(
        SourceChannelSpec(
            id=c["id"],
            part_number=c["part_number"],
            wavelength_nm=_tv(c["wavelength_nm"]),
            power_w=_tv(c["power_w"]),
            beam_major_mm=_tv(c["beam_major_mm"]),
            beam_minor_mm=_tv(c["beam_minor_mm"]),
            divergence_rad=_tv(c["divergence_rad"]),
            housing_od_mm=_tv(c["housing_od_mm"]),
            housing_len_mm=_tv(c["housing_len_mm"]),
            azimuth_deg=_tv(c["azimuth_deg"]),
            radial_offset_mm=_tv(c["radial_offset_mm"]),
        )
        for c in op.get("channels", [])
    )
    optics = OpticsSpec(
        source_kind=op["source_kind"],
        source_part_number=op["source_part_number"],
        source_power_w=_tv(op["source_power_w"]),
        source_les_diameter_mm=_opt_tv(op.get("source_les_diameter_mm")),
        collimator_aperture_mm=_opt_tv(op.get("collimator_aperture_mm")),
        collimator_focal_mm=_opt_tv(op.get("collimator_focal_mm")),
        output_aperture_mm=_opt_tv(op.get("output_aperture_mm")),
        output_focal_mm=_opt_tv(op.get("output_focal_mm")),
        claim_divergence_mrad=_opt_tv(op.get("claim_divergence_mrad")),
        working_divergence_deg=_tv(op["working_divergence_deg"]),
        claim_beam_diameter_mm=_opt_tv(op.get("claim_beam_diameter_mm")),
        dove_aperture_mm=_tv(op["dove_aperture_mm"]),
        dove_length_mm=_tv(op["dove_length_mm"]),
        dove_length_options_mm={k: _tv(v) for k, v in op.get("dove_length_options_mm", {}).items()},
        dove_part_number=op["dove_part_number"],
        prism_material=op["prism_material"],
        channels=channels,
        dichroic_plates=tuple(op.get("dichroic_plates", [])),
        combiner_z0_mm=_opt_tv(op.get("combiner_z0_mm")),
        combiner_z1_mm=_opt_tv(op.get("combiner_z1_mm")),
        throw_min_m=_tv(op["throw_min_m"]),
        throw_max_m=_tv(op["throw_max_m"]),
    )

    mover = None
    if raw.get("mover") is not None:
        mv = raw["mover"]
        mover = MoverSpec(
            enabled=bool(mv["enabled"]),
            pan_range_deg=_tv(mv["pan_range_deg"]),
            tilt_range_deg=_tv(mv["tilt_range_deg"]),
            clear_margin_mm=_tv(mv["clear_margin_mm"]),
            yoke_inside_mm=_tv(mv["yoke_inside_mm"]),
            arm_idler_t_mm=_tv(mv["arm_idler_t_mm"]),
            arm_drive_t_mm=_tv(mv["arm_drive_t_mm"]),
            bridge_h_mm=_tv(mv["bridge_h_mm"]),
            bridge_depth_mm=_tv(mv["bridge_depth_mm"]),
            base_xy_mm=_tv(mv["base_xy_mm"]),
            base_z_mm=_tv(mv["base_z_mm"]),
            pan_motor_model=mv["pan_motor_model"],
            pan_motor_size_mm=_tv(mv["pan_motor_size_mm"]),
            pan_motor_len_mm=_tv(mv["pan_motor_len_mm"]),
            pan_motor_holding_n_m=_tv(mv["pan_motor_holding_n_m"]),
            tilt_motor_model=mv["tilt_motor_model"],
            tilt_motor_size_mm=_tv(mv["tilt_motor_size_mm"]),
            tilt_motor_len_mm=_tv(mv["tilt_motor_len_mm"]),
            tilt_motor_holding_n_m=_tv(mv["tilt_motor_holding_n_m"]),
            belt_ratio=_tv(mv["belt_ratio"]),
            belt_efficiency=_tv(mv["belt_efficiency"]),
            slip_ring_model=mv["slip_ring_model"],
            slip_ring_od_mm=_tv(mv["slip_ring_od_mm"]),
            slip_ring_len_mm=_tv(mv["slip_ring_len_mm"]),
            home_sensor_model=mv["home_sensor_model"],
            home_repeatability_deg=_tv(mv["home_repeatability_deg"]),
            imu_model=mv["imu_model"],
            imu_disagree_threshold_deg=_tv(mv["imu_disagree_threshold_deg"]),
            study_osc_bias_deg=_tv(mv["study_osc_bias_deg"]),
            study_q_assumed=_tv(mv["study_q_assumed"]),
            residual_cm_error_mm=_tv(mv["residual_cm_error_mm"]),
            yoke_and_base_mass_kg=_tv(mv["yoke_and_base_mass_kg"]),
            mass_lumps_g_at_z_mm=tuple((n, float(m), float(z)) for n, m, z in mv["mass_lumps_g_at_z_mm"]),
        )

    return DeviceSpec(
        schema_version=raw["schema_version"],
        config_id=raw["config_id"],
        name=raw["name"],
        description=raw["description"],
        status=raw["status"],
        chassis=chassis,
        flexure=flexure,
        escapement=escapement,
        remontoire=remontoire,
        indexer_drive=indexer_drive,
        optics=optics,
        mover=mover,
        open_options=OpenOptionsSpec(values=dict(raw.get("open_options", {}))),
        not_claimed=tuple(raw.get("not_claimed", DEFAULT_NOT_CLAIMED)),
    )


def list_device_configs() -> list[str]:
    return ["baseline-cob-56", "compact-laser-38"]


def load_device_spec(config_id_or_path: str | Path) -> DeviceSpec:
    p = Path(config_id_or_path)
    if p.exists():
        path = p
    else:
        slug = str(config_id_or_path).replace("-", "_")
        path = CONFIG_DIR / f"{slug}.json"
        if not path.exists():
            raise FileNotFoundError(
                f"Unknown DeviceSpec {config_id_or_path!r}. Available: {list_device_configs()}"
            )
    raw = json.loads(path.read_text(encoding="utf-8"))
    return _load_device_dict(raw)
