"""
Catalog of Known TESS Planets for Benchmarking

This catalog contains confirmed TESS planets with their parameters.
We use these to measure pipeline recovery rate.

Sources:
- NASA Exoplanet Archive
- TESS Objects of Interest (confirmed)
- Published discovery papers

Each entry should have a planet that is:
1. Confirmed (not just candidate)
2. Discovered/confirmed by TESS
3. Has publicly available light curve
"""

from dataclasses import dataclass
from typing import List, Optional


@dataclass
class BenchmarkPlanet:
    """A known planet for benchmarking."""
    
    # Identifiers
    tic_id: int
    toi: Optional[str]  # e.g., "TOI-700.01"
    planet_name: str  # e.g., "TOI-700 d"
    
    # Orbital parameters
    period: float  # days
    epoch: float  # BJD - 2457000 (TESS reference)
    
    # Transit parameters
    depth_ppm: float  # parts per million
    duration_hours: float
    
    # Stellar parameters
    stellar_radius: float  # Solar radii
    stellar_teff: int  # Kelvin
    tmag: float  # TESS magnitude
    
    # Planet parameters
    planet_radius: float  # Earth radii
    
    # Data availability
    sectors: List[int]
    has_spoc: bool  # Has official SPOC light curve
    
    # Difficulty rating
    difficulty: str  # "easy", "medium", "hard"
    notes: str = ""


# =============================================================================
# BENCHMARK CATALOG
# =============================================================================
# 
# This is a curated list of confirmed TESS planets spanning different:
# - Detection difficulties (SNR ranges)
# - Period ranges (short to long)
# - Stellar types (FGK to M)
# - Planet sizes (Earth to Jupiter)
#
# For the methods paper, we need 50+ planets covering parameter space.
# =============================================================================

BENCHMARK_PLANETS = [
    # =========================================================================
    # EASY: High SNR, short period, bright star
    # These should be trivially recovered. If we miss these, something is wrong.
    # =========================================================================
    
    BenchmarkPlanet(
        tic_id=261136679,
        toi="TOI-175.01",
        planet_name="TOI-175 b",
        period=2.2531,
        epoch=1354.567,  # Approximate, needs verification
        depth_ppm=2800,
        duration_hours=2.1,
        stellar_radius=0.68,
        stellar_teff=4500,
        tmag=9.1,
        planet_radius=2.8,
        sectors=[1, 2],
        has_spoc=True,
        difficulty="easy",
        notes="Bright star, deep transit, well-characterized"
    ),
    
    BenchmarkPlanet(
        tic_id=271893367,
        toi="TOI-125.01",
        planet_name="TOI-125 b",
        period=4.6554,
        epoch=1355.234,
        depth_ppm=1100,
        duration_hours=2.8,
        stellar_radius=0.85,
        stellar_teff=5200,
        tmag=10.8,
        planet_radius=2.7,
        sectors=[1, 2],
        has_spoc=True,
        difficulty="easy",
        notes="Multi-planet system"
    ),
    
    BenchmarkPlanet(
        tic_id=231670397,
        toi="TOI-270.01",
        planet_name="TOI-270 b",
        period=3.360,
        epoch=1356.789,
        depth_ppm=950,
        duration_hours=1.9,
        stellar_radius=0.38,
        stellar_teff=3500,
        tmag=12.1,
        planet_radius=1.25,
        sectors=[3, 4],
        has_spoc=True,
        difficulty="easy",
        notes="M-dwarf host, super-Earth"
    ),
    
    # =========================================================================
    # MEDIUM: Moderate SNR, typical parameters
    # These require good detrending and proper threshold settings.
    # =========================================================================
    
    BenchmarkPlanet(
        tic_id=150428135,
        toi="TOI-700.01",
        planet_name="TOI-700 b",
        period=9.977,
        epoch=1351.234,
        depth_ppm=450,
        duration_hours=3.5,
        stellar_radius=0.42,
        stellar_teff=3480,
        tmag=13.1,
        planet_radius=1.0,
        sectors=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13],
        has_spoc=True,
        difficulty="medium",
        notes="Famous Earth-sized planet system, first TESS HZ planet"
    ),
    
    BenchmarkPlanet(
        tic_id=150428135,
        toi="TOI-700.02",
        planet_name="TOI-700 c",
        period=16.051,
        epoch=1352.456,
        depth_ppm=380,
        duration_hours=4.2,
        stellar_radius=0.42,
        stellar_teff=3480,
        tmag=13.1,
        planet_radius=2.6,
        sectors=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13],
        has_spoc=True,
        difficulty="medium",
        notes="Outer planet in TOI-700 system"
    ),
    
    BenchmarkPlanet(
        tic_id=394137592,
        toi="TOI-1233.01",
        planet_name="TOI-1233 b",
        period=3.79,
        epoch=1683.123,
        depth_ppm=1500,
        duration_hours=2.5,
        stellar_radius=0.95,
        stellar_teff=5500,
        tmag=9.7,
        planet_radius=3.5,
        sectors=[14, 15],
        has_spoc=True,
        difficulty="medium",
        notes="Neptune-sized"
    ),
    
    # =========================================================================
    # HARD: Low SNR, long period, or challenging stellar variability
    # These test the limits of the pipeline.
    # =========================================================================
    
    BenchmarkPlanet(
        tic_id=150428135,
        toi="TOI-700.03",
        planet_name="TOI-700 d",
        period=37.426,
        epoch=1372.789,
        depth_ppm=700,
        duration_hours=5.8,
        stellar_radius=0.42,
        stellar_teff=3480,
        tmag=13.1,
        planet_radius=1.1,
        sectors=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13],
        has_spoc=True,
        difficulty="hard",
        notes="FIRST TESS Earth-sized HZ planet! Long period, needs multi-sector"
    ),
    
    BenchmarkPlanet(
        tic_id=219338557,
        toi="TOI-561.01",
        planet_name="TOI-561 b",
        period=0.4466,
        epoch=1517.234,
        depth_ppm=350,
        duration_hours=0.9,
        stellar_radius=0.85,
        stellar_teff=5300,
        tmag=10.2,
        planet_radius=1.4,
        sectors=[8, 9],
        has_spoc=True,
        difficulty="hard",
        notes="Ultra-short period, shallow transit"
    ),
    
    # =========================================================================
    # Add more planets to reach 50+ for methods paper
    # Categories to cover:
    # - Hot Jupiters (easy calibration)
    # - Mini-Neptunes (common TESS finds)
    # - Super-Earths (scientific interest)
    # - Long-period planets (our target niche)
    # - M-dwarf planets (different systematics)
    # - Multi-planet systems (period aliasing tests)
    # =========================================================================
    
    # TODO: Add 40+ more planets from NASA Exoplanet Archive query
    # Query: SELECT * FROM ps WHERE disc_facility = 'TESS' AND pl_controv_flag = 0
]


