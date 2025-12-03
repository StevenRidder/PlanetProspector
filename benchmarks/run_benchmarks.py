#!/usr/bin/env python3
"""
Run Recovery Benchmark

Tests the pipeline against known TESS planets to measure:
1. Recovery rate (what fraction do we detect?)
2. Parameter accuracy (how close are our measurements?)
3. False negative analysis (why did we miss certain planets?)

This is the core benchmark for the methods paper.
"""

import sys
from pathlib import Path
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import json
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from known_planets import BENCHMARK_PLANETS, BenchmarkPlanet


@dataclass
class RecoveryResult:
    """Result of attempting to recover a known planet."""
    
    planet: BenchmarkPlanet
    detected: bool
    
    # If detected, measured parameters
    measured_period: Optional[float] = None
    measured_depth_ppm: Optional[float] = None
    measured_duration: Optional[float] = None
    sde: Optional[float] = None
    snr: Optional[float] = None
    
    # Parameter accuracy
    period_error_pct: Optional[float] = None
    depth_error_pct: Optional[float] = None
    
    # Diagnostic info
    n_data_points: int = 0
    search_time_seconds: float = 0.0
    error_message: Optional[str] = None


def run_recovery_benchmark(
    planets: List[BenchmarkPlanet] = None,
    sde_threshold: float = 7.0,
    period_tolerance: float = 0.01,  # 1% period match tolerance
    output_dir: Path = None
) -> Dict[str, Any]:
    """
    Run the full recovery benchmark.
    
    Args:
        planets: List of planets to test (default: all BENCHMARK_PLANETS)
        sde_threshold: Detection threshold
        period_tolerance: Fractional tolerance for period matching
        output_dir: Directory to save results
        
    Returns:
        Dictionary with benchmark results and statistics
    """
    from engine import get_registry, get_engine
    from tools import register_all_tools
    
    # Setup
    if planets is None:
        planets = BENCHMARK_PLANETS
    
    if output_dir is None:
        output_dir = Path(__file__).parent / "results"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Initialize engine
    registry = get_registry()
    register_all_tools(registry)
    engine = get_engine()
    
    print("=" * 70)
    print("PLANETPROSPECTOR RECOVERY BENCHMARK")
    print("=" * 70)
    print(f"Testing {len(planets)} known planets")
    print(f"SDE threshold: {sde_threshold}")
    print(f"Period tolerance: {period_tolerance * 100:.1f}%")
    print()
    
    results = []
    
    for i, planet in enumerate(planets):
        print(f"[{i+1}/{len(planets)}] {planet.planet_name} (TIC {planet.tic_id})")
        print(f"         Known: P={planet.period:.4f}d, depth={planet.depth_ppm:.0f}ppm")
        
        result = test_single_planet(engine, planet, sde_threshold, period_tolerance)
        results.append(result)
        
        if result.detected:
            print(f"         ✓ DETECTED: P={result.measured_period:.4f}d "
                  f"(err={result.period_error_pct:.2f}%), SDE={result.sde:.1f}")
        else:
            print(f"         ✗ NOT DETECTED: {result.error_message}")
        print()
    
    # Calculate statistics
    stats = calculate_statistics(results)
    
    # Print summary
    print_summary(stats)
    
    # Save results
    save_results(results, stats, output_dir)
    
    return {
        "results": results,
        "statistics": stats
    }


def test_single_planet(
    engine,
    planet: BenchmarkPlanet,
    sde_threshold: float,
    period_tolerance: float
) -> RecoveryResult:
    """Test recovery of a single planet."""
    
    try:
        # Step 1: Fetch light curve
        lc = engine.run_tool(
            "exoplanet.ingest.fetch_lightcurve",
            {
                "tic_id": planet.tic_id,
                "sector": planet.sectors[0] if len(planet.sectors) == 1 else None
            }
        )
        
        # Step 2: Run TLS search
        # Search around known period (±50%) to ensure we're testing detection, not grid
        period_min = max(0.5, planet.period * 0.5)
        period_max = min(100, planet.period * 1.5)
        
        tls = engine.run_tool(
            "exoplanet.search.run_tls",
            {
                "time": lc.time,
                "flux": lc.flux,
                "flux_err": lc.flux_err,
                "period_min": period_min,
                "period_max": period_max,
                "sde_threshold": sde_threshold
            }
        )
        
        # Step 3: Check if we found the planet
        if not tls.candidates:
            return RecoveryResult(
                planet=planet,
                detected=False,
                n_data_points=len(lc.time),
                search_time_seconds=tls.search_time_seconds,
                error_message=f"No signal above SDE={sde_threshold}"
            )
        
        # Find best matching candidate
        best_match = None
        best_period_error = float('inf')
        
        for candidate in tls.candidates:
            period_error = abs(candidate.period - planet.period) / planet.period
            if period_error < best_period_error:
                best_period_error = period_error
                best_match = candidate
        
        # Check if it matches within tolerance
        if best_period_error > period_tolerance:
            return RecoveryResult(
                planet=planet,
                detected=False,
                measured_period=best_match.period if best_match else None,
                n_data_points=len(lc.time),
                search_time_seconds=tls.search_time_seconds,
                error_message=f"Best period {best_match.period:.4f}d doesn't match "
                             f"known {planet.period:.4f}d (error={best_period_error*100:.1f}%)"
            )
        
        # Success!
        depth_error = abs(best_match.depth_ppm - planet.depth_ppm) / planet.depth_ppm
        
        return RecoveryResult(
            planet=planet,
            detected=True,
            measured_period=best_match.period,
            measured_depth_ppm=best_match.depth_ppm,
            measured_duration=best_match.duration,
            sde=best_match.sde,
            snr=best_match.snr,
            period_error_pct=best_period_error * 100,
            depth_error_pct=depth_error * 100,
            n_data_points=len(lc.time),
            search_time_seconds=tls.search_time_seconds
        )
        
    except Exception as e:
        return RecoveryResult(
            planet=planet,
            detected=False,
            error_message=str(e)
        )


