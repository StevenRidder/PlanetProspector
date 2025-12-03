# PlanetProspector: Existing Tools & Resources

## Summary: What We Can Borrow

After researching the landscape, here's what exists that we can leverage instead of building from scratch:

| Need | Best Option | Effort to Integrate |
|------|-------------|---------------------|
| Light curve access | **Lightkurve** | Minimal (pip install) |
| FFI extraction | **eleanor** | Minimal (pip install) |
| Transit detection | **TLS** or **SHERLOCK** | Low (TLS is simpler, SHERLOCK is complete) |
| False positive validation | **TRICERATOPS** | Low (pip install) |
| Pre-trained ML vetter | **Astronet** or **Nigraha** | Medium (need to adapt) |
| End-to-end pipeline | **SHERLOCK** | Low (most complete solution) |
| Citizen science vetting | **Planet Hunters TESS** | Collaborate, don't build |

---

## 1. Complete Pipelines (Fork-Ready)

### SHERLOCK ⭐ (Recommended Starting Point)

**What it is:** Complete end-to-end pipeline for searching exoplanets in Kepler, K2, and TESS data.

**GitHub:** https://github.com/franpoz/SHERLOCK

**Features:**
- Downloads and processes light curves automatically
- Multiple detrending algorithms
- BLS and TLS transit search
- Automatic vetting
- Candidate ranking
- Report generation

**Why it's great for us:**
- Most complete open-source solution
- Active development
- Well-documented
- We can fork and customize

**Effort:** Low—can run out of the box, then customize

---

### Nigraha

**What it is:** ML-based pipeline specifically for TESS planet candidate identification.

**Paper:** https://arxiv.org/abs/2101.09227

**Features:**
- Combines classical transit detection with supervised ML
- Pre-trained on TESS data
- Outputs confidence scores

**Why it's useful:**
- Already trained on TESS (no training needed)
- Designed for the exact use case we want

**Effort:** Medium—need to find code and integrate

---

## 2. Detection Algorithms

### Transit Least Squares (TLS) ⭐

**What it is:** Physically-motivated transit search algorithm.

**GitHub:** https://github.com/hippke/tls

**PyPI:** `pip install transitleastsquares`

**Usage:**
```python
from transitleastsquares import transitleastsquares

model = transitleastsquares(time, flux)
results = model.power()

print(f"Period: {results.period}")
print(f"Depth: {results.depth}")
print(f"SDE: {results.SDE}")  # Detection significance
```

**Pros:**
- Better sensitivity than BLS for small planets
- Accounts for limb darkening
- Clean Python API
- Well-documented

**Effort:** Minimal—pip install and go

---

### Box Least Squares (BLS)

**What it is:** Classic transit detection algorithm.

**Location:** Built into `astropy.timeseries`

**Usage:**
```python
from astropy.timeseries import BoxLeastSquares

bls = BoxLeastSquares(time, flux)
periodogram = bls.autopower(duration=0.2)
```

**Pros:**
- Battle-tested
- Very fast
- Good baseline

**Effort:** Minimal—already in astropy

---

### CETRA

**What it is:** GPU-accelerated transit detection.

**Paper:** MNRAS 539, 297 (Cambridge group)

**Status:** Need to find code availability

**Pros:**
- Fastest at scale
- State-of-art sensitivity

**Effort:** Higher—may need to implement or find code

---

## 3. Data Access

### Lightkurve ⭐

**What it is:** Python library for Kepler and TESS light curves.

**GitHub:** https://github.com/lightkurve/lightkurve

**PyPI:** `pip install lightkurve`

**Usage:**
```python
import lightkurve as lk

# Search and download
search = lk.search_lightcurve('TIC 123456789', mission='TESS')
lc = search.download()

# Basic processing
lc = lc.remove_nans().normalize().flatten()

# Plot
lc.plot()
```

**Effort:** Minimal—this is our data access layer

---

### eleanor

**What it is:** Extract light curves from TESS FFIs for any star.

**GitHub:** https://github.com/afeinstein20/eleanor

**PyPI:** `pip install eleanor`

