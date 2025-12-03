# Architecture Mapping: Your Vision → Real Tools

## Your Original 5-Stage Pipeline

Here's exactly how your design maps to existing tools:

---

## Stage 1: Data Access & Light-Curve Extraction

### Your Vision
```python
import lightkurve as lk
search_result = lk.search_lightcurve('TIC 123456789', mission='TESS')
lc = search_result.download().remove_nans().normalize()

# Or for FFIs:
import eleanor
star = eleanor.Source(tic=123456789, sector=1)
data = eleanor.TargetData(star)
lc = data.corr_flux
```

### Reality: ✅ USE AS-IS

| Tool | Status | Notes |
|------|--------|-------|
| **Lightkurve** | Ready | `pip install lightkurve` |
| **eleanor** | Ready | `pip install eleanor` |
| **TESScut** | Ready | Via `astroquery` |

**Our wrapper:**
```python
# tools/ingest/fetch_lightcurve.py
class FetchLightcurveTool(Tool):
    def run(self, tic_id: int, sector: int = None, source: str = "lightkurve"):
        if source == "lightkurve":
            search = lk.search_lightcurve(f'TIC {tic_id}', mission='TESS', sector=sector)
            return search.download().remove_nans()
        elif source == "eleanor":
            star = eleanor.Source(tic=tic_id, sector=sector)
            data = eleanor.TargetData(star)
            return LightCurve(time=data.time, flux=data.corr_flux)
```

**Effort: Minimal** — Just wrap existing libraries

---

## Stage 2: Detrending & Systematics Correction

### Your Vision
> "Use built-in detrended products (PDC-SAP), add own detrending layer (splines, polynomials, GP), function returns flattened version + what was subtracted"

### Reality: ✅ MOSTLY BUILT-IN

| Tool | What It Does | Status |
|------|--------------|--------|
| **Lightkurve `.flatten()`** | Savitzky-Golay filter | Built-in |
| **Lightkurve `.remove_outliers()`** | Sigma clipping | Built-in |
| **eleanor `corr_flux`** | PCA-based systematics removal | Built-in |
| **Wōtan** | GP, splines, polynomials, robust methods | `pip install wotan` |

**Lightkurve already has most of what you need:**
```python
# Built-in detrending
lc_flat = lc.flatten(window_length=901)  # Savitzky-Golay
lc_clean = lc_flat.remove_outliers(sigma=5)

# Or use Wōtan for more control
from wotan import flatten
flatten_lc, trend = flatten(time, flux, method='gp', return_trend=True)
```

**Our wrapper:**
```python
# tools/preprocess/detrend.py
class DetrendTool(Tool):
    def run(self, lc: LightCurve, method: str = "flatten", **kwargs):
        if method == "flatten":
            return lc.flatten(**kwargs)
        elif method == "wotan_gp":
            flat, trend = flatten(lc.time, lc.flux, method='gp', return_trend=True)
            return LightCurve(time=lc.time, flux=flat), trend
```

**Effort: Minimal** — Lightkurve + Wōtan cover everything

---

## Stage 3: Transit Search (Core Detection)

### Your Vision
```python
from transitleastsquares import transitleastsquares
model = transitleastsquares(t, f)
results = model.power()
if results.SDE > sde_threshold:
    # candidate found
```

### Reality: ✅ USE AS-IS (or use SHERLOCK)

| Tool | What It Does | Status |
|------|--------------|--------|
| **TLS** | Transit Least Squares search | `pip install transitleastsquares` |
| **BLS** | Box Least Squares | Built into `astropy` |
| **SHERLOCK** | Complete pipeline (uses TLS internally) | `pip install sherlockpipe` |

**Option A: Use TLS directly (your original code works)**
```python
from transitleastsquares import transitleastsquares

model = transitleastsquares(time, flux)
results = model.power(
    period_min=0.5,
    period_max=20,
    oversampling_factor=3
)

candidates = []
if results.SDE > 7.0:  # Standard threshold
    candidates.append({
        'period': results.period,
        'epoch': results.T0,
        'depth': results.depth,
        'duration': results.duration,
        'sde': results.SDE,
        'snr': results.snr
    })
```

**Option B: Use SHERLOCK (batteries included)**
```python
from sherlockpipe import Sherlock

sherlock = Sherlock(
    target="TIC 123456789",
    sectors=[1, 2, 3]
)
sherlock.run()  # Downloads, detrends, searches, vets, outputs candidates
```

**SHERLOCK does stages 1-4 automatically.** It's your whole pipeline in one call.

**Effort: Zero to Minimal** — TLS is exactly what you wrote; SHERLOCK is even easier

---

## Stage 4: Vetting & False-Positive Control

### Your Vision
> - SNR threshold
> - Odd/even transit depth comparison
> - Secondary eclipse search
> - Centroid motion check
> - Catalog crossmatch

### Reality: ✅ MOSTLY AVAILABLE

