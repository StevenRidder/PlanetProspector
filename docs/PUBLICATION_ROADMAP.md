# Publication Roadmap: From Pipeline to Planet

## The Goal (Restated)

Get an exoplanet discovery into the NASA Exoplanet Archive with your name on the discovery paper.

**The path:**
1. Build a **publishable pipeline** (transparent, reproducible, benchmarked)
2. Publish a **methods paper** proving it works on known planets
3. **Hunt** in underexplored parameter space
4. Publish a **discovery paper** with follow-up confirmation
5. Archive ingestion happens automatically after peer review

---

## Part 1: What Makes a Pipeline "Publishable"

Referees at AJ/ApJ/MNRAS will evaluate your pipeline against these criteria:

### 1.1 Reproducibility

**Requirements:**
- [ ] All code is public (GitHub)
- [ ] Clear installation instructions
- [ ] Pinned dependency versions
- [ ] Docker container or conda environment for exact reproducibility
- [ ] All data sources documented (MAST queries are reproducible)

**What we need to add:**
```
├── docker/
│   └── Dockerfile
├── environment.yml          # Conda environment
└── INSTALL.md               # Step-by-step instructions
```

### 1.2 Transparency

**Requirements:**
- [ ] No black-box ML without interpretability
- [ ] All detection thresholds justified (not arbitrary)
- [ ] Vetting logic documented and explainable
- [ ] Every decision point has a paper citation or physical justification

**Key principle:** A referee should be able to follow your logic from raw light curve → candidate → validation → planet claim.

### 1.3 Benchmarking Against Known Planets

**Requirements:**
- [ ] Run pipeline on stars with **confirmed TESS planets**
- [ ] Measure **recovery rate** (what fraction do we find?)
- [ ] Measure **false positive rate** (what fraction of alerts are junk?)
- [ ] Compare to published pipelines (SPOC, QLP, etc.)

**Benchmarking suite we need:**

```python
# benchmarks/known_planets.py
BENCHMARK_PLANETS = [
    # High-SNR, easy detections
    {"tic": 307210830, "name": "TOI-700 d", "period": 37.42, "depth_ppm": 700},
    {"tic": 261136679, "name": "TOI-175 b", "period": 2.25, "depth_ppm": 2800},
    
    # Medium difficulty
    {"tic": 394137592, "name": "TOI-1233 b", "period": 3.79, "depth_ppm": 1500},
    
    # Hard (small, long period)
    {"tic": 150428135, "name": "TOI-700 c", "period": 16.05, "depth_ppm": 400},
    
    # ... 50+ planets covering parameter space
]
```

### 1.4 Injection-Recovery Tests

**What it is:** Inject fake planets into real light curves, run the pipeline, measure what fraction are recovered.

**Why it matters:** This is the gold standard for characterizing pipeline sensitivity.

**What we need:**
```
├── benchmarks/
│   ├── known_planets.py      # List of confirmed planets
│   ├── injection_recovery.py # Synthetic planet injection
│   ├── sensitivity_map.py    # Recovery as f(period, depth, stellar type)
│   └── false_positive_rate.py
```

**Output:** A sensitivity contour plot showing recovery fraction vs. (period, planet radius).

### 1.5 Statistical Rigor

