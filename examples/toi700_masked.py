#!/usr/bin/env python3
"""
TOI-700 Multi-Planet Detection with Transit Masking

Properly removes detected transits by masking them before searching for the next planet.
"""

import sys
import numpy as np

def mask_transits(time, flux, period, t0, duration):
    """Mask out transit windows from the light curve."""
    phase = ((time - t0) % period) / period
    # Mask the transit (phase near 0 or 1)
    phase_width = (duration / period) * 1.5  # Generous mask
    mask = (phase > phase_width) & (phase < (1 - phase_width))
    return mask

def main():
    print("=" * 60)
    print("🌍 TOI-700 System - Multi-Planet Detection")
    print("=" * 60)
    print()
    
    import lightkurve as lk
    from transitleastsquares import transitleastsquares
    
    # Known planets for comparison
    KNOWN_PLANETS = {
        'b': {'period': 9.977, 'depth_ppm': 450},
        'c': {'period': 16.051, 'depth_ppm': 800},
        'd': {'period': 37.426, 'depth_ppm': 700},
    }
    
    print("Target: TOI-700 (TIC 150428135)")
    print("Known planets:")
    for name, info in KNOWN_PLANETS.items():
        print(f"  {name}: P = {info['period']:.3f} d, depth = {info['depth_ppm']} ppm")
    print()
    
    # Fetch data
    print("[1/5] Fetching TESS light curve...")
    search = lk.search_lightcurve('TIC 150428135', mission='TESS')
    lc_collection = search[:10].download_all()  # More sectors for long periods
    lc = lc_collection.stitch()
    lc = lc.remove_nans().normalize().flatten(window_length=901)
    
    time = lc.time.value
    flux = lc.flux.value
    print(f"      {len(time)} data points, {time[-1] - time[0]:.0f} day baseline")
    print()
    
    # Track which points are valid (not masked)
    valid = np.ones(len(time), dtype=bool)
    detected = []
    
    for iteration in range(3):
        print(f"[{iteration+2}/5] Searching for planet #{iteration + 1}...")
        
        # Get current valid data
        t_search = time[valid]
        f_search = flux[valid]
        
        if len(t_search) < 1000:
            print("      Not enough data points remaining")
            break
        
        # Run TLS
        model = transitleastsquares(t_search, f_search)
        results = model.power(
            period_min=5.0,
            period_max=50.0,
            oversampling_factor=2,
            n_transits_min=2
        )
        
        if results.SDE < 5.0:
            print(f"      No more signals (SDE = {results.SDE:.1f})")
            break
        
        # Match to known planet
        best_match = None
        best_error = float('inf')
        for name, info in KNOWN_PLANETS.items():
            error = abs(results.period - info['period']) / info['period']
            if error < best_error:
                best_error = error
                best_match = name
        
        match_str = f"TOI-700 {best_match}" if best_error < 0.1 else "unknown"
        status = "✓" if best_error < 0.05 else "~" if best_error < 0.1 else "?"
        
        print(f"      {status} P = {results.period:.3f} d, SDE = {results.SDE:.1f}, depth = {(1-results.depth)*1e6:.0f} ppm")
        print(f"        → Matches {match_str} (error = {best_error*100:.1f}%)")
        
        detected.append({
            'period': results.period,
            'epoch': results.T0,
            'duration': results.duration,
            'depth_ppm': (1 - results.depth) * 1e6,
            'sde': results.SDE,
            'match': best_match if best_error < 0.1 else None
        })
        
        # Mask out the detected transits for next iteration
        transit_mask = mask_transits(time, flux, results.period, results.T0, results.duration)
        valid = valid & transit_mask
        print(f"        Masked {np.sum(~transit_mask)} points, {np.sum(valid)} remaining")
        print()
    
    # Summary
    print("[5/5] Summary")
    print("-" * 40)
    
    recovered = set()
    for i, det in enumerate(detected):
        match_str = f"= TOI-700 {det['match']}" if det['match'] else ""
        print(f"  #{i+1}: P = {det['period']:.3f} d, depth = {det['depth_ppm']:.0f} ppm, SDE = {det['sde']:.1f} {match_str}")
        if det['match']:
            recovered.add(det['match'])
    
    print()
    print(f"Recovery: {len(recovered)}/3 planets")
    print(f"Recovered: {', '.join(f'TOI-700 {p}' for p in sorted(recovered)) if recovered else 'none'}")
    
    missing = set(KNOWN_PLANETS.keys()) - recovered
    if missing:
        print(f"Missing: {', '.join(f'TOI-700 {p}' for p in sorted(missing))}")
    
    print()
    if len(recovered) >= 2:
        print("✅ Phase 1 PASSED: Pipeline detects known planets!")
    elif len(recovered) == 1:
        print("⚠️  Partial success: detected 1 planet, need parameter tuning for others")
    else:
        print("❌ No planets matched - check data or parameters")
    
    print("=" * 60)
    return 0

if __name__ == "__main__":
    sys.exit(main())