| Check | Tool | Status |
|-------|------|--------|
| **Odd/even** | SHERLOCK, or custom | Available |
| **Secondary eclipse** | SHERLOCK, or TLS `results.odd_even_mismatch` | Available |
| **Centroid** | SHERLOCK, or custom with `tpfplotter` | Available |
| **Catalog crossmatch** | `astroquery` + NASA Exoplanet Archive | Available |
| **Statistical validation** | **TRICERATOPS** | `pip install triceratops` |

**TRICERATOPS is the key tool here:**
```python
import triceratops.triceratops as tr

# Calculate false positive probability
target = tr.target(ID=123456789, sectors=[1,2,3])
target.calc_probs(
    time=time, 
    flux_0=flux,
    period=period,
    epoch=epoch,
    depth=depth,
    duration=duration
)

print(f"FPP: {target.FPP:.4f}")  # False Positive Probability
print(f"NFPP: {target.NFPP:.4f}")  # Nearby FPP

if target.FPP < 0.01:  # Less than 1% false positive probability
    print("Statistically validated planet!")
```

**SHERLOCK has vetting built in:**
```yaml
# SHERLOCK runs these checks automatically:
# - Odd/even depth comparison
# - Secondary eclipse search  
# - Multiple signal detection
# - Outputs vetting report
```

**Our wrapper for custom vetting:**
```python
# tools/vet/vetting_suite.py
class VettingSuiteTool(Tool):
    def run(self, candidate: Candidate):
        results = {}
        
        # Odd/even
        odd_depth = np.median(candidate.transit_depths[::2])
        even_depth = np.median(candidate.transit_depths[1::2])
        results['odd_even_ratio'] = odd_depth / even_depth
        results['odd_even_pass'] = 0.9 < results['odd_even_ratio'] < 1.1
        
        # Secondary eclipse (search at phase 0.5)
        secondary = search_secondary(candidate)
        results['secondary_depth'] = secondary.depth
        results['secondary_pass'] = secondary.depth < candidate.depth * 0.1
        
        # TRICERATOPS
        fpp = run_triceratops(candidate)
        results['fpp'] = fpp
        results['triceratops_pass'] = fpp < 0.01
        
        return results
```

**Effort: Low** — SHERLOCK + TRICERATOPS cover 90% of vetting

---

## Stage 5: Modeling & Refinement

### Your Vision
> "Use batman, exoplanet, or PyMC to fit period, radius ratio, impact parameter, limb darkening with MCMC or nested sampling"

### Reality: ✅ ALL AVAILABLE

| Tool | What It Does | Status |
|------|--------------|--------|
| **batman** | Fast transit model | `pip install batman-package` |
| **exoplanet** | Probabilistic modeling with PyMC | `pip install exoplanet` |
| **juliet** | Complete fitting framework (GP + transit + RV) | `pip install juliet` |
| **allesfitter** | Transit + RV fitting | `pip install allesfitter` |

**For simple fitting (your original approach):**
```python
import batman
import numpy as np
from scipy.optimize import minimize

params = batman.TransitParams()
params.t0 = candidate.epoch
params.per = candidate.period
params.rp = np.sqrt(candidate.depth)  # Initial guess
params.a = 15.0
params.inc = 87.0
params.ecc = 0.0
params.w = 90.0
params.limb_dark = "quadratic"
params.u = [0.3, 0.1]

m = batman.TransitModel(params, time)

def residuals(theta):
    params.rp, params.a, params.inc = theta
    model_flux = m.light_curve(params)
    return np.sum((flux - model_flux)**2)

result = minimize(residuals, [0.1, 15, 87])
```

**For full Bayesian inference:**
```python
import juliet

# juliet wraps batman + GP + MCMC in one interface
dataset = juliet.load(
    priors=priors_dict,
    t_lc=time, 
    y_lc=flux,
    yerr_lc=flux_err,
    out_folder='my_fit'
)
results = dataset.fit()  # Runs nested sampling
```

**Effort: Low** — batman for simple, juliet/allesfitter for complete

---

## ML Layer: What You Actually Need

### Your Vision
> - CNN for detection on heavily detrended light curves
> - Gradient boosted trees for candidate vetting
> - Active learning loop with injected transits

### Reality: 🟡 OPTIONAL (Classical works fine for single discovery)

| Approach | When You Need It | Tool |
|----------|------------------|------|
| **Pre-trained vetter** | If you want ML without training | Astronet, Nigraha |
| **Train your own** | If processing millions of stars | PyTorch + labeled TOI data |
| **Skip ML entirely** | If hunting for one planet | TLS + TRICERATOPS is sufficient |

**If you want pre-trained models:**
```python
# Astronet (Google's model)
# Clone: github.com/google-research/exoplanet-ml
# Has pre-trained weights for Kepler, adaptable to TESS

# Nigraha (TESS-specific)
# Trained on TESS data, outputs confidence scores
```

**My recommendation:** Start without ML. Add it later if you're drowning in candidates.

---

## LLM Orchestration Layer

