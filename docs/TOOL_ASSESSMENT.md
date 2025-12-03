# Tool Assessment: GitHub Resources → Your Three Phases

## The Three Phases (Restated)

| Phase | Goal | Deliverable |
|-------|------|-------------|
| **1** | "Can my code be trusted?" | Benchmark report: X% recovery on known planets |
| **2** | "Can it find things humans missed?" | Ranked shortlist of candidates in underexplored niche |
| **3** | "Can we close the loop?" | Discovery paper with follow-up confirmation |

---

## Tool-by-Phase Mapping

### ✅ = Ready to use as-is
### 🔧 = Need to wrap/integrate
### 📝 = Need to configure/customize
### ❌ = Not applicable to this phase

---

## Phase 1: "Can My Code Be Trusted?"

**Goal:** Re-discover known planets, log everything, prove reproducibility.

| Tool | Role | Value | Status |
|------|------|-------|--------|
| **Lightkurve** | Pull SPOC light curves | Essential - handles MAST access, stitching | ✅ Ready |
| **TLS** | Transit search | Essential - our primary detector | ✅ Ready |
| **astropy BLS** | Backup search | Good for comparison/validation | ✅ Ready |
| **batman** | Transit modeling | Verify recovered parameters | ✅ Ready |
| **astroquery** | Catalog queries | Get known planet parameters for comparison | ✅ Ready |

**What these give us for Phase 1:**

```python
# This is literally all we need for Phase 1:
import lightkurve as lk
from transitleastsquares import transitleastsquares

# 1. Fetch known planet
lc = lk.search_lightcurve('TIC 150428135', mission='TESS').download()
lc = lc.remove_nans().normalize().flatten()

# 2. Run search
model = transitleastsquares(lc.time.value, lc.flux.value)
results = model.power(period_min=30, period_max=45)

# 3. Compare to known values
known_period = 37.42  # TOI-700 d
recovered_period = results.period
error_pct = abs(recovered_period - known_period) / known_period * 100
print(f"Period error: {error_pct:.2f}%")  # Should be < 0.1%
```

**Phase 1 verdict: 100% covered by existing tools.**

No ML needed. No custom algorithms needed. Just wrap and benchmark.

---

## Phase 2: "Can It Find Things Humans Missed?"

**Goal:** Search underexplored niches, ML vetting, manual shortlisting.

| Tool | Role | Value | Status |
|------|------|-------|--------|
| **eleanor** | FFI extraction | **Critical** - access to millions of underexplored stars | ✅ Ready |
| **TLS** | Transit search | Same as Phase 1 | ✅ Ready |
| **SHERLOCK** | Complete pipeline | Does detrend + search + vetting in one call | 🔧 Integrate |
| **TRICERATOPS** | Statistical validation | Calculates FPP without telescope time | ✅ Ready |
| **Astronet** (Google) | ML vetting | Pre-trained CNN for transit classification | 📝 Adapt to TESS |
| **Nigraha** | ML pipeline | TESS-specific, pre-trained | 📝 Find & integrate |

**What's uniquely valuable for Phase 2:**

### eleanor (Critical for the "edges")

```python
import eleanor

# Access stars that SPOC ignores
# SPOC: ~200k bright stars per sector
# FFI: ~20 million stars per sector (99% underexplored)

star = eleanor.Source(tic=123456789, sector=1)
data = eleanor.TargetData(star)
lc = data.corr_flux  # Systematics-corrected
```

**This is the niche.** Most published TESS work focuses on SPOC products. FFI stars have less competition.

### TRICERATOPS (Validation without follow-up)

```python
import triceratops.triceratops as tr

target = tr.target(ID=tic_id, sectors=[1,2,3])
target.calc_probs(period=P, epoch=T0, depth=d, duration=dur)

if target.FPP < 0.01:
    print("Statistically validated! No RV needed.")
```

**This is huge.** Some planets can be "confirmed" purely statistically. TRICERATOPS makes this possible.

### SHERLOCK (Batteries-included)

```python
from sherlockpipe import Sherlock

# One call does: download → detrend → search → vet → report
sherlock = Sherlock(target="TIC 123456789")
sherlock.run()
```

**Trade-off:** Less control, but faster to production. Consider forking for customization.

### Pre-trained ML (Optional but helpful at scale)

