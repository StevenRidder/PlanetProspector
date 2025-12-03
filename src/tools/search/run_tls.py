"""
Transit Least Squares (TLS) Search Tool

Runs the TLS algorithm on a light curve to find transit signals.
TLS is more sensitive than BLS for small planets because it uses
a physically realistic transit shape with limb darkening.
"""

from typing import List, Optional, Type
from pydantic import BaseModel, Field

from ...engine import Tool, ToolMetadata


class RunTLSInput(BaseModel):
    """Input schema for TLS search."""
    
    time: List[float] = Field(..., description="Time array (BJD or similar)")
    flux: List[float] = Field(..., description="Normalized flux array")
    flux_err: Optional[List[float]] = Field(None, description="Flux uncertainties")
    
    # Search parameters
    period_min: float = Field(0.5, description="Minimum period to search (days)")
    period_max: float = Field(20.0, description="Maximum period to search (days)")
    
    # Detection threshold
    sde_threshold: float = Field(7.0, description="Minimum SDE for detection")
    
    # Stellar parameters (optional, improves sensitivity)
    stellar_radius: Optional[float] = Field(None, description="Stellar radius in solar radii")
    stellar_mass: Optional[float] = Field(None, description="Stellar mass in solar masses")
    stellar_logg: Optional[float] = Field(None, description="Stellar log(g)")
    
    # Search configuration
    oversampling_factor: int = Field(3, description="Period grid oversampling")
    duration_grid_step: float = Field(1.05, description="Duration grid step factor")
    n_transits_min: int = Field(2, description="Minimum number of transits required")


class TransitCandidate(BaseModel):
    """A detected transit candidate."""
    
    period: float  # days
    epoch: float  # T0 in same units as input time
    depth: float  # Fractional depth (e.g., 0.01 = 1%)
    depth_ppm: float  # Depth in parts per million
    duration: float  # Transit duration in days
    sde: float  # Signal Detection Efficiency
    snr: float  # Signal-to-noise ratio
    
    # Additional metrics
    rp_rs: float  # Planet-to-star radius ratio
    odd_even_mismatch: float  # Difference between odd/even depths
    transit_count: int  # Number of transits in data
    
    # Folded light curve for visualization
    phase: List[float]
    folded_flux: List[float]


class RunTLSOutput(BaseModel):
    """Output from TLS search."""
    
    candidates: List[TransitCandidate]
    searched: bool = True
    period_grid_size: int = 0
    search_time_seconds: float = 0.0


class RunTLSTool(Tool):
    """
    Run Transit Least Squares search on a light curve.
    
    TLS uses a physically realistic transit model including:
    - Proper limb darkening
    - Realistic ingress/egress shape
    - Optimal treatment of grazing transits
    
    This gives ~10-20% better sensitivity than BLS for small planets.
    
    Reference: Hippke & Heller 2019 (arXiv:1901.02015)
    """
    
    @classmethod
    def get_metadata(cls) -> ToolMetadata:
        return ToolMetadata(
            fqtn="exoplanet.search.run_tls",
            name="Run TLS",
            description="Transit Least Squares search for periodic transit signals",
            version="1.0.0",
            tags=["search", "transit", "tls", "detection"]
        )
    
    @classmethod
    def get_input_schema(cls) -> Type[BaseModel]:
        return RunTLSInput
    
    def run(self, inputs: RunTLSInput) -> RunTLSOutput:
        """
        Execute TLS search and return candidates above threshold.
        """
        from transitleastsquares import transitleastsquares
        import numpy as np
        import time as time_module
        
        start_time = time_module.time()
        
        # Convert to numpy arrays
        t = np.array(inputs.time)
        f = np.array(inputs.flux)
        
        # Handle flux errors
        if inputs.flux_err is not None:
            f_err = np.array(inputs.flux_err)
        else:
            f_err = None
        
        # Build TLS model
        model = transitleastsquares(t, f, f_err)
        
        # Configure search parameters
        search_kwargs = {
            'period_min': inputs.period_min,
            'period_max': inputs.period_max,
            'oversampling_factor': inputs.oversampling_factor,
            'duration_grid_step': inputs.duration_grid_step,
            'n_transits_min': inputs.n_transits_min,
        }
        
        # Add stellar parameters if provided
        if inputs.stellar_radius is not None:
            search_kwargs['R_star'] = inputs.stellar_radius
        if inputs.stellar_mass is not None:
            search_kwargs['M_star'] = inputs.stellar_mass
        
        # Run the search
        results = model.power(**search_kwargs)
        
        elapsed = time_module.time() - start_time
        
        # Check if we found a significant signal
        candidates = []
        if results.SDE >= inputs.sde_threshold:
            # Calculate depth in ppm
            depth_ppm = (1 - results.depth) * 1e6 if results.depth < 1 else (results.depth - 1) * 1e6
            
            candidate = TransitCandidate(
                period=float(results.period),
                epoch=float(results.T0),
                depth=float(1 - results.depth) if results.depth < 1 else float(results.depth - 1),
                depth_ppm=float(abs(depth_ppm)),
                duration=float(results.duration),
                sde=float(results.SDE),
                snr=float(results.snr) if hasattr(results, 'snr') else float(results.SDE),
                rp_rs=float(results.rp_rs) if hasattr(results, 'rp_rs') else float(np.sqrt(abs(1 - results.depth))),
                odd_even_mismatch=float(results.odd_even_mismatch) if hasattr(results, 'odd_even_mismatch') else 0.0,
                transit_count=int(results.transit_count) if hasattr(results, 'transit_count') else int(results.distinct_transit_count),
                phase=results.folded_phase.tolist() if hasattr(results, 'folded_phase') else [],
                folded_flux=results.folded_y.tolist() if hasattr(results, 'folded_y') else []
            )
            candidates.append(candidate)
        
        return RunTLSOutput(
            candidates=candidates,
            searched=True,
            period_grid_size=len(results.periods) if hasattr(results, 'periods') else 0,
            search_time_seconds=elapsed
        )

