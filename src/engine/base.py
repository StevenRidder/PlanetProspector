"""
Core workflow engine implementation.

All tool invocations go through engine.run_tool() or engine.schedule_workflow().
Direct library calls are forbidden outside of tool implementations.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Type
from pydantic import BaseModel
import logging

logger = logging.getLogger(__name__)


@dataclass
class ToolMetadata:
    """Metadata describing a tool."""
    
    fqtn: str  # Fully Qualified Tool Name, e.g., "exoplanet.ingest.fetch_lightcurve"
    name: str
    description: str
    version: str = "1.0.0"
    tags: List[str] = field(default_factory=list)


class Tool(ABC):
    """
    Base class for all tools in the workflow engine.
    
    Every tool must:
    1. Define metadata via get_metadata()
    2. Define input schema via get_input_schema()
    3. Implement run() with the actual logic
    
    Tools are the ONLY place where external libraries (lightkurve, TLS, etc.)
    are called directly. Everything else goes through engine.run_tool().
    """
    
    @classmethod
    @abstractmethod
    def get_metadata(cls) -> ToolMetadata:
        """Return tool metadata including FQTN, description, etc."""
        pass
    
    @classmethod
    @abstractmethod
    def get_input_schema(cls) -> Type[BaseModel]:
        """Return Pydantic model defining the input schema."""
        pass
    
    @abstractmethod
    def run(self, inputs: BaseModel) -> Any:
        """
        Execute the tool with validated inputs.
        
        This is where external library calls happen.
        """
        pass


@dataclass
class ToolInvocation:
    """Record of a tool invocation for auditing."""
    
    fqtn: str
    inputs: Dict[str, Any]
    outputs: Any
    started_at: datetime
    completed_at: datetime
    success: bool
    error: Optional[str] = None


class ToolRegistry:
    """Registry of all available tools."""
    
    def __init__(self):
        self._tools: Dict[str, Type[Tool]] = {}
    
    def register(self, tool_class: Type[Tool]) -> None:
        """Register a tool class."""
        metadata = tool_class.get_metadata()
        self._tools[metadata.fqtn] = tool_class
        logger.info(f"Registered tool: {metadata.fqtn}")
    
    def get(self, fqtn: str) -> Optional[Type[Tool]]:
        """Get a tool class by FQTN."""
        return self._tools.get(fqtn)
    
    def list_tools(self) -> List[ToolMetadata]:
        """List all registered tools."""
        return [tool.get_metadata() for tool in self._tools.values()]
    
    def list_by_tag(self, tag: str) -> List[ToolMetadata]:
        """List tools with a specific tag."""
        return [
            tool.get_metadata() 
            for tool in self._tools.values() 
            if tag in tool.get_metadata().tags
        ]


class WorkflowEngine:
    """
    Main workflow engine.
    
    All operations in the system go through this engine.
    - run_tool() for synchronous tool execution
    - schedule_workflow() for multi-step workflows
    """
    
    def __init__(self, registry: Optional[ToolRegistry] = None):
        self.registry = registry or ToolRegistry()
        self._invocation_log: List[ToolInvocation] = []
    
    def run_tool(self, fqtn: str, inputs: Dict[str, Any]) -> Any:
        """
        Execute a tool by its Fully Qualified Tool Name.
        
        Args:
            fqtn: Tool identifier, e.g., "exoplanet.ingest.fetch_lightcurve"
            inputs: Dictionary of input parameters
            
        Returns:
            Tool output (type depends on the tool)
            
        Raises:
            ValueError: If tool not found
            ValidationError: If inputs don't match schema
        """
        started_at = datetime.utcnow()
        
        # Get tool class
        tool_class = self.registry.get(fqtn)
        if not tool_class:
            raise ValueError(f"Tool not found: {fqtn}")
        
        # Validate inputs against schema
        input_schema = tool_class.get_input_schema()
        validated_inputs = input_schema(**inputs)
        
        # Execute tool
        try:
            tool_instance = tool_class()
            result = tool_instance.run(validated_inputs)
            
            # Log successful invocation
            self._invocation_log.append(ToolInvocation(
                fqtn=fqtn,
                inputs=inputs,
                outputs=result,
                started_at=started_at,
                completed_at=datetime.utcnow(),
                success=True
            ))
            
            logger.info(f"Tool {fqtn} completed successfully")
            return result
            
        except Exception as e:
            # Log failed invocation
            self._invocation_log.append(ToolInvocation(
                fqtn=fqtn,
                inputs=inputs,
                outputs=None,
                started_at=started_at,
                completed_at=datetime.utcnow(),
                success=False,
                error=str(e)
            ))
            
            logger.error(f"Tool {fqtn} failed: {e}")
            raise
    
    def schedule_workflow(self, workflow_name: str, inputs: Dict[str, Any]) -> str:
        """
        Schedule a multi-step workflow for execution.
        
        Args:
            workflow_name: Name of the workflow to execute
            inputs: Workflow input parameters
            
        Returns:
            Workflow execution ID for tracking
        """
        # TODO: Implement workflow scheduling
        # For now, workflows are defined as sequences of run_tool() calls
        raise NotImplementedError("Workflow scheduling coming soon")
    
    def get_invocation_log(self) -> List[ToolInvocation]:
        """Get the log of all tool invocations."""
        return self._invocation_log.copy()


# Global engine instance (can be replaced with DI in production)
_default_registry = ToolRegistry()
_default_engine = WorkflowEngine(_default_registry)


def get_engine() -> WorkflowEngine:
    """Get the default workflow engine instance."""
    return _default_engine


def get_registry() -> ToolRegistry:
    """Get the default tool registry."""
    return _default_registry

