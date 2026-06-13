#!/usr/bin/env python3
"""
TOI-700 Full System Detection

TOI-700 has THREE confirmed planets:
  - TOI-700 b: P = 9.98 days, Rp = 1.0 R⊕
  - TOI-700 c: P = 16.05 days, Rp = 2.6 R⊕  
  - TOI-700 d: P = 37.42 days, Rp = 1.1 R⊕ (habitable zone!)

Let's find all of them.
"""

import sys

def main():
    print("=" * 60)
    print("🌍 TOI-700 System - Full Detection")
    print("=" * 60)
    print()
    
    import lightkurve as lk
    from transitleastsquares import transitleastsquares
    import numpy as np
    
    # Known planets
    KNOWN_PLANETS = {
        'b': {'period': 9.977, 'depth_ppm': 450},
        'c': {'period': 16.051, 'depth_ppm': 800},
        'd': {'period': 37.426, 'depth_ppm': 700},
    }
    
    print("Known planets in TOI-700 system:")
    for name, info in KNOWN_PLANETS.items():
        print(f"  TOI-700 {name}: P = {info['period']:.3f} days, depth = {info['depth_ppm']} ppm")
    print()
    
    # Fetch data
    print("[1/4] Fetching light curve...")
    search = lk.search_lightcurve('TIC 150428135', mission='TESS')
    print(f"      Found {len(search)} products")
    
    # Download more sectors for better coverage
    lc_collection = search[:8].download_all()
    lc = lc_collection.stitch()
    lc = lc.remove_nans().normalize().flatten(window_length=901)
    print(f"      Downloaded {len(lc.time)} points, span = {lc.time[-1].value - lc.time[0].value:.1f} days")
    print()
    
    time = lc.time.value
    flux = lc.flux.value
    
    # Iteratively find planets
    detected = []
    flux_residual = flux.copy()
    
    for iteration in range(3):
        print(f"[{iteration+2}/4] Searching for planet #{iteration + 1}...")
        
        model = transitleastsquares(time, flux_residual)
        results = model.power(
            period_min=8.0,
            period_max=50.0,
            oversampling_factor=2,
            n_transits_min=2
        )
        
        if results.SDE < 5.0:
            print(f"      No more significant signals (SDE = {results.SDE:.1f})")
            break
            
        print(f"      Found: P = {results.period:.3f} days, SDE = {results.SDE:.1f}")
        
        # Match to known planet
        best_match = None
        best_error = float('inf')
        for name, info in KNOWN_PLANETS.items():
            error = abs(results.period - info['period']) / info['period']
            if error < best_error:
                best_error = error
                best_match = name
        
        if best_error < 0.05:  # Within 5%
            print(f"      ✓ Matches TOI-700 {best_match} (error = {best_error*100:.1f}%)")
        else:
            print(f"      ? Closest to TOI-700 {best_match} but error = {best_error*100:.1f}%")
        
        detected.append({
            'period': results.period,
            'depth_ppm': (1 - results.depth) * 1e6,
            'sde': results.SDE,
            'match': best_match if best_error < 0.1 else None
        })
        
        # Subtract this signal
        model_flux = results.model_lightcurve_model
        if len(model_flux) == len(flux_residual):
            flux_residual = flux_residual / model_flux
        print()
    
    # Results
    print("[4/4] Summary")
    print("-" * 40)
    print(f"\nDetected {len(detected)} planet(s):")
    
    recovered = set()
    for i, det in enumerate(detected):
        match_str = f"= TOI-700 {det['match']}" if det['match'] else "(no match)"
        print(f"  #{i+1}: P = {det['period']:.3f} d, depth = {det['depth_ppm']:.0f} ppm, SDE = {det['sde']:.1f} {match_str}")
        if det['match']:
            recovered.add(det['match'])
    
    print()
    print(f"Recovery rate: {len(recovered)}/3 known planets")
    
    if 'd' in recovered:
        print()
        print("✅ SUCCESS! Detected TOI-700 d — Earth-sized planet in habitable zone!")
        print()
        print("   Phase 1 milestone: ✓ Code can be trusted")
    else:
        print()
        print("⚠️  Did not recover TOI-700 d specifically.")
        print("   May need more sectors or adjusted parameters.")
    
    print()
    print("=" * 60)
    return 0

if __name__ == "__main__":
    sys.exit(main())

