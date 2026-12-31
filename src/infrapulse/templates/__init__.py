"""Config-driven reusable medallion ETL template contracts and runners (CAP-13)."""

from infrapulse.templates.runner import run_medallion_template
from infrapulse.templates.spec import MedallionLayersSpec, MedallionPipelineSpec, load_medallion_spec

__all__ = [
    "MedallionLayersSpec",
    "MedallionPipelineSpec",
    "load_medallion_spec",
    "run_medallion_template",
]