**Why useful:**
- TESS only produces "official" light curves for ~200k stars per sector
- FFIs contain data for millions of stars
- eleanor extracts light curves for stars without official products

**Effort:** Minimal

---

### TESScut

**What it is:** Get custom pixel cutouts from TESS FFIs.

**Access:** Via `astroquery` or MAST portal

**Effort:** Minimal

---

## 4. Validation & Vetting

### TRICERATOPS ⭐

**What it is:** Statistical validation tool for TESS candidates.

**GitHub:** https://github.com/stevengiacalone/triceratops

**PyPI:** `pip install triceratops`

**What it does:**
- Calculates False Positive Probability (FPP)
- Accounts for background stars, eclipsing binaries, etc.
- Outputs classification (planet, EB, etc.)

**Usage:**
```python
from triceratops import triceratops

# Calculate FPP for a candidate
fpp = triceratops.calc_fpp(tic_id, sectors, period, epoch, depth, duration)
```

**Why critical:**
- Required for statistical validation
- Can "confirm" planets without RV follow-up in some cases
- Used by real papers

**Effort:** Low

---

### vespa

**What it is:** Older validation tool (Kepler-era).

**GitHub:** https://github.com/timothydmorton/vespa

**Status:** Less maintained, but still cited

**Effort:** Medium

---

## 5. Pre-Trained ML Models

### Astronet (Google/NASA)

**What it is:** Neural network for exoplanet transit detection.

**GitHub:** https://github.com/google-research/exoplanet-ml

**Original training:** Kepler data

**Status:**
- Pre-trained weights available
- May need adaptation for TESS

**Effort:** Medium—need to load and possibly fine-tune

---

### ExoMiner (NASA Ames)

**What it is:** Deep learning model that validated 301 new exoplanets.

**Paper:** Published 2022

**Status:** Need to check if model is publicly available

**Effort:** Unknown—may be restricted

---

## 6. Transit Modeling

### batman

**What it is:** Fast transit light curve modeling.

**GitHub:** https://github.com/lkreidberg/batman

**PyPI:** `pip install batman-package`

**Usage:**
```python
import batman

params = batman.TransitParams()
params.t0 = 0.0
params.per = 3.5
params.rp = 0.1  # planet radius / star radius
params.a = 15.0  # semi-major axis / star radius
params.inc = 87.0
params.ecc = 0.0
params.w = 90.0
params.limb_dark = "quadratic"
params.u = [0.1, 0.3]

m = batman.TransitModel(params, time)
flux = m.light_curve(params)
```

**Effort:** Minimal

---

### exoplanet (PyMC)

**What it is:** Probabilistic modeling toolkit for exoplanets.

**GitHub:** https://github.com/exoplanet-dev/exoplanet

**Features:**
- Full Bayesian inference
- PyMC integration
- MCMC sampling

**Effort:** Medium—more complex but more powerful

---

## 7. Citizen Science Options

### Planet Hunters TESS ⭐

**Website:** https://www.zooniverse.org/projects/nora-dot-eisner/planet-hunters-tess

**Led by:** Dr. Nora Eisner (Oxford → now Flatiron)

**How it works:**
1. Volunteers look at TESS light curves
2. Mark potential transits
3. Candidates with many votes get investigated
4. Discoveries lead to papers with citizen scientist co-authors

**Discovery credit:**
- Citizen scientists ARE credited on papers
- Example: TOI-813 b discovery paper lists citizen scientists as co-authors
- Not "your" sole discovery, but legitimate contribution

**Pros:**
- No pipeline needed
- Proven track record
- Community support

**Cons:**
- Shared credit
- Less control

---

### Planet Patrol

**Website:** https://www.zooniverse.org/projects/marckuchner/planet-patrol

**Focus:** Validating TESS candidates (not finding new ones)

**Effort:** Join and participate

---

### Exoplanet Watch (NASA)

**Website:** https://exoplanets.nasa.gov/exoplanet-watch/

**What it is:** Observe known transiting planets with your own telescope

**Focus:** Confirmation and characterization, not discovery

