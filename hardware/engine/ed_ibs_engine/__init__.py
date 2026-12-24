"""ED-IBS unified device engineering engine.

Theoretical opto-mechanical calculations, FEA wrappers, optical ray tracing,
and spec-conflict auditing. Nothing here is hardware-validated or certified.
"""

from .schema import (
    SCHEMA_VERSION,
    DeviceSpec,
    TracedValue,
    load_device_spec,
    list_device_configs,
)

__all__ = [
    "SCHEMA_VERSION",
    "DeviceSpec",
    "TracedValue",
    "load_device_spec",
    "list_device_configs",
]