### Your Vision
> - LLM knows available tools
> - Takes high-level objective, plans multi-step workflow
> - Doesn't touch math, just orchestrates
> - Can inspect logs, propose fixes, draft reports

### Reality: ✅ THIS IS YOUR UNIQUE CONTRIBUTION

This is where your workflow engine pattern shines. The tools above are the "muscles"—your LLM orchestrator is the "brain."

**Your existing pattern works:**
```python
# The LLM orchestrator calls these
engine.run_tool("exoplanet.ingest.fetch_lightcurve", {"tic_id": 123456789})
engine.run_tool("exoplanet.preprocess.detrend", {"method": "flatten"})
engine.run_tool("exoplanet.search.run_tls", {"period_min": 0.5, "period_max": 20})
engine.run_tool("exoplanet.vet.triceratops", {"candidate_id": "..."})
engine.run_tool("exoplanet.report.generate_summary", {"candidate_id": "..."})
```

**What the LLM can do:**
- "Process all stars in Sector 52 between mag 12-14" → Plans batch workflow
- "Why did we reject TIC 12345?" → Queries vetting logs, explains
- "Draft a candidate summary for our top 10" → Generates report
- "This candidate failed odd/even—re-run with different detrending" → Adaptive retry

**Effort: Medium** — This is custom, but builds on your existing engine

---

## Azure Infrastructure

### Your Vision
> - B-series control node (always on, cheap)
> - Azure Batch + Spot VMs for burst compute
> - Auto-scale based on queue length
> - Blob storage for light curves

### Reality: ✅ USE AS DESIGNED

Your Azure design is solid. No changes needed.

| Component | Your Design | Status |
|-----------|-------------|--------|
| Control node | B1s/B2s | ✅ Good |
| Batch compute | Spot VMs, D2as_v5 | ✅ Good |
| Auto-scale | 0 when idle, up to N when busy | ✅ Good |
| Storage | Blob + Parquet/HDF5 | ✅ Good |

**The only change:** You might not need Azure at all for finding one planet. Local laptop + one sector at a time could work.

---

## Summary: What We Keep vs Shortcut

| Stage | Your Original | Reality | Effort |
|-------|---------------|---------|--------|
| **1. Ingest** | Lightkurve + eleanor | ✅ Use as-is | Minimal |
| **2. Detrend** | Splines, GP, PCA | ✅ Lightkurve + Wōtan | Minimal |
| **3. Search** | TLS with config | ✅ TLS or SHERLOCK | Zero |
| **4. Vet** | Rule-based + ML | ✅ SHERLOCK + TRICERATOPS | Low |
| **5. Model** | batman + MCMC | ✅ batman + juliet | Low |
| **ML** | Train CNN/XGBoost | 🟡 Optional (pre-trained available) | Skip for now |
| **LLM Orchestration** | Workflow engine | 🔧 Custom (your pattern) | Medium |
| **Azure** | Batch + Spot | ✅ Use if scaling | Later |

---

## The Real Work

Given all these shortcuts, here's what's actually custom:

### 1. Tool Wrappers (~1 week)
Wrap Lightkurve, TLS, TRICERATOPS, etc. in your `ToolMetadata + get_input_schema + run()` pattern.

### 2. Workflow Definitions (~1 week)
Define workflows like:
- `scan_sector(sector_id)` 
- `validate_candidate(candidate_id)`
- `generate_report(candidate_id)`

### 3. LLM Agent (~2 weeks)
Connect your workflow engine to an LLM that can:
- Plan multi-step operations
- React to failures
- Draft reports

### 4. Database Schema (~1 day)
Tables for light curves, candidates, vetting results, posteriors.

### 5. Hunting Strategy (~ongoing)
- Which sectors to target
- Which stellar populations
- How to prioritize candidates

---

## Recommended Starting Stack

```
┌─────────────────────────────────────────────────────────┐
│                    Your Workflow Engine                  │
│              (engine.run_tool(), LLM orchestration)     │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│                      Tool Layer                          │
│  ┌──────────┐ ┌─────────┐ ┌───────────┐ ┌───────────┐  │
│  │Lightkurve│ │   TLS   │ │TRICERATOPS│ │  batman   │  │
│  │ eleanor  │ │SHERLOCK │ │  Wōtan    │ │  juliet   │  │
│  └──────────┘ └─────────┘ └───────────┘ └───────────┘  │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│                       Data Layer                         │
│           MAST (remote) ←→ Local cache (Parquet)        │
└─────────────────────────────────────────────────────────┘
```

**Total custom code:** ~2000-3000 lines (wrappers + workflows + agent)  
**Total borrowed code:** ~100,000+ lines (all the astronomy libraries)

---

## Bottom Line

**90% of what you described already exists.** Your job is:

1. **Glue it together** with your workflow engine
2. **Add LLM intelligence** for orchestration and reporting  
3. **Hunt smartly** in underserved parameter space
4. **Find one planet** and write the paper

The "serious tools" ARE the existing libraries. They're what professional astronomers use. We're just wrapping them in your architecture.

---

*Ready to start coding?*

