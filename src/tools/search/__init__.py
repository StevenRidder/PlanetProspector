"""
Search Tools - Transit detection algorithms.

Wraps TLS (Transit Least Squares) and SHERLOCK for finding transit signals.
"""

from .run_tls import RunTLSTool
from .run_sherlock import RunSherlockTool
from .run_bls import RunBLSTool


def register_search_tools(registry):
    """Register all search tools."""
    registry.register(RunTLSTool)
    registry.register(RunSherlockTool)
    registry.register(RunBLSTool)


__all__ = [
    "RunTLSTool",
    "RunSherlockTool",
    "RunBLSTool",
    "register_search_tools",
]

