"""
PlanetProspector Tools

All tools follow the pattern:
- ToolMetadata for registration
- get_input_schema() returning a Pydantic model
- run() containing the actual implementation

Tools are the ONLY place external libraries are called directly.
"""

from .ingest import register_ingest_tools
from .search import register_search_tools
from .validate import register_validation_tools
from .model import register_model_tools


def register_all_tools(registry):
    """Register all available tools with the engine."""
    register_ingest_tools(registry)
    register_search_tools(registry)
    register_validation_tools(registry)
    register_model_tools(registry)

