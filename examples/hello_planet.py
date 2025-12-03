#!/usr/bin/env python3
"""
Hello Planet! - Proof of Concept

This script demonstrates the PlanetProspector pipeline by re-detecting
a known transiting planet. If we can find a planet that's already confirmed,
we know our pipeline works.

Target: TOI-700 d
- One of the first Earth-sized planets in a habitable zone discovered by TESS
- Period: 37.42 days
- Depth: ~700 ppm
- TIC ID: 150428135

Run this to verify your installation works!
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


def setup_engine():
    """Initialize the workflow engine with all tools."""
    from engine import get_registry, get_engine
    from tools import register_all_tools
    
    registry = get_registry()
    register_all_tools(registry)
    
    return get_engine()


def main():
    print("=" * 60)
    print("🌍 PlanetProspector - Hello Planet!")
    print("=" * 60)
    print()
    print("Target: TOI-700 d (TIC 150428135)")
    print("Known planet: Earth-sized, in habitable zone")
    print("Period: ~37.4 days, Depth: ~700 ppm")
    print()
    print("Let's see if we can re-detect it...")
    print()
    
    # Initialize engine
    print("[1/4] Setting up workflow engine...")
    engine = setup_engine()
    print("      ✓ Engine ready with all tools registered")
    print()
    
    # Fetch light curve
    print("[2/4] Fetching TESS light curve from MAST...")
    print("      (This may take a minute on first run)")
    
    try:
        lc_result = engine.run_tool(
            "exoplanet.ingest.fetch_lightcurve",
            {
                "tic_id": 150428135,
                "sector": None,  # Get all sectors
            }
        )
        print(f"      ✓ Downloaded {len(lc_result.time)} data points")
        print(f"      ✓ Sectors: {lc_result.sectors}")
    except Exception as e:
        print(f"      ✗ Error fetching light curve: {e}")
        print()
        print("Tip: Make sure you have internet access and lightkurve installed.")
        print("     Try: pip install lightkurve")
        return 1
    
    print()
    
    # Run TLS search
    print("[3/4] Running Transit Least Squares search...")
    print("      Searching periods 20-50 days...")
    
    try:
        tls_result = engine.run_tool(
            "exoplanet.search.run_tls",
            {
                "time": lc_result.time,
                "flux": lc_result.flux,
                "flux_err": lc_result.flux_err,
                "period_min": 20.0,
                "period_max": 50.0,
                "sde_threshold": 5.0,  # Lower threshold for this known planet
            }
        )
        print(f"      ✓ Search completed in {tls_result.search_time_seconds:.1f} seconds")
    except Exception as e:
        print(f"      ✗ Error running TLS: {e}")
        print()
        print("Tip: Make sure transitleastsquares is installed.")
        print("     Try: pip install transitleastsquares")
        return 1
    
    print()
    
    # Report results
    print("[4/4] Results")
    print("-" * 40)
    
    if tls_result.candidates:
        candidate = tls_result.candidates[0]
        print()
        print("🎉 TRANSIT SIGNAL DETECTED!")
        print()
        print(f"   Period:     {candidate.period:.4f} days")
        print(f"   Depth:      {candidate.depth_ppm:.0f} ppm")
        print(f"   Duration:   {candidate.duration * 24:.2f} hours")
        print(f"   SDE:        {candidate.sde:.1f}")
        print(f"   Transits:   {candidate.transit_count}")
        print()
        
        # Compare to known values
        known_period = 37.42
        period_match = abs(candidate.period - known_period) / known_period < 0.01
        
        if period_match:
            print("✅ SUCCESS! Period matches TOI-700 d!")
            print()
            print("   Your pipeline can detect Earth-sized planets")
            print("   in habitable zones. Time to find a new one!")
        else:
            print(f"⚠️  Period doesn't match expected {known_period} days")
            print("   This might be a different signal or TOI-700 b/c")
            print("   Try adjusting the period search range")
    else:
        print()
        print("❌ No significant transit signal found")
        print()
        print("   This could mean:")
        print("   - Need more data (try including more sectors)")
        print("   - Detection threshold too high (try sde_threshold=4)")
        print("   - Planet signal is weak in available data")
    
    print()
    print("=" * 60)
    print("Pipeline verification complete!")
    print()
    print("Next steps:")
    print("  1. Try different targets")
    print("  2. Explore FFI data with eleanor")
    print("  3. Run TRICERATOPS on candidates")
    print("  4. Find your planet! 🚀")
    print("=" * 60)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

