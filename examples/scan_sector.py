#!/usr/bin/env python3
"""
Scan Sector - Process an entire TESS sector

This script demonstrates how to scan multiple targets in a sector
looking for new transit signals. This is the basic pattern for
systematic planet hunting.

Usage:
    python scan_sector.py --sector 1 --mag-min 10 --mag-max 12 --limit 100
"""

import argparse
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


def setup_engine():
    """Initialize the workflow engine."""
    from engine import get_registry, get_engine
    from tools import register_all_tools
    
    registry = get_registry()
    register_all_tools(registry)
    return get_engine()


def main():
    parser = argparse.ArgumentParser(description="Scan TESS sector for planets")
    parser.add_argument("--sector", type=int, required=True, help="TESS sector number")
    parser.add_argument("--mag-min", type=float, default=10, help="Minimum magnitude")
    parser.add_argument("--mag-max", type=float, default=14, help="Maximum magnitude")
    parser.add_argument("--limit", type=int, default=10, help="Max targets to process")
    parser.add_argument("--period-min", type=float, default=0.5, help="Min period (days)")
    parser.add_argument("--period-max", type=float, default=15, help="Max period (days)")
    parser.add_argument("--sde-threshold", type=float, default=7.0, help="Detection threshold")
    parser.add_argument("--use-ffi", action="store_true", help="Use FFI extraction")
    
    args = parser.parse_args()
    
    print(f"🔭 Scanning TESS Sector {args.sector}")
    print(f"   Magnitude range: {args.mag_min} - {args.mag_max}")
    print(f"   Period range: {args.period_min} - {args.period_max} days")
    print(f"   Max targets: {args.limit}")
    print()
    
    engine = setup_engine()
    
    # For demo, we'll use a fixed sky position
    # In production, you'd get sector coordinates from TESS pointing info
    # Sector 1 is near RA=352, Dec=-30
    demo_ra = 352.0
    demo_dec = -30.0
    
    print(f"Searching for targets near RA={demo_ra}, Dec={demo_dec}...")
    
    try:
        search_result = engine.run_tool(
            "exoplanet.ingest.search_targets",
            {
                "ra": demo_ra,
                "dec": demo_dec,
                "radius": 5.0,
                "mag_min": args.mag_min,
                "mag_max": args.mag_max,
                "limit": args.limit
            }
        )
        print(f"Found {search_result.total_found} targets")
    except Exception as e:
        print(f"Error searching targets: {e}")
        return 1
    
    if not search_result.targets:
        print("No targets found in this region")
        return 0
    
    candidates_found = []
    
    for i, target in enumerate(search_result.targets):
        print(f"\n[{i+1}/{len(search_result.targets)}] TIC {target.tic_id} (Tmag={target.tmag:.1f})")
        
        try:
            # Fetch light curve
            if args.use_ffi:
                lc = engine.run_tool(
                    "exoplanet.ingest.fetch_ffi_lightcurve",
                    {"tic_id": target.tic_id, "sector": args.sector}
                )
            else:
                lc = engine.run_tool(
                    "exoplanet.ingest.fetch_lightcurve",
                    {"tic_id": target.tic_id, "sector": args.sector}
                )
            
            print(f"         {len(lc.time)} points")
            
            # Run TLS
            tls = engine.run_tool(
                "exoplanet.search.run_tls",
                {
                    "time": lc.time,
                    "flux": lc.flux,
                    "period_min": args.period_min,
                    "period_max": args.period_max,
                    "sde_threshold": args.sde_threshold
                }
            )
            
            if tls.candidates:
                c = tls.candidates[0]
                print(f"         ⭐ CANDIDATE! P={c.period:.3f}d, depth={c.depth_ppm:.0f}ppm, SDE={c.sde:.1f}")
                candidates_found.append({
                    "tic_id": target.tic_id,
                    "tmag": target.tmag,
                    "period": c.period,
                    "depth_ppm": c.depth_ppm,
                    "sde": c.sde
                })
            else:
                print(f"         No signal above SDE={args.sde_threshold}")
                
        except Exception as e:
            print(f"         Error: {e}")
            continue
    
    # Summary
    print("\n" + "=" * 60)
    print("SCAN COMPLETE")
    print("=" * 60)
    print(f"Targets processed: {len(search_result.targets)}")
    print(f"Candidates found:  {len(candidates_found)}")
    
    if candidates_found:
        print("\nTop candidates:")
        for c in sorted(candidates_found, key=lambda x: -x["sde"]):
            print(f"  TIC {c['tic_id']}: P={c['period']:.3f}d, {c['depth_ppm']:.0f}ppm, SDE={c['sde']:.1f}")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

