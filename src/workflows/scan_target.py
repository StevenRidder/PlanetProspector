"""
Scan Target Workflow

Complete workflow to scan a single target for transit signals.
"""

from typing import Any, Dict, Optional
from ..engine import get_engine


def scan_target_workflow(
    tic_id: int,
    sector: Optional[int] = None,
    period_min: float = 0.5,
    period_max: float = 20.0,
    sde_threshold: float = 7.0,
    use_ffi: bool = False
) -> Dict[str, Any]:
    """
    Scan a single target for transit signals.
    
    This workflow:
    1. Fetches the light curve (SPOC or FFI)
    2. Runs TLS transit search
    3. Returns candidates if any found
    
    Args:
        tic_id: TESS Input Catalog ID
        sector: Specific sector (None for all)
        period_min: Minimum period to search (days)
        period_max: Maximum period to search (days)
        sde_threshold: Detection threshold
        use_ffi: Use FFI extraction instead of SPOC products
        
    Returns:
        Dictionary with light curve info and any candidates
    """
    engine = get_engine()
    
    # Step 1: Fetch light curve
    if use_ffi:
        if sector is None:
            raise ValueError("sector required for FFI extraction")
        lc_result = engine.run_tool(
            "exoplanet.ingest.fetch_ffi_lightcurve",
            {"tic_id": tic_id, "sector": sector}
        )
    else:
        lc_result = engine.run_tool(
            "exoplanet.ingest.fetch_lightcurve",
            {"tic_id": tic_id, "sector": sector}
        )
    
    # Step 2: Run TLS search
    tls_result = engine.run_tool(
        "exoplanet.search.run_tls",
        {
            "time": lc_result.time,
            "flux": lc_result.flux,
            "flux_err": lc_result.flux_err,
            "period_min": period_min,
            "period_max": period_max,
            "sde_threshold": sde_threshold
        }
    )
    
    return {
        "tic_id": tic_id,
        "sectors": lc_result.sectors,
        "n_points": len(lc_result.time),
        "candidates": tls_result.candidates,
        "search_time_seconds": tls_result.search_time_seconds
    }