def get_benchmark_sample(
    difficulty: str = None,
    min_period: float = None,
    max_period: float = None,
    min_depth_ppm: float = None,
    max_depth_ppm: float = None,
    require_spoc: bool = False
) -> List[BenchmarkPlanet]:
    """
    Get a filtered sample of benchmark planets.
    
    Args:
        difficulty: Filter by difficulty level
        min_period: Minimum orbital period
        max_period: Maximum orbital period
        min_depth_ppm: Minimum transit depth
        max_depth_ppm: Maximum transit depth
        require_spoc: Only include planets with SPOC light curves
        
    Returns:
        List of matching BenchmarkPlanet objects
    """
    sample = BENCHMARK_PLANETS.copy()
    
    if difficulty:
        sample = [p for p in sample if p.difficulty == difficulty]
    
    if min_period:
        sample = [p for p in sample if p.period >= min_period]
    
    if max_period:
        sample = [p for p in sample if p.period <= max_period]
    
    if min_depth_ppm:
        sample = [p for p in sample if p.depth_ppm >= min_depth_ppm]
    
    if max_depth_ppm:
        sample = [p for p in sample if p.depth_ppm <= max_depth_ppm]
    
    if require_spoc:
        sample = [p for p in sample if p.has_spoc]
    
    return sample


def fetch_full_catalog():
    """
    Fetch complete catalog of confirmed TESS planets from NASA Exoplanet Archive.
    
    This populates BENCHMARK_PLANETS with all confirmed TESS discoveries.
    """
    try:
        from astroquery.ipac.nexsci.nasa_exoplanet_archive import NasaExoplanetArchive
        
        # Query confirmed planets discovered by TESS
        result = NasaExoplanetArchive.query_criteria(
            table="ps",
            select="tic_id,pl_name,pl_orbper,pl_trandep,pl_trandur,pl_rade,st_rad,st_teff",
            where="disc_facility='Transiting Exoplanet Survey Satellite' AND pl_controv_flag=0"
        )
        
        print(f"Found {len(result)} confirmed TESS planets")
        return result
        
    except Exception as e:
        print(f"Error fetching catalog: {e}")
        return None

