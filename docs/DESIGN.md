# PlanetProspector: Exoplanet Discovery Pipeline

## Mission Statement

**Goal:** Discover at least one new exoplanet and submit for official recognition.

This is not an academic exercise—we want our name on a planet.

---

## Table of Contents

1. [Discovery Strategy](#1-discovery-strategy)
2. [Detection Methods](#2-detection-methods)
3. [Pipeline Architecture](#3-pipeline-architecture)
4. [Data Sources](#4-data-sources)
5. [Detection Algorithms](#5-detection-algorithms)
6. [Vetting & Validation](#6-vetting--validation)
7. [ML Strategy](#7-ml-strategy)
8. [Alternative Approaches](#8-alternative-approaches)
9. [Infrastructure & Cost](#9-infrastructure--cost)
10. [Path to Discovery Credit](#10-path-to-discovery-credit)
11. [Tool Taxonomy](#11-tool-taxonomy)
12. [Open Questions](#12-open-questions)

---

## 1. Discovery Strategy

### Core Approach

1. **Transit photometry from TESS** as the primary discovery engine
2. **JWST time-series** for follow-up characterization (not first discovery)
3. **Automated pipeline** that can process millions of light curves
4. **LLM orchestration** for workflow management, not signal processing

### Why Transit?

- Data are public and abundant (TESS has observed most of the sky)
- Signal model is well-understood (periodic dips in brightness)
- Extensive open-source tooling exists
- Clear path from detection → validation → publication

### The Realistic Path

```
Raw TESS Data
    ↓
Light Curve Extraction
    ↓
Detrending (remove systematics)
    ↓
Transit Search (BLS/TLS/CETRA)
    ↓
Automated Vetting (rule-based + ML)
    ↓
Crossmatch (is it already known?)
    ↓
Human Review (the interesting part)
    ↓
Follow-up Observations
    ↓
Publication & Credit
```

---

## 2. Detection Methods

### Transit Photometry (Primary)

When a planet passes in front of its star, the star dims slightly. For Earth-sized planets around Sun-like stars, this is ~0.01% dimming. For hot Jupiters, it can be 1-2%.

**Pros:**
- Well-understood physics
- Abundant public data
- Mature algorithms

**Cons:**
- Geometric bias (only ~10% of systems are aligned to transit)
- Lots of false positives (eclipsing binaries, systematics)

### Other Methods (Future Expansion)

| Method | Data Source | Difficulty | Our Priority |
|--------|-------------|------------|--------------|
| Transit | TESS, Kepler | Medium | **Primary** |
| Radial Velocity | Ground-based spectra | Hard | Future |
| Direct Imaging | JWST coronagraphy | Very Hard | Not planned |
| Microlensing | Survey data | Hard | Not planned |
| Astrometry | Gaia | Medium | Possible |

---

## 3. Pipeline Architecture

### Five-Stage Design

```
┌─────────────────────────────────────────────────────────────────┐
│                     INGEST SERVICE                               │
│  • Fetch light curves from MAST (Lightkurve, eleanor)           │
│  • Store in time-series format (Parquet/HDF5)                   │
│  • Index by TIC ID, sector, magnitude                           │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                   PREPROCESSING SERVICE                          │
│  • Remove spacecraft systematics                                 │
│  • Flatten stellar variability                                   │
│  • Quality flagging                                              │
│  • Output: detrended, normalized light curves                   │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                     SEARCH SERVICE                               │
│  • Run transit detection (TLS/BLS/CETRA)                        │
│  • Sweep period/duration parameter space                        │
│  • Output: candidate list with detection statistics             │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                    VETTING SERVICE                               │
│  • Rule-based checks (odd/even, secondary eclipse, centroid)   │
│  • ML classification (if trained models available)              │
│  • Catalog crossmatch (known planets, known FPs)                │
│  • Output: ranked candidates with confidence scores             │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                   MODELING SERVICE                               │
│  • Fit transit models (batman, exoplanet)                       │
│  • MCMC/nested sampling for posteriors                          │
│  • Estimate planet parameters (radius, period, etc.)            │
└─────────────────────────────────────────────────────────────────┘
```

### Workflow Engine Integration

All operations go through the workflow engine:

```python
# Allowed
result = engine.run_tool("exoplanet.search.run_tls", {
    "tic_id": 123456789,
    "sector": 1,
    "period_min": 0.5,
    "period_max": 20.0
})

# NOT allowed - no direct library calls in HMI/CLI
from transitleastsquares import transitleastsquares  # FORBIDDEN
```

---

## 4. Data Sources

### Primary: TESS (Transiting Exoplanet Survey Satellite)

- **Coverage:** Nearly full sky
- **Cadence:** 2-minute (selected targets) or 30-minute/10-minute (FFI)
- **Access:** MAST archive (free, public)
- **Volume:** ~200,000 light curves per sector, 70+ sectors

**Access Methods:**

| Tool | Use Case | Notes |
|------|----------|-------|
| Lightkurve | Pre-processed light curves | Easy, Kepler heritage |
| eleanor | FFI extraction for any star | More stars, more work |
| TESScut | Custom pixel cutouts | For special cases |
| astroquery | Direct MAST queries | Low-level access |

### Secondary: Kepler/K2

- **Coverage:** Limited fields (Kepler field, K2 campaigns)
- **Cadence:** 30-minute (long) or 1-minute (short)
- **Value:** Longer baselines, more established analysis

### Tertiary: JWST

- **Use:** Follow-up characterization, not discovery
- **Tools:** Eureka! pipeline for time-series reduction

### Catalog Resources

| Catalog | Purpose | URL |
|---------|---------|-----|
| NASA Exoplanet Archive | Known planets | exoplanetarchive.ipac.caltech.edu |
| ExoFOP-TESS | Community vetting | exofop.ipac.caltech.edu |
| TESS Objects of Interest | Candidates | filtergraph.com/tess |
| Gaia DR3 | Stellar parameters | gea.esac.esa.int |
| SIMBAD | Object crossmatch | simbad.u-strasbg.fr |

---

## 5. Detection Algorithms

### Box Least Squares (BLS)

The classic approach. Models transit as a simple "box" dip in phase-folded light curve.

**Strengths:**
- Fast
- Well-understood
- Good baseline

**Weaknesses:**
- Assumes box shape (ignores limb darkening)
- Less sensitive for small planets

**Implementation:** `astropy.timeseries.BoxLeastSquares`

### Transit Least Squares (TLS)

Physically motivated improvement over BLS. Uses realistic transit shapes with limb darkening.

**Strengths:**
- Higher sensitivity for small planets
- Better period/duration estimates
- Published benchmarks

**Weaknesses:**
- Slower than BLS
- More parameters to tune

**Implementation:** `transitleastsquares` Python package

### CETRA (Cambridge Exoplanet Transit Recovery Algorithm)

State-of-the-art GPU-accelerated algorithm.

**Strengths:**
- Fastest at scale
- Competitive sensitivity
- GPU-optimized

**Weaknesses:**
- Newer, less community testing
- Requires GPU infrastructure

**Implementation:** Check Cambridge group GitHub

### Recommendation

**Start with TLS.** It's the sweet spot of sensitivity, maturity, and ease of use. Add CETRA later if we need GPU-scale throughput.

---

## 6. Vetting & Validation

### The False Positive Problem

Transit-like signals can come from:
- Eclipsing binaries (two stars orbiting each other)
- Background eclipsing binaries (unrelated star in same aperture)
- Instrumental systematics
- Stellar variability
- Cosmic rays

For every real planet, there are ~10-100 false positives.

### Rule-Based Vetting Checks

| Check | What It Catches | Implementation |
|-------|-----------------|----------------|
| **Odd/Even Depth** | Eclipsing binaries | Compare transit depths at odd vs even epochs |
| **Secondary Eclipse** | Self-luminous companions | Search for dip at phase 0.5 |
| **V-Shape Index** | Grazing binaries | Measure ingress/egress shape |
| **Duration vs Period** | Unphysical signals | Check Kepler's third law consistency |
| **Centroid Shift** | Background objects | Compare in-transit vs out-of-transit positions |
| **Depth Consistency** | Systematics | Compare depths across sectors |

### Statistical Validation

Tools that compute false positive probability:

- **TRICERATOPS:** Python tool for TESS candidate validation
- **vespa:** Older but still used for Kepler-era candidates

### Catalog Crossmatch

Before claiming discovery:
1. Check NASA Exoplanet Archive for known planets
2. Check ExoFOP for known TOIs and dispositions
3. Check literature (ADS/arXiv) for any mentions
4. Check Gaia for stellar companions

---

## 7. ML Strategy

### Do We Need to Train ML?

**Maybe not.** Options to avoid training:

1. **Use pre-trained models** from published papers
2. **Use citizen science** (Planet Hunters style)
3. **Use statistical validation tools** (TRICERATOPS)
4. **Focus on bright, clean signals** that don't need ML

### If We Do Train ML

**Pattern A: Classical Search → ML Vetting (Recommended)**
- TLS finds candidates
- CNN/XGBoost filters false positives
- Explainable, debuggable

**Pattern B: ML as Primary Detector**
- CNN scans light curves directly
- Potentially more sensitive
- Black box, harder to trust

### Pre-trained Models to Look For

- ExoMiner (NASA Ames)
- AstroNet (Google)
- Published CNN classifiers from TESS papers

### Active Learning Loop (If Training)

```
1. Generate synthetic planets (inject into real light curves)
2. Run detector + vetter
3. Measure completeness
4. Retrain on failures
5. Repeat
```

---

## 8. Alternative Approaches

### Citizen Science: Planet Hunters

**Zooniverse's Planet Hunters TESS** uses human volunteers to visually inspect light curves.

**Pros:**
- No ML training needed
- Humans good at spotting unusual signals
- Community already exists

**Cons:**
- Can't claim sole credit
- Slower than automated pipeline
- Less control

**Hybrid Approach:**
- Use our pipeline to find candidates
- Submit ambiguous cases to citizen science for tiebreaking
- Claim credit for pipeline + human validation

### Focus on Underserved Targets

Instead of competing with NASA pipelines on bright stars:
- Target faint stars in FFIs (less attention)
- Target long-period planets (need multi-sector stitching)
- Target circumbinary systems (more complex light curves)
- Target stars with known planets (search for siblings)

### Piggyback on TESS Community

- Download TESS Objects of Interest (TOI) catalog
- Focus on "ambiguous" dispositions
- Provide independent confirmation
- Share credit but guarantee planet

---

## 9. Infrastructure & Cost

### Azure Architecture (Cost-Optimized)

```
┌─────────────────────────────────────────────────────────────────┐
│                    CONTROL NODE (Always On)                      │
│  • B1s/B2s VM (cheapest)                                        │
│  • Postgres/SQLite for metadata                                 │
│  • Workflow engine                                               │
│  • LLM agent orchestration                                       │
│  • Cost: ~$10-20/month                                          │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                  BATCH POOL (Burst Compute)                      │
│  • Azure Batch with Spot VMs                                    │
│  • D2as_v5 or similar (2-4 vCPU)                                │
│  • Auto-scale: 0 when idle, up to 10 when processing            │
│  • Cost: ~90% discount vs on-demand                             │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                     STORAGE (Blob + DB)                          │
│  • Light curves in Parquet/HDF5 on Blob Storage                 │
│  • Candidate database in Postgres                                │
│  • Cost: pennies per GB                                         │
└─────────────────────────────────────────────────────────────────┘
```

### Cost Estimates

| Component | Monthly Cost |
|-----------|--------------|
| Control VM (B2s) | ~$15 |
| Spot compute (10 VMs × 10 hrs) | ~$5-10 |
| Storage (100 GB) | ~$2 |
| **Total** | **~$25-30/month** |

### Local Development

Most work can happen locally:
- Test on single stars / single sectors
- Only burst to cloud for full-sky sweeps

---

## 10. Path to Discovery Credit

### How Exoplanet Discovery Works

1. **Detection:** Find a transit-like signal
2. **Validation:** Rule out false positives statistically
3. **Confirmation:** Independent observation (RV, different telescope)
4. **Publication:** Peer-reviewed paper
5. **Catalog Entry:** NASA Exoplanet Archive listing

### Who Gets Credit?

- The **paper authors** get primary credit
- The discoverer is typically whoever first publishes with validation

### Our Path

**Option A: Independent Discovery**
1. Find signal in TESS data
2. Validate with TRICERATOPS + vetting
3. Write paper, submit to journal
4. Highest reward, highest effort

**Option B: Confirmation of TOI**
1. Pick unconfirmed TOI with good potential
2. Provide independent validation
3. Join confirmation paper as co-author
4. Lower reward, lower risk

**Option C: Citizen Science Collaboration**
1. Join Planet Hunters TESS
2. Contribute to discovery
3. Shared credit on paper
4. Easiest path

### Note on "ITU" / Official Recognition

Exoplanets are cataloged by:
- **NASA Exoplanet Archive** (the definitive list)
- **IAU** (International Astronomical Union) for naming

To get "our" planet:
- It must be published in peer-reviewed literature
- It enters the archive with our paper as the discovery reference

---

## 11. Tool Taxonomy

### Ingest Tools

```
exoplanet.ingest.fetch_lightcurve
    Input: {tic_id: int, sector: int?, mission: str}
    Output: {time: float[], flux: float[], flux_err: float[], quality: int[]}

exoplanet.ingest.fetch_ffi_cutout
    Input: {tic_id: int, sector: int, size: int}
    Output: {pixels: float[][][], time: float[], wcs: WCS}

exoplanet.ingest.search_targets
    Input: {ra: float, dec: float, radius: float, mag_limit: float}
    Output: {tic_ids: int[], magnitudes: float[], distances: float[]}
```

### Preprocessing Tools

```
exoplanet.preprocess.detrend_spline
    Input: {lightcurve: LC, window: float, order: int}
    Output: {flattened: LC, trend: float[]}

exoplanet.preprocess.detrend_pca
    Input: {lightcurve: LC, n_components: int}
    Output: {flattened: LC, components: float[][]}

exoplanet.preprocess.remove_outliers
    Input: {lightcurve: LC, sigma: float}
    Output: {cleaned: LC, mask: bool[]}
```

### Search Tools

```
exoplanet.search.run_tls
    Input: {time: float[], flux: float[], period_min: float, period_max: float}
    Output: {period: float, epoch: float, depth: float, duration: float, sde: float, snr: float}

exoplanet.search.run_bls
    Input: {time: float[], flux: float[], period_min: float, period_max: float}
    Output: {period: float, epoch: float, depth: float, duration: float, power: float}
```

### Vetting Tools

```
exoplanet.vet.odd_even_test
    Input: {candidate: Candidate}
    Output: {passed: bool, odd_depth: float, even_depth: float, significance: float}

exoplanet.vet.secondary_eclipse
    Input: {candidate: Candidate}
    Output: {passed: bool, secondary_depth: float, secondary_significance: float}

exoplanet.vet.crossmatch_catalogs
    Input: {tic_id: int}
    Output: {known_planet: bool, known_toi: bool, disposition: str, references: str[]}

exoplanet.vet.triceratops
    Input: {candidate: Candidate}
    Output: {fpp: float, nfpp: float, classification: str}
```

### Modeling Tools

```
exoplanet.model.fit_transit
    Input: {candidate: Candidate, sampler: str, n_samples: int}
    Output: {period: Posterior, radius_ratio: Posterior, impact_param: Posterior}

exoplanet.model.estimate_radius
    Input: {candidate: Candidate, stellar_radius: float}
    Output: {planet_radius: float, planet_radius_err: float}
```

### Reporting Tools

```
exoplanet.report.generate_summary
    Input: {candidate: Candidate}
    Output: {markdown: str, plots: Image[]}

exoplanet.report.check_novelty
    Input: {candidate: Candidate}
    Output: {is_novel: bool, similar_signals: Reference[], recommendation: str}
```

---

## 12. Open Questions

### Architecture

- [ ] Which workflow engine? (Temporal, Prefect, Dagster, custom)
- [ ] Local-first vs cloud-first development?
- [ ] How to handle multi-sector light curve stitching?

### Detection

- [ ] Start with TLS or look for pre-trained CETRA?
- [ ] Period range to focus on? (short-period = more transits = easier)
- [ ] Minimum SNR/SDE threshold?

### ML

- [ ] Can we use ExoMiner or AstroNet directly?
- [ ] Is there a pre-trained TESS vetter we can download?
- [ ] Worth training our own, or use citizen science for edge cases?

### Discovery Path

- [ ] Independent discovery vs TOI confirmation?
- [ ] Which journal to target? (AJ, ApJ Letters, MNRAS)
- [ ] Do we need observing time for RV confirmation?

### Infrastructure

- [ ] Azure vs local-only for proof of concept?
- [ ] How much TESS data to cache locally?
- [ ] Database schema for candidates?

---

## References

### Key Papers

- Hippke & Heller 2019: Transit Least Squares (arXiv:1901.02015)
- Kunimoto et al. 2024: CETRA algorithm (MNRAS 539, 297)
- Feinstein et al. 2019: eleanor (arXiv:1903.09152)

### Software

- Lightkurve: https://lightkurve.github.io/lightkurve/
- eleanor: https://github.com/afeinstein20/eleanor
- TLS: https://github.com/hippke/tls
- TRICERATOPS: https://github.com/stevengiacalone/triceratops
- batman: https://github.com/lkreidberg/batman
- Eureka!: https://github.com/kevin218/Eureka

### Data Archives

- MAST: https://mast.stsci.edu/
- NASA Exoplanet Archive: https://exoplanetarchive.ipac.caltech.edu/
- ExoFOP-TESS: https://exofop.ipac.caltech.edu/tess/

---

## Next Steps

1. [ ] Survey GitHub for existing pipelines we can borrow from
2. [ ] Check for pre-trained ML models (ExoMiner, AstroNet)
3. [ ] Evaluate Planet Hunters TESS as a validation resource
4. [ ] Build minimal "hello world" that detects a known transit
5. [ ] Define database schema for candidates
6. [ ] Set up workflow engine skeleton

---

*Document created: December 2024*
*Goal: Find a planet. Get credit. Make history.*

