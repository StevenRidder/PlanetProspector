# 🌍 PlanetProspector

**Find exoplanets. Get credit. Make history.**

A workflow-engine-based pipeline for discovering exoplanets in TESS data.

## The Goal

Discover at least one new exoplanet and submit for official recognition.

## The Strategy

1. **SHERLOCK/TLS** for transit detection on TESS light curves
2. **eleanor** for FFI star access (millions of underserved targets)  
3. **TRICERATOPS** for statistical validation
4. **Workflow Engine** for clean orchestration
5. **Hunt in the edges**: faint stars, long periods, less competition

## Quick Start

```bash
# Install base dependencies
pip install -e .

# Or install everything
pip install -e ".[full]"

# Test the pipeline - re-detect a known planet
python examples/hello_planet.py
```

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Workflow Engine                           │
│                  engine.run_tool(FQTN, inputs)              │
└─────────────────────────────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        ▼                   ▼                   ▼
┌──────────────┐   ┌──────────────┐   ┌──────────────┐
│    Ingest    │   │    Search    │   │   Validate   │
├──────────────┤   ├──────────────┤   ├──────────────┤
│ • Lightkurve │   │ • TLS        │   │ • TRICERATOPS│
│ • eleanor    │   │ • BLS        │   │ • Vetting    │
│ • TIC search │   │ • SHERLOCK   │   │ • Crossmatch │
└──────────────┘   └──────────────┘   └──────────────┘
```

## Tools

All operations go through the workflow engine:

```python
from src.engine import get_engine
from src.tools import register_all_tools

engine = get_engine()
register_all_tools(engine.registry)

# Fetch a light curve
lc = engine.run_tool("exoplanet.ingest.fetch_lightcurve", {
    "tic_id": 150428135
})

# Search for transits
results = engine.run_tool("exoplanet.search.run_tls", {
    "time": lc.time,
    "flux": lc.flux,
    "period_min": 0.5,
    "period_max": 20.0
})

# Validate a candidate
validation = engine.run_tool("exoplanet.validate.run_triceratops", {
    "tic_id": 150428135,
    "sectors": [1, 2],
    "period": results.candidates[0].period,
    "epoch": results.candidates[0].epoch,
    "depth": results.candidates[0].depth,
    "duration": results.candidates[0].duration
})
```

## Tool Catalog

### Ingest
- `exoplanet.ingest.fetch_lightcurve` - Get SPOC light curves via Lightkurve
- `exoplanet.ingest.fetch_ffi_lightcurve` - Extract from FFIs via eleanor
- `exoplanet.ingest.search_targets` - Find stars in a region

### Search
- `exoplanet.search.run_tls` - Transit Least Squares search
- `exoplanet.search.run_bls` - Box Least Squares search  
- `exoplanet.search.run_sherlock` - Full SHERLOCK pipeline

### Validate
- `exoplanet.validate.vetting_checks` - Rule-based vetting
- `exoplanet.validate.crossmatch_catalogs` - Check known planets
- `exoplanet.validate.run_triceratops` - Statistical validation (FPP)

### Model
- `exoplanet.model.fit_transit` - Fit transit model with batman

## Workflows

Pre-built multi-step workflows:

```python
from src.workflows import scan_target_workflow, validate_candidate_workflow

# Scan a single target
result = scan_target_workflow(tic_id=150428135)

# Validate a candidate
validation = validate_candidate_workflow(
    tic_id=150428135,
    sectors=[1, 2],
    period=37.42,
    epoch=2458325.5,
    depth=0.0007,
    duration=0.15,
    time=lc.time,
    flux=lc.flux
)
```

## The Hunt

### Where to Look

1. **FFI Stars** - Millions of faint stars without official products
2. **Long Periods** - Multi-sector planets that need stitching
3. **Known Systems** - Search for additional planets around known hosts
4. **M-Dwarfs** - Easier to detect small planets

### Path to Discovery Credit

1. Find a signal with `run_tls`
2. Pass vetting with `vetting_checks`
3. Confirm novel with `crossmatch_catalogs`
4. Validate with `run_triceratops` (FPP < 1%)
5. Fit parameters with `fit_transit`
6. Write paper → Submit to journal → NASA Exoplanet Archive entry

## Documentation

- [DESIGN.md](docs/DESIGN.md) - Full architecture and strategy
- [RESOURCES.md](docs/RESOURCES.md) - Available tools and libraries
- [DECISION.md](docs/DECISION.md) - Strategic options
- [ARCHITECTURE_MAPPING.md](docs/ARCHITECTURE_MAPPING.md) - Vision to implementation

## Requirements

- Python 3.10+
- Core: lightkurve, transitleastsquares, astropy, astroquery
- Full: + eleanor, triceratops, batman-package, sherlockpipe

## License

MIT

---

*Let's find a planet.* 🚀

