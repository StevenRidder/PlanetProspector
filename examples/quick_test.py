#!/usr/bin/env python3
"""
Quick Test - Verify we can detect TOI-700 d

This is a simplified script that tests the core functionality
without the full workflow engine wrapper.
"""

import sys

def main():
    print("=" * 60)
    print("🌍 PlanetProspector - Quick Test")
    print("=" * 60)
    print()
    print("Target: TOI-700 d (TIC 150428135)")
    print("Known: Period = 37.42 days, Depth = ~700 ppm")
    print()
    
    # Step 1: Import libraries
    print("[1/4] Importing libraries...")
    try:
        import lightkurve as lk
        from transitleastsquares import transitleastsquares
        import numpy as np
        print("      ✓ Libraries loaded")
    except ImportError as e:
        print(f"      ✗ Import error: {e}")
        print("\nTip: pip install lightkurve transitleastsquares")
        return 1
    
    print()
    
    # Step 2: Fetch light curve
    print("[2/4] Fetching TESS light curve from MAST...")
    print("      (This may take 1-2 minutes on first run)")
    
    try:
        # Search for TOI-700
        search = lk.search_lightcurve('TIC 150428135', mission='TESS')
        print(f"      Found {len(search)} light curve products")
        
        # Download first few sectors (enough to catch multiple transits)
        # TOI-700 was observed in sectors 1-13
        lc_collection = search[:5].download_all()  # First 5 to save time
        
        # Stitch together
        lc = lc_collection.stitch()
        lc = lc.remove_nans().normalize().flatten(window_length=901)
        
        print(f"      ✓ Downloaded {len(lc.time)} data points")
        print(f"      Time span: {lc.time[-1].value - lc.time[0].value:.1f} days")
    except Exception as e:
        print(f"      ✗ Error: {e}")
        return 1
    
    print()
    
    # Step 3: Run TLS search
    print("[3/4] Running Transit Least Squares search...")
    print("      Searching periods 25-50 days (targeting TOI-700 d at 37.4d)")
    
    try:
        # Convert to numpy arrays
        time = lc.time.value
        flux = lc.flux.value
        
        # Run TLS
        model = transitleastsquares(time, flux)
        results = model.power(
            period_min=25.0,
            period_max=50.0,
            oversampling_factor=2,
            duration_grid_step=1.1,
            n_transits_min=2
        )
        
        print(f"      ✓ Search complete")
        print(f"      Best period: {results.period:.4f} days")
        print(f"      SDE: {results.SDE:.1f}")
        print(f"      Depth: {(1 - results.depth) * 1e6:.0f} ppm")
        
    except Exception as e:
        print(f"      ✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    print()
    
    # Step 4: Evaluate results
    print("[4/4] Results")
    print("-" * 40)
    
    known_period = 37.42
    period_error = abs(results.period - known_period) / known_period * 100
    
    print()
    if results.SDE >= 5.0:
        print("🎉 TRANSIT SIGNAL DETECTED!")
        print()
        print(f"   Measured Period:  {results.period:.4f} days")
        print(f"   Known Period:     {known_period:.4f} days")
        print(f"   Period Error:     {period_error:.2f}%")
        print()
        print(f"   Transit Depth:    {(1 - results.depth) * 1e6:.0f} ppm")
        print(f"   Transit Duration: {results.duration * 24:.2f} hours")
        print(f"   Detection (SDE):  {results.SDE:.1f}")
        print()
        
        if period_error < 1.0:
            print("✅ SUCCESS! Period matches TOI-700 d within 1%!")
            print()
            print("   The pipeline successfully detected an Earth-sized")
            print("   planet in the habitable zone.")
            print()
            print("   Phase 1 milestone: ✓ Code can be trusted")
        else:
            print(f"⚠️  Period is off by {period_error:.1f}%")
            print("   This might be TOI-700 b or c, or a period alias.")
            print("   Try adjusting search parameters.")
    else:
        print("❌ No significant signal detected")
        print(f"   Best SDE: {results.SDE:.1f} (need ≥ 5.0)")
        print()
        print("   Possible causes:")
        print("   - Need more sectors of data")
        print("   - Detrending removed the signal")
        print("   - Try lowering SDE threshold")
    
    print()
    print("=" * 60)
    print("Quick test complete!")
    print()
    print("Next steps:")
    print("  1. Run on more known planets (benchmarking)")
    print("  2. Try FFI data with eleanor")
    print("  3. Hunt for undiscovered planets")
    print("=" * 60)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

