# Methods Paper Outline

**Working Title:** "PlanetProspector: An Open-Source Pipeline for Transiting Exoplanet Detection in TESS Full-Frame Images"

**Target Journal:** The Astronomical Journal (AJ)

**Goal:** Establish credibility by demonstrating the pipeline works on known planets.

---

## Abstract (~150 words)

- Context: TESS is discovering thousands of exoplanets, but FFI data remains underexplored
- What we built: Open-source, reproducible pipeline for transit detection
- Methods: TLS search, automated vetting, TRICERATOPS validation
- Key result: Recovers X% of known TESS planets with Y% parameter accuracy
- Availability: Fully open-source at [GitHub URL]

---

## 1. Introduction (~1 page)

### 1.1 The TESS Opportunity
- TESS mission overview
- Comparison to Kepler
- Current discovery rate

### 1.2 The FFI Gap
- SPOC products cover ~200k stars per sector
- FFIs contain millions more stars
- Why these are underexplored:
  - Fainter targets
  - More systematic noise
  - Less attention from official pipelines

### 1.3 This Work
- We present PlanetProspector, an end-to-end pipeline
- Key features:
  - Works on both SPOC and FFI data
  - Automated vetting and validation
  - Designed for reproducibility
  - Open source

---

## 2. Pipeline Architecture (~3 pages)

### 2.1 Design Philosophy
- Workflow engine pattern
- Reproducibility requirements
- Tool-based modular design

### 2.2 Data Access Layer
- Lightkurve for SPOC products
- eleanor for FFI extraction
- Quality flagging

### 2.3 Preprocessing
- Detrending approaches:
  - Savitzky-Golay filtering
  - Gaussian process regression
  - Co-trending basis vectors
- Outlier removal
- Quality cuts

### 2.4 Transit Search
- Algorithm choice: Transit Least Squares (TLS)
- Why TLS over BLS:
  - Physically realistic transit shape
  - Limb darkening included
  - Better sensitivity for small planets
- Search parameters:
  - Period grid
  - Duration grid
  - Detection thresholds

### 2.5 Automated Vetting
- Rule-based checks:
  - Odd/even depth comparison
  - Secondary eclipse search
  - V-shape index
  - Duration consistency
- Catalog crossmatch:
  - NASA Exoplanet Archive
  - ExoFOP-TESS
  - SIMBAD

### 2.6 Statistical Validation
- TRICERATOPS integration
- False positive probability calculation
- Validation thresholds

### 2.7 Transit Modeling
- batman for light curve models
- Parameter estimation
- Uncertainty quantification

**Figure 1:** Pipeline flowchart

**Figure 2:** Example light curve processing stages

---

## 3. Benchmarking on Known Planets (~2 pages)

### 3.1 Benchmark Sample
- Selection criteria
- Parameter space coverage:
  - Period range: 0.5 - 50 days
  - Depth range: 100 - 10000 ppm
  - Stellar types: F, G, K, M
- Sample size: N planets

**Table 1:** Benchmark planet catalog (columns: name, TIC, period, depth, stellar type, difficulty)

### 3.2 Recovery Results
- Overall recovery rate
- Recovery by difficulty tier:
  - Easy (high SNR): X%
  - Medium: Y%
  - Hard (low SNR, long period): Z%
- Recovery by parameter:
  - Period dependence
  - Depth dependence
  - Stellar type dependence

**Figure 3:** Recovery rate vs. period and depth (2D histogram)

### 3.3 Parameter Accuracy
- Period recovery precision
- Depth recovery precision
- Comparison to literature values

**Figure 4:** Measured vs. true parameters (period, depth)

### 3.4 False Negative Analysis
- Which planets were missed?
- Common failure modes:
  - Stellar variability
  - Systematics
  - Period aliasing

---

## 4. Injection-Recovery Tests (~2 pages)

### 4.1 Methodology
- Synthetic transit injection
- Parameter grid:
  - Period: log-uniform
  - Depth: log-uniform
  - Random epochs
- Number of realizations

### 4.2 Sensitivity Map
- 2D completeness contours
- 50% and 90% completeness thresholds
- Comparison to SPOC completeness

**Figure 5:** Sensitivity contour map (period vs. depth)

### 4.3 False Positive Rate
- Injection into empty light curves
- Rate of spurious detections
- Dependence on SDE threshold

---

## 5. Comparison to Existing Methods (~1 page)

### 5.1 SPOC Pipeline
- Official NASA pipeline
- Our recovery of SPOC detections
- Where we differ

### 5.2 QLP
- Quick Look Pipeline
- Comparison sample

### 5.3 Other Published Pipelines
- SHERLOCK (if applicable)
- Nigraha
- Literature comparisons

**Table 2:** Comparison metrics across pipelines

---

## 6. Demonstration: Sector X Candidates (~1 page)

### 6.1 Target Selection
- Magnitude range
- FFI-only stars

### 6.2 Results
- N candidates identified
- M passed vetting
- K validated (FPP < 1%)

### 6.3 Notable Candidates
- Brief description of best candidates
- (Not claiming discovery—just demonstrating capability)

**Table 3:** Candidate list (TIC, period, depth, FPP)

---

## 7. Discussion (~1 page)

### 7.1 Limitations
- Period range constraints
- Sensitivity to stellar variability
- Multi-sector stitching (future work)

### 7.2 Future Improvements
- GPU acceleration
- ML-based vetting
- Long-period planet focus

### 7.3 Scientific Applications
- FFI planet population
- Follow-up target selection

---

## 8. Conclusions (~0.5 page)

- Summary of pipeline
- Key benchmarking results
- Available open-source
- Ready for systematic planet hunting

---

## Acknowledgments

- TESS team
- Lightkurve developers
- TLS authors
- TRICERATOPS authors
- MAST archive

---

## Appendix A: Installation and Usage

```bash
# Installation
pip install planetprospector

# Basic usage
from planetprospector import scan_target
results = scan_target(tic_id=12345678)
```

---

## Appendix B: Full Benchmark Results

**Table B1:** Complete benchmark results for all N planets

---

## Data Availability

- Code: https://github.com/[username]/PlanetProspector
- Data: TESS data from MAST (doi.org/...)
- Benchmark results: Zenodo (doi.org/...)

---

## Estimated Length

- Main text: ~6000 words
- Tables: 3
- Figures: 5
- Total: ~10 pages (AJ format)

---

## Timeline

| Task | Duration | Target Date |
|------|----------|-------------|
| Complete benchmarking | 2 weeks | Week 2 |
| Injection tests | 2 weeks | Week 4 |
| Write first draft | 2 weeks | Week 6 |
| Internal review | 1 week | Week 7 |
| Revisions | 1 week | Week 8 |
| Submit to AJ | - | Week 8 |