def calculate_statistics(results: List[RecoveryResult]) -> Dict[str, Any]:
    """Calculate benchmark statistics."""
    
    total = len(results)
    detected = sum(1 for r in results if r.detected)
    
    # By difficulty
    by_difficulty = {}
    for diff in ["easy", "medium", "hard"]:
        subset = [r for r in results if r.planet.difficulty == diff]
        if subset:
            by_difficulty[diff] = {
                "total": len(subset),
                "detected": sum(1 for r in subset if r.detected),
                "rate": sum(1 for r in subset if r.detected) / len(subset)
            }
    
    # By period range
    by_period = {
        "short (<5d)": {"total": 0, "detected": 0},
        "medium (5-20d)": {"total": 0, "detected": 0},
        "long (>20d)": {"total": 0, "detected": 0}
    }
    for r in results:
        if r.planet.period < 5:
            key = "short (<5d)"
        elif r.planet.period < 20:
            key = "medium (5-20d)"
        else:
            key = "long (>20d)"
        by_period[key]["total"] += 1
        if r.detected:
            by_period[key]["detected"] += 1
    
    for key in by_period:
        if by_period[key]["total"] > 0:
            by_period[key]["rate"] = by_period[key]["detected"] / by_period[key]["total"]
    
    # By depth range
    by_depth = {
        "deep (>1000ppm)": {"total": 0, "detected": 0},
        "medium (500-1000ppm)": {"total": 0, "detected": 0},
        "shallow (<500ppm)": {"total": 0, "detected": 0}
    }
    for r in results:
        if r.planet.depth_ppm > 1000:
            key = "deep (>1000ppm)"
        elif r.planet.depth_ppm > 500:
            key = "medium (500-1000ppm)"
        else:
            key = "shallow (<500ppm)"
        by_depth[key]["total"] += 1
        if r.detected:
            by_depth[key]["detected"] += 1
    
    for key in by_depth:
        if by_depth[key]["total"] > 0:
            by_depth[key]["rate"] = by_depth[key]["detected"] / by_depth[key]["total"]
    
    # Parameter accuracy for detected planets
    detected_results = [r for r in results if r.detected]
    if detected_results:
        avg_period_error = sum(r.period_error_pct for r in detected_results) / len(detected_results)
        avg_depth_error = sum(r.depth_error_pct for r in detected_results) / len(detected_results)
    else:
        avg_period_error = None
        avg_depth_error = None
    
    return {
        "overall": {
            "total": total,
            "detected": detected,
            "recovery_rate": detected / total if total > 0 else 0
        },
        "by_difficulty": by_difficulty,
        "by_period": by_period,
        "by_depth": by_depth,
        "parameter_accuracy": {
            "avg_period_error_pct": avg_period_error,
            "avg_depth_error_pct": avg_depth_error
        }
    }


def print_summary(stats: Dict[str, Any]):
    """Print benchmark summary."""
    
    print()
    print("=" * 70)
    print("BENCHMARK SUMMARY")
    print("=" * 70)
    print()
    
    overall = stats["overall"]
    print(f"Overall Recovery Rate: {overall['detected']}/{overall['total']} "
          f"({overall['recovery_rate']*100:.1f}%)")
    print()
    
    print("By Difficulty:")
    for diff, data in stats["by_difficulty"].items():
        print(f"  {diff:10s}: {data['detected']}/{data['total']} ({data['rate']*100:.1f}%)")
    print()
    
    print("By Period:")
    for period, data in stats["by_period"].items():
        if data["total"] > 0:
            print(f"  {period:20s}: {data['detected']}/{data['total']} ({data['rate']*100:.1f}%)")
    print()
    
    print("By Depth:")
    for depth, data in stats["by_depth"].items():
        if data["total"] > 0:
            print(f"  {depth:20s}: {data['detected']}/{data['total']} ({data['rate']*100:.1f}%)")
    print()
    
    acc = stats["parameter_accuracy"]
    if acc["avg_period_error_pct"] is not None:
        print(f"Average Period Error: {acc['avg_period_error_pct']:.3f}%")
        print(f"Average Depth Error:  {acc['avg_depth_error_pct']:.1f}%")
    
    print()
    print("=" * 70)


def save_results(results: List[RecoveryResult], stats: Dict[str, Any], output_dir: Path):
    """Save benchmark results to files."""
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Save summary stats as JSON
    stats_file = output_dir / f"benchmark_stats_{timestamp}.json"
    with open(stats_file, "w") as f:
        json.dump(stats, f, indent=2)
    print(f"Stats saved to: {stats_file}")
    
    # Save detailed results as JSON
    results_data = []
    for r in results:
        results_data.append({
            "planet_name": r.planet.planet_name,
            "tic_id": r.planet.tic_id,
            "known_period": r.planet.period,
            "known_depth_ppm": r.planet.depth_ppm,
            "difficulty": r.planet.difficulty,
            "detected": r.detected,
            "measured_period": r.measured_period,
            "measured_depth_ppm": r.measured_depth_ppm,
            "sde": r.sde,
            "period_error_pct": r.period_error_pct,
            "depth_error_pct": r.depth_error_pct,
            "error_message": r.error_message
        })
    
    results_file = output_dir / f"benchmark_results_{timestamp}.json"
    with open(results_file, "w") as f:
        json.dump(results_data, f, indent=2)
    print(f"Results saved to: {results_file}")


if __name__ == "__main__":
    run_recovery_benchmark()

