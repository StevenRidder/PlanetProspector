"""
Ingest Tools - Data access layer for TESS light curves.

These tools wrap Lightkurve and eleanor to provide unified access
to both official TESS products and FFI extractions.
"""

from .fetch_lightcurve import FetchLightcurveTool
from .fetch_ffi import FetchFFILightcurveTool
from .search_targets import SearchTargetsTool


def register_ingest_tools(registry):
    """Register all ingest tools."""
    registry.register(FetchLightcurveTool)
    registry.register(FetchFFILightcurveTool)
    registry.register(SearchTargetsTool)


__all__ = [
    "FetchLightcurveTool",
    "FetchFFILightcurveTool",
    "SearchTargetsTool",
    "register_ingest_tools",
]

