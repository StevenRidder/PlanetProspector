"""
Validation Tools - False positive assessment and statistical validation.

The key tool here is TRICERATOPS, which calculates the probability that
a transit signal is a genuine planet vs various false positive scenarios.
"""

from .run_triceratops import RunTRICERATOPSTool
from .vetting_checks import VettingChecksTool
from .crossmatch import CrossmatchCatalogsTool


def register_validation_tools(registry):
    """Register all validation tools."""
    registry.register(RunTRICERATOPSTool)
    registry.register(VettingChecksTool)
    registry.register(CrossmatchCatalogsTool)


__all__ = [
    "RunTRICERATOPSTool",
    "VettingChecksTool",
    "CrossmatchCatalogsTool",
    "register_validation_tools",
]