**Tool:** EXOTIC software for transit analysis

**Effort:** Need a telescope (or use archival data)

---

### Unistellar Network

**What it is:** Network of smart telescope owners

**Focus:** Confirm TESS candidates

**Requirement:** Own a Unistellar eVscope ($2-4k)

---

## 8. Recommended Strategy

### Option A: Maximum Control (Build Pipeline)

```
Fork SHERLOCK → Customize → Add our vetting → Run on TESS
                                      ↓
                            Find candidates
                                      ↓
                       Validate with TRICERATOPS
                                      ↓
                          Write paper → Credit!
```

**Pros:**
- Full control
- Sole credit if we find something
- Learn everything

**Cons:**
- More work
- Competition with professionals

---

### Option B: Hybrid (Pipeline + Citizen Science)

```
Build simplified pipeline → Find candidates
                                   ↓
              Submit ambiguous ones to Planet Hunters for validation
                                   ↓
                    Shared credit but higher confidence
```

**Pros:**
- Best of both worlds
- Community validation
- Less false positive risk

**Cons:**
- Shared credit

---

### Option C: Pure Citizen Science

```
Join Planet Hunters TESS → Contribute actively → Get on discovery paper
```

**Pros:**
- Zero infrastructure
- Guaranteed path to authorship (if you contribute enough)
- Proven success

**Cons:**
- Shared credit
- Less "ownership"

---

## 9. Path to Official Credit

### How Exoplanet Discovery Works

1. **Find signal** in light curve data
2. **Validate** statistically (TRICERATOPS, vespa)
3. **Confirm** with independent observation (optional but stronger)
4. **Write paper** for peer-reviewed journal
5. **Archive entry** — NASA Exoplanet Archive lists your paper as discovery reference

### Where Credit Goes

- **Paper authors** get the credit
- First author typically = lead discoverer
- Co-authors = contributors (citizen scientists, collaborators)

### Journals That Accept Exoplanet Discoveries

| Journal | Typical Scope | Open Access |
|---------|---------------|-------------|
| The Astronomical Journal (AJ) | Full papers | Optional |
| ApJ Letters | Quick announcements | Optional |
| MNRAS | Full papers | Optional |
| A&A | Full papers | Optional |

### What We Need to Publish

1. **Detection** — Light curve, period, depth, epoch
2. **Vetting** — Passed all false positive tests
3. **Validation** — FPP < 1% from TRICERATOPS
4. **Stellar parameters** — From TIC/Gaia
5. **Planet parameters** — Radius, equilibrium temp
6. **Novelty check** — Not already known

---

## 10. GitHub Repos to Clone

```bash
# Core pipeline
git clone https://github.com/franpoz/SHERLOCK.git

# Detection
git clone https://github.com/hippke/tls.git

# Validation
git clone https://github.com/stevengiacalone/triceratops.git

# Data access
git clone https://github.com/lightkurve/lightkurve.git
git clone https://github.com/afeinstein20/eleanor.git

# Transit modeling
git clone https://github.com/lkreidberg/batman.git

# ML (optional)
git clone https://github.com/google-research/exoplanet-ml.git
```

---

## 11. Quick Start Recommendation

### Day 1: Proof of Concept

```bash
pip install lightkurve transitleastsquares triceratops batman-package
```

```python
import lightkurve as lk
from transitleastsquares import transitleastsquares

# Grab a known planet's light curve
lc = lk.search_lightcurve('TIC 307210830', mission='TESS').download()
lc = lc.remove_nans().normalize().flatten()

# Run TLS
model = transitleastsquares(lc.time.value, lc.flux.value)
results = model.power()

print(f"Found period: {results.period:.4f} days")
print(f"Detection significance (SDE): {results.SDE:.1f}")
```

If this recovers the known planet, we know the pipeline works.

### Week 1: Scale Up

- Wrap this in our workflow engine
- Process one full sector
- See what candidates emerge

### Month 1: Hunt

- Process multiple sectors
- Focus on faint stars (less competition)
- Validate with TRICERATOPS
- Start writing up interesting candidates

---

*Last updated: December 2024*