| Model | Training Data | Status | Effort |
|-------|---------------|--------|--------|
| **Astronet** | Kepler | Available on GitHub | Medium - adapt to TESS |
| **Nigraha** | TESS | Paper exists, code unclear | Medium - contact authors |
| **ExoMiner** | Kepler/TESS | NASA internal? | Unknown |

**My recommendation:** Skip ML for Phase 2 unless you're drowning in candidates. Classical TLS + TRICERATOPS is sufficient for finding *one* planet.

**Phase 2 verdict: 95% covered.**
- eleanor + TLS + TRICERATOPS = complete detection-to-validation chain
- ML is optional enhancement, not requirement

---

## Phase 3: "Can We Close the Loop?"

**Goal:** Top candidate → observer's brief → follow-up → paper.

| Tool | Role | Value | Status |
|------|------|-------|--------|
| **batman/juliet** | Transit fitting | Precise parameters for observer brief | ✅ Ready |
| **TRICERATOPS** | FPP for paper | Required for validation claim | ✅ Ready |
| **astropy/astroplan** | Observability | Calculate when target is observable | ✅ Ready |
| **ExoFOP-TESS** | Community coordination | Check for existing follow-up | 📝 Manual |
| **Ground telescopes** | RV/photometry | **Need collaborator** | ❌ Can't automate |

**What's NOT on GitHub:**

1. **Access to RV instruments** (HARPS, ESPRESSO, NEID, HPF)
   - Need collaborator or proposal
   
2. **Ground-based photometry networks**
   - Las Cumbres Observatory (LCOGT)
   - TRAPPIST
   - Exoplanet Watch (NASA citizen science)
   
3. **High-resolution imaging**
   - Speckle/AO to rule out blends

**Phase 3 verdict: Tools are ~70% there.**

The technical analysis is covered. What you need is:
- A compelling candidate
- A collaborator with telescope access
- A well-packaged "observer's brief"

---

## Summary Table

| Phase | Tools Available | What's Missing | Effort |
|-------|-----------------|----------------|--------|
| **1** | Lightkurve, TLS, batman, astroquery | Nothing | Ready now |
| **2** | eleanor, SHERLOCK, TRICERATOPS | ML is optional | 1-2 weeks to production |
| **3** | batman, juliet, TRICERATOPS | Telescope access, collaborator | Relationship-building |

---

## The Bottom Line

### What existing tools give you:

```
Phase 1: 100% ─────────────────────────── ✓ Complete
Phase 2:  95% ───────────────────────────  ✓ Complete (ML optional)
Phase 3:  70% ─────────────────────       ⚠️ Need collaborator
```

### The one thing you can't pip install:

**A collaborator with telescope time.**

When you have a candidate worth pursuing, you'll need to:
1. Write a concise observer's brief
2. Contact someone who can do the follow-up
3. Offer co-authorship in exchange

Options:
- Tweet it / post on exoplanet forums
- Email a professional astronomer directly
- Join Exoplanet Watch and use their network
- Apply for telescope time yourself (long process)

---

## Recommended Tool Stack (Minimal)

For your "find one planet" goal:

```python
# Phase 1 (Benchmarking)
lightkurve          # Data access
transitleastsquares # Detection
batman-package      # Modeling

# Phase 2 (Hunting)
eleanor             # FFI access (the key differentiator)
triceratops         # Validation

# Phase 3 (Publication)
juliet              # Complete fitting
astroplan           # Observability
# + a human collaborator
```

**Total unique packages: 7**
**Custom code needed: Workflow wrappers, benchmarking harness, reporting**

---

## What We Already Built

Our pipeline already wraps:
- ✅ Lightkurve (`fetch_lightcurve.py`)
- ✅ eleanor (`fetch_ffi.py`)
- ✅ TLS (`run_tls.py`)
- ✅ BLS (`run_bls.py`)
- ✅ SHERLOCK (`run_sherlock.py`)
- ✅ TRICERATOPS (`run_triceratops.py`)
- ✅ batman (`fit_transit.py`)
- ✅ Vetting checks (`vetting_checks.py`)
- ✅ Catalog crossmatch (`crossmatch.py`)

**We've integrated everything you need for Phases 1-2.**

Phase 3 is where human networking becomes essential.

---

## Action: Phase 1 First

Before anything else:

```bash
cd /Users/steveridder/Git/PlanetProspector
pip install -e ".[full]"
python benchmarks/run_benchmarks.py
```

This runs Phase 1. If we recover known planets reliably, the pipeline is "trusted."

Then we hunt.