**Requirements:**
- [ ] Proper treatment of detection statistics (SDE, SNR)
- [ ] TRICERATOPS or equivalent for FPP
- [ ] Uncertainty quantification on all derived parameters
- [ ] No over-claiming (if FPP = 5%, don't say "confirmed")

---

## Part 2: The Methods Paper

**Goal:** Establish credibility by publishing a paper that says "here's our pipeline, and it works."

### 2.1 Paper Structure

```
Title: "PlanetProspector: An Open-Source Pipeline for Transiting 
        Exoplanet Detection in TESS Full-Frame Images"

Abstract
- What we built
- Key result: recovers X% of known planets, Y false positive rate
- Available open-source

1. Introduction
   - TESS mission and opportunity
   - Gap: FFI stars underexplored
   - This work: automated, reproducible pipeline

2. Pipeline Description
   2.1 Data Access (Lightkurve, eleanor)
   2.2 Detrending (methods, parameters)
   2.3 Transit Search (TLS, thresholds)
   2.4 Vetting (rule-based + TRICERATOPS)
   2.5 Modeling (batman, uncertainties)

3. Benchmarking
   3.1 Known Planet Recovery
       - Table: 50 known planets, detected Y/N, recovered parameters
       - Recovery rate: 92% for depth > 500 ppm, P < 20 days
   3.2 Injection-Recovery Tests
       - 10,000 synthetic planets across parameter space
       - Sensitivity contours
   3.3 False Positive Analysis
       - Run on known false positives
       - Confusion matrix

4. Comparison to Existing Pipelines
   - SPOC, QLP, other published methods
   - Where we match, where we differ

5. Application: FFI Candidate Search
   - Brief demo on Sector X
   - N candidates identified, M validated

6. Discussion
   - Limitations
   - Future work (long periods, multi-sector)

7. Conclusion

Appendix A: Installation and Usage
Appendix B: Full Benchmark Results Table

Data Availability: Code at GitHub, data from MAST
```

### 2.2 Target Journals

| Journal | Fit | Notes |
|---------|-----|-------|
| **AJ (Astronomical Journal)** | Best | Strong tradition of methods papers |
| **JOSS (Journal of Open Source Software)** | Good | Lower bar, software-focused |
| **PASP (Publications of ASP)** | Good | Instrumentation/methods focus |
| **A&A** | OK | European, more theory-focused |

**Recommendation:** Submit to **AJ** with JOSS as backup.

### 2.3 Timeline

| Phase | Duration | Deliverable |
|-------|----------|-------------|
| Benchmark suite | 2 weeks | 50+ known planets tested |
| Injection tests | 2 weeks | 10k synthetic planets |
| Write paper | 2-3 weeks | Draft manuscript |
| Internal review | 1 week | Polish |
| Submit | - | AJ submission |
| Referee process | 2-4 months | Revisions |
| **Total** | **~4-5 months** | Published methods paper |

---

## Part 3: The Hunt

Once the methods paper is accepted (or in review), you have credibility to claim discoveries.

### 3.1 Where to Hunt

| Parameter Space | Why Underexplored | Our Approach |
|-----------------|-------------------|--------------|
| **FFI faint stars** (Tmag 12-16) | No SPOC products | eleanor extraction |
| **Long periods** (P > 20 days) | Need multi-sector | Stitch adjacent sectors |
| **M-dwarfs** | High false positive rate | Careful vetting |
| **Known planet hosts** | "Second planets" | Deep search on known systems |
| **Ecliptic poles** | Continuous viewing | 1-year baselines |

### 3.2 Candidate Prioritization

For each candidate, score on:

```python
priority_score = (
    0.3 * (1 - fpp) +              # Lower FPP = better
    0.2 * novelty_score +           # Not already a TOI
    0.2 * followup_feasibility +    # Bright enough for RV
    0.2 * scientific_interest +     # HZ, small planet, etc.
    0.1 * data_quality              # Clean light curve
)
```

### 3.3 When to Escalate

A candidate is worth pursuing seriously when:

1. **FPP < 1%** from TRICERATOPS
2. **Not in ExoFOP** as existing TOI
3. **Passes all vetting** (odd/even, secondary, centroid)
4. **Consistent across sectors** (if multi-sector)
5. **Physically plausible** (duration, depth consistent with Kepler's laws)

---

## Part 4: The Discovery Paper

### 4.1 What You Need

| Component | Source | Status |
|-----------|--------|--------|
| **Initial detection** | Your pipeline | You provide |
| **Statistical validation** | TRICERATOPS | You provide |
| **Stellar characterization** | TIC + spectroscopy | TIC is public; spectroscopy may need collaborator |
| **Follow-up confirmation** | Ground RV or photometry | **Need collaborator or observing time** |

### 4.2 Follow-Up Options

**Option A: Radial Velocity**
- Instruments: HARPS, ESPRESSO, HPF, NEID
- Need: Collaborator with access, or apply for time
- Provides: Mass → Density → Composition

**Option B: Ground-Based Photometry**
- Instruments: Las Cumbres, TRAPPIST, amateur networks
- Need: Coordinate with Exoplanet Watch or similar
- Provides: Independent transit confirmation, refined ephemeris

**Option C: Space-Based**
- TESS Extended Mission (may get more sectors)
- CHEOPS (guest observer proposals)
- Provides: High-precision confirmation

**Option D: Statistical Only**
- If FPP < 0.1% (very strong), some planets are "validated" without RV
- Requires: Very clean case, conservative analysis

### 4.3 Discovery Paper Structure

```
Title: "PlanetProspector-1 b: A [Size] Planet Orbiting a [Type] Star
        Discovered in TESS Full-Frame Images"

Abstract
- New planet discovered
- Key parameters (period, radius, maybe mass)
- Validated by [method]

1. Introduction
   - Planet around [star type] are important because...
   - This work presents discovery from FFI data

2. Observations
   2.1 TESS Photometry (our pipeline)
   2.2 Ground-Based Photometry (if any)
   2.3 Spectroscopy / RV (if any)
   2.4 High-Resolution Imaging (to rule out blends)

3. Stellar Characterization
   - Spectral type, Teff, log g, [Fe/H]
   - Radius, mass from isochrones
   - Distance from Gaia

4. Transit Analysis
   4.1 Detection (TLS results)
   4.2 Light Curve Modeling (batman fits)
   4.3 Derived Planet Parameters

5. Validation
   5.1 Vetting Tests (odd/even, secondary, centroid)
   5.2 TRICERATOPS Analysis (FPP, scenario probabilities)
   5.3 High-Resolution Imaging (if available)

6. Discussion
   - Context: where does this planet fit?
   - Habitability (if relevant)
   - Atmospheric characterization prospects (JWST, etc.)

7. Conclusion

Acknowledgments: TESS team, collaborators, Exoplanet Watch, etc.
```

### 4.4 Author Order

Typical structure:
1. **First author**: You (pipeline developer, lead analyst)
2. **Key contributors**: Anyone who did significant work
3. **Follow-up observers**: Telescope operators, RV specialists
4. **Alphabetical**: Other contributors
5. **Last author**: Senior collaborator / advisor (if any)

### 4.5 Timeline

| Phase | Duration |
|-------|----------|
| Candidate identification | Ongoing |
| Deep analysis of best candidate | 2-4 weeks |
| Arrange follow-up | 1-3 months (telescope schedules) |
| Follow-up observations | 1-3 months |
| Write discovery paper | 2-3 weeks |
| Internal review + submit | 2 weeks |
| Referee process | 2-4 months |
| **Total from candidate to accepted** | **6-12 months** |

---

## Part 5: After Publication

### 5.1 Archive Ingestion

Once your paper is accepted at a major journal:

1. **NASA Exoplanet Archive** will ingest it automatically
   - They monitor AJ/ApJ/MNRAS/A&A
   - Your planet gets a catalog entry with your paper as the discovery reference

2. **Naming**
   - Planet name = Host star designation + letter (b, c, d...)
   - Example: If host is TIC 12345678 → "TIC 12345678 b"
   - If host has another name (HD, TOI, etc.) → May use that

3. **No forms to fill**
   - The archive team reads your paper and adds it
   - You can contact them if something is wrong

### 5.2 IAU Recognition

The IAU doesn't "approve" planets. They maintain naming conventions.

- Your planet's scientific designation is official once it's in peer-reviewed literature
- "Popular names" (like for NameExoWorlds campaigns) are separate and rare

---

## Part 6: What We Need to Add to the Pipeline

### 6.1 Benchmarking Module

```
├── benchmarks/
│   ├── __init__.py
│   ├── known_planets.py        # Catalog of known TESS planets
│   ├── run_benchmarks.py       # Test pipeline on known planets
│   ├── injection_recovery.py   # Synthetic planet injection
│   ├── sensitivity.py          # Generate sensitivity contours
│   └── results/                # Benchmark outputs (tables, plots)
```

### 6.2 Reproducibility Infrastructure

```
├── docker/
│   └── Dockerfile
├── environment.yml             # Conda environment
├── INSTALL.md                  # Detailed instructions
└── tests/
    ├── test_ingest.py
    ├── test_search.py
    ├── test_validate.py
    └── test_workflows.py
```

### 6.3 Publication Assets

```
├── paper/
│   ├── methods_paper/
│   │   ├── manuscript.tex
│   │   ├── figures/
│   │   └── tables/
│   └── discovery_template/
│       ├── template.tex
│       └── checklist.md
```

---

## Summary: The Credibility Ladder

```
Level 0: "I have a script that finds dips"
         ↓
Level 1: "I have a reproducible pipeline with tests"
         ↓
Level 2: "I've benchmarked against known planets (internal)"
         ↓
Level 3: "I've published a methods paper (peer-reviewed)"  ← CREDIBILITY THRESHOLD
         ↓
Level 4: "I've found candidates and validated them"
         ↓
Level 5: "I've confirmed with follow-up observations"
         ↓
Level 6: "I've published a discovery paper"  ← PLANET IN ARCHIVE
         ↓
Level 7: "I'm a recognized exoplanet discoverer"
```

**We're currently at Level 1.** 

**Next step:** Build benchmarking suite → Get to Level 2 → Write methods paper → Level 3.

---

## Action Items

1. [ ] Create benchmark catalog of 50+ known TESS planets
2. [ ] Build injection-recovery framework
3. [ ] Add Docker/conda reproducibility
4. [ ] Write comprehensive tests
5. [ ] Run full benchmarking
6. [ ] Draft methods paper outline
7. [ ] Identify potential astronomer collaborators for follow-up

---

*The path to an official planet is paved with peer review.*

