"""
Injection-Recovery Tests

Inject synthetic transit signals into real TESS light curves,
then test whether the pipeline can recover them.

This measures:
1. Detection completeness as a function of (period, depth, duration)
2. Parameter recovery accuracy
3. Pipeline sensitivity limits

Output: Sensitivity contour maps for the methods paper.
"""

import sys
from pathlib import Path
from dataclasses import dataclass
from typing import List, Tuple, Optional
import numpy as np

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


@dataclass
class InjectedPlanet:
    """A synthetic planet injected into a light curve."""
    
    period: float  # days
    epoch: float  # relative to light curve start
    depth: float  # fractional (e.g., 0.001 = 1000 ppm)
    duration: float  # days
    impact_param: float  # 0-1
    
    # What we measured (if recovered)
    recovered: bool = False
    measured_period: Optional[float] = None
    measured_depth: Optional[float] = None
    sde: Optional[float] = None


def inject_transit(
    time: np.ndarray,
    flux: np.ndarray,
    period: float,
    epoch: float,
    depth: float,
    duration: float,
    impact_param: float = 0.0
) -> np.ndarray:
    """
    Inject a synthetic transit signal into a light curve.
    
    Uses a simplified box model. For more realism, use batman.
    
    Args:
        time: Time array
        flux: Original flux array
        period: Orbital period (days)
        epoch: Mid-transit time of first transit
        depth: Transit depth (fractional)
        duration: Transit duration (days)
        impact_param: Impact parameter (affects ingress/egress shape)
        
    Returns:
        Modified flux array with injected transit
    """
    # Make a copy
    injected_flux = flux.copy()
    
    # Calculate phase
    phase = ((time - epoch) % period) / period
    phase[phase > 0.5] -= 1.0
    
    # Transit occurs near phase 0
    half_duration_phase = (duration / period) / 2
    
    # Simple box transit
    in_transit = np.abs(phase) < half_duration_phase
    
    # Apply transit (multiply by 1 - depth)
    injected_flux[in_transit] *= (1 - depth)
    
    return injected_flux


def generate_injection_grid(
    period_range: Tuple[float, float] = (0.5, 30.0),
    depth_range_ppm: Tuple[float, float] = (100, 10000),
    n_periods: int = 20,
    n_depths: int = 15,
    n_realizations: int = 5
) -> List[dict]:
    """
    Generate a grid of synthetic planets to inject.
    
    Args:
        period_range: (min, max) period in days
        depth_range_ppm: (min, max) depth in ppm
        n_periods: Number of period grid points
        n_depths: Number of depth grid points
        n_realizations: Number of random epochs per (period, depth)
        
    Returns:
        List of injection parameters
    """
    periods = np.logspace(
        np.log10(period_range[0]),
        np.log10(period_range[1]),
        n_periods
    )
    
    depths = np.logspace(
        np.log10(depth_range_ppm[0] / 1e6),
        np.log10(depth_range_ppm[1] / 1e6),
        n_depths
    )
    
    injections = []
    
    for period in periods:
        for depth in depths:
            for _ in range(n_realizations):
                # Random epoch within first period
                epoch = np.random.uniform(0, period)
                
                # Duration scales with period (Kepler's third law approximation)
                # For a Sun-like star and circular orbit:
                # duration ≈ 13 hours * (P/year)^(1/3)
                duration = 0.02 * period**(1/3)  # Very rough approximation
                
                # Random impact parameter
                impact = np.random.uniform(0, 0.8)
                
                injections.append({
                    "period": period,
                    "epoch": epoch,
                    "depth": depth,
                    "duration": duration,
                    "impact_param": impact
                })
    
    return injections


