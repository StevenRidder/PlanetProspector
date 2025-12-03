"""
Model Tools - Transit modeling and parameter estimation.

Once a candidate is found and vetted, these tools fit transit models
to extract physical parameters (planet radius, orbital parameters, etc.)
"""

from .fit_transit import FitTransitTool


def register_model_tools(registry):
    """Register all model tools."""
    registry.register(FitTransitTool)


__all__ = [
    "FitTransitTool",
    "register_model_tools",
]

