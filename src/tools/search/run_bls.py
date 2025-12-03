"""
Box Least Squares (BLS) Search Tool

Classic transit detection algorithm. Faster than TLS but less sensitive
for small planets. Good for quick screening.
"""

from typing import List, Optional, Type
from pydantic import BaseModel, Field

from ...engine import Tool, ToolMetadata


class RunBLSInput(BaseModel):
    """Input schema for BLS search."""
    
    time: List[float] = Field(..., description="Time array")
    flux: List[float] = Field(..., description="Normalized flux array")
    
    period_min: float = Field(0.5, description="Minimum period (days)")
    period_max: float = Field(20.0, description="Maximum period (days)")
    
    duration_min: float = Field(0.01, description="Minimum transit duration (days)")
    duration_max: float = Field(0.5, description="Maximum transit duration (days)")
    
    frequency_factor: float = Field(1.0, description="Frequency grid oversampling")
    power_threshold: float = Field(0.01, description="Minimum power for detection")


class BLSCandidate(BaseModel):
    """A BLS detection."""
    
    period: float
    epoch: float
    depth: float
    duration: float
    power: float  # BLS power statistic


class RunBLSOutput(BaseModel):
    """Output from BLS search."""
    
    candidates: List[BLSCandidate]
    best_period: float
    best_power: float


class RunBLSTool(Tool):
    """
    Run Box Least Squares transit search.
    
    BLS is the classic algorithm that treats transits as simple
    box-shaped dips. Faster than TLS but assumes a simplified model.
    
    Good for:
    - Quick initial screening
    - Deep transits (hot Jupiters)
    - When speed matters more than sensitivity
    """
    
    @classmethod
    def get_metadata(cls) -> ToolMetadata:
        return ToolMetadata(
            fqtn="exoplanet.search.run_bls",
            name="Run BLS",
            description="Box Least Squares transit search",
            version="1.0.0",
            tags=["search", "transit", "bls", "detection"]
        )
    
    @classmethod
    def get_input_schema(cls) -> Type[BaseModel]:
        return RunBLSInput
    
    def run(self, inputs: RunBLSInput) -> RunBLSOutput:
        """Execute BLS search."""
        from astropy.timeseries import BoxLeastSquares
        import astropy.units as u
        import numpy as np
        
        t = np.array(inputs.time)
        f = np.array(inputs.flux)
        
        # Create BLS model
        bls = BoxLeastSquares(t * u.day, f)
        
        # Generate period grid
        periodogram = bls.autopower(
            duration=np.linspace(inputs.duration_min, inputs.duration_max, 10) * u.day,
            minimum_period=inputs.period_min * u.day,
            maximum_period=inputs.period_max * u.day,
            frequency_factor=inputs.frequency_factor
        )
        
        # Find best period
        best_idx = np.argmax(periodogram.power)
        best_period = periodogram.period[best_idx].value
        best_power = periodogram.power[best_idx]
        
        # Get transit parameters at best period
        stats = bls.compute_stats(
            periodogram.period[best_idx],
            periodogram.duration[best_idx],
            periodogram.transit_time[best_idx]
        )
        
        candidates = []
        if best_power >= inputs.power_threshold:
            candidates.append(BLSCandidate(
                period=float(best_period),
                epoch=float(periodogram.transit_time[best_idx].value),
                depth=float(stats['depth'][0]) if hasattr(stats['depth'], '__len__') else float(stats['depth']),
                duration=float(periodogram.duration[best_idx].value),
                power=float(best_power)
            ))
        
        return RunBLSOutput(
            candidates=candidates,
            best_period=float(best_period),
            best_power=float(best_power)
        )