def run_injection_recovery(
    tic_id: int,
    sector: int,
    n_injections: int = 100,
    sde_threshold: float = 7.0,
    period_tolerance: float = 0.02
) -> dict:
    """
    Run injection-recovery test on a single light curve.
    
    Args:
        tic_id: Target to use as template
        sector: TESS sector
        n_injections: Number of synthetic planets to inject
        sde_threshold: Detection threshold
        period_tolerance: Fractional tolerance for period match
        
    Returns:
        Dictionary with recovery statistics
    """
    from engine import get_registry, get_engine
    from tools import register_all_tools
    
    # Initialize
    registry = get_registry()
    register_all_tools(registry)
    engine = get_engine()
    
    print(f"Running injection-recovery on TIC {tic_id}, sector {sector}")
    print(f"Injecting {n_injections} synthetic planets...")
    
    # Fetch baseline light curve
    lc = engine.run_tool(
        "exoplanet.ingest.fetch_lightcurve",
        {"tic_id": tic_id, "sector": sector}
    )
    
    time = np.array(lc.time)
    flux = np.array(lc.flux)
    flux_err = np.array(lc.flux_err)
    
    baseline = np.median(time)
    
    # Generate injections
    injections = generate_injection_grid(n_realizations=1)
    np.random.shuffle(injections)
    injections = injections[:n_injections]
    
    results = []
    
    for i, inj in enumerate(injections):
        if (i + 1) % 10 == 0:
            print(f"  Testing {i+1}/{n_injections}...")
        
        # Inject transit
        epoch = baseline + inj["epoch"]
        injected_flux = inject_transit(
            time, flux,
            period=inj["period"],
            epoch=epoch,
            depth=inj["depth"],
            duration=inj["duration"],
            impact_param=inj["impact_param"]
        )
        
        # Run TLS
        try:
            tls = engine.run_tool(
                "exoplanet.search.run_tls",
                {
                    "time": time.tolist(),
                    "flux": injected_flux.tolist(),
                    "flux_err": flux_err.tolist(),
                    "period_min": max(0.5, inj["period"] * 0.5),
                    "period_max": min(50, inj["period"] * 2.0),
                    "sde_threshold": sde_threshold
                }
            )
            
            # Check for recovery
            recovered = False
            measured_period = None
            measured_depth = None
            sde = None
            
            if tls.candidates:
                for cand in tls.candidates:
                    period_err = abs(cand.period - inj["period"]) / inj["period"]
                    if period_err < period_tolerance:
                        recovered = True
                        measured_period = cand.period
                        measured_depth = cand.depth
                        sde = cand.sde
                        break
            
            results.append({
                "injected_period": inj["period"],
                "injected_depth_ppm": inj["depth"] * 1e6,
                "recovered": recovered,
                "measured_period": measured_period,
                "measured_depth_ppm": measured_depth * 1e6 if measured_depth else None,
                "sde": sde
            })
            
        except Exception as e:
            results.append({
                "injected_period": inj["period"],
                "injected_depth_ppm": inj["depth"] * 1e6,
                "recovered": False,
                "error": str(e)
            })
    
    # Calculate statistics
    n_recovered = sum(1 for r in results if r["recovered"])
    recovery_rate = n_recovered / len(results)
    
    print(f"\nRecovery rate: {n_recovered}/{len(results)} ({recovery_rate*100:.1f}%)")
    
    return {
        "tic_id": tic_id,
        "sector": sector,
        "n_injections": len(results),
        "n_recovered": n_recovered,
        "recovery_rate": recovery_rate,
        "results": results
    }


def generate_sensitivity_map(
    results: List[dict],
    period_bins: int = 10,
    depth_bins: int = 10
) -> np.ndarray:
    """
    Generate a 2D sensitivity map from injection-recovery results.
    
    Args:
        results: List of injection-recovery results
        period_bins: Number of period bins
        depth_bins: Number of depth bins
        
    Returns:
        2D array of recovery fractions
    """
    periods = np.array([r["injected_period"] for r in results])
    depths = np.array([r["injected_depth_ppm"] for r in results])
    recovered = np.array([r["recovered"] for r in results])
    
    # Create bins in log space
    period_edges = np.logspace(np.log10(periods.min()), np.log10(periods.max()), period_bins + 1)
    depth_edges = np.logspace(np.log10(depths.min()), np.log10(depths.max()), depth_bins + 1)
    
    # Calculate recovery fraction in each bin
    sensitivity = np.zeros((depth_bins, period_bins))
    
    for i in range(depth_bins):
        for j in range(period_bins):
            mask = (
                (periods >= period_edges[j]) & (periods < period_edges[j+1]) &
                (depths >= depth_edges[i]) & (depths < depth_edges[i+1])
            )
            if np.sum(mask) > 0:
                sensitivity[i, j] = np.mean(recovered[mask])
    
    return sensitivity, period_edges, depth_edges


if __name__ == "__main__":
    # Example: Run on a quiet star
    # You'd want to pick a star with low variability for clean results
    result = run_injection_recovery(
        tic_id=261136679,  # TOI-175 host - relatively quiet
        sector=1,
        n_injections=50
    )
    
    print("\nSample results:")
    for r in result["results"][:5]:
        print(f"  P={r['injected_period']:.2f}d, depth={r['injected_depth_ppm']:.0f}ppm: "
              f"{'✓' if r['recovered'] else '✗'}")

