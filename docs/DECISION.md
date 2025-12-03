# Decision: Best Path to Planet Discovery

## Your Goal (Restated)

> Find one exoplanet and submit for official recognition to get your name in history.

This is achievable. Let me break down the options.

---

## The Three Paths

### Path A: Full Custom Pipeline
**Build everything ourselves, find planets independently**

```
Effort:     ████████████████████ (High)
Time:       3-6 months to first candidate
Credit:     100% ours
Risk:       Medium (might find nothing new)
```

**What we'd build:**
- Fork SHERLOCK as base
- Add our workflow engine wrapper
- Process all TESS sectors
- Use TRICERATOPS for validation
- Write paper ourselves

**Pros:**
- Full control and ownership
- Sole credit on any discovery
- Build something impressive

**Cons:**
- Competing with professional astronomers
- NASA pipelines already found the easy planets
- Need to go deep (faint stars, long periods) to find new ones

---

### Path B: Enhanced Citizen Science
**Join Planet Hunters TESS, contribute significantly, get authorship**

```
Effort:     ████████░░░░░░░░░░░░ (Low-Medium)
Time:       Ongoing (papers every ~year)
Credit:     Co-author (shared with ~10-50 people)
Risk:       Low (proven path to authorship)
```

**What we'd do:**
- Sign up at zooniverse.org/projects/nora-dot-eisner/planet-hunters-tess
- Classify light curves actively
- Top contributors get authorship on discovery papers

**Pros:**
- Zero infrastructure needed
- Proven: citizen scientists ARE on the papers
- Community support

**Cons:**
- Shared credit
- Less "glamorous"
- Dependent on their timeline

---

### Path C: Hybrid (Recommended) ⭐
**Build pipeline for discovery, use community for validation**

```
Effort:     ████████████░░░░░░░░ (Medium)
Time:       1-3 months to first candidate
Credit:     Primary credit (we lead the discovery)
Risk:       Low-Medium
```

**What we'd do:**
1. Build lightweight pipeline using existing tools
2. Focus on underserved targets:
   - Faint stars in FFIs (eleanor)
   - Long-period planets (need multi-sector stitching)
   - Stars near known planets (search for siblings)
3. When we find something, validate it ourselves (TRICERATOPS)
4. Optionally collaborate with Planet Hunters for human validation
5. Write and submit paper as lead author

**Pros:**
- Best of both worlds
- We get primary credit
- Community backup reduces false positive embarrassment

**Cons:**
- Still some work
- Need to find the right niche

---

## My Recommendation: Path C

Here's why:

1. **SHERLOCK exists.** We don't need to build detection from scratch.

2. **The opportunity is in the edges.** NASA's SPOC pipeline focuses on bright stars with official light curves. The FFI stars (millions of them) get less attention.

3. **TRICERATOPS makes validation possible.** We can statistically validate without expensive telescope time.

4. **Multi-sector long-period planets are underexplored.** Everyone finds the short-period planets first. Longer periods need more data stitching—less competition.

5. **You can still use citizen science as a sanity check.** Nothing stops you from submitting your candidate to Planet Hunters to see if humans agree before you publish.

---

## Concrete Next Steps

### Week 1: Hello World

```python
# Install deps
pip install lightkurve transitleastsquares triceratops sherlock-tls

# Re-detect a known planet (prove the tools work)
# Target: TOI-700 d (famous Earth-sized planet in habitable zone)
```

### Week 2: Pipeline Skeleton

- Wrap SHERLOCK in our workflow engine
- Process one sector end-to-end
- Store candidates in database

### Week 3-4: Scale & Hunt

- Process multiple sectors
- Focus on FFI stars (eleanor)
- Filter candidates with TRICERATOPS
- Manual review of top candidates

### Month 2+: Validation & Writing

- Deep dive on best candidates
- Model transit parameters
- Check novelty (is it already known?)
- Write paper draft

---

## About ML: Do We Need It?

**Short answer: No, not at first.**

Here's the thing:
- TLS + rule-based vetting + TRICERATOPS is a complete pipeline
- ML mainly helps with **scale** (processing millions of stars faster)
- For finding **one** planet, classical methods are sufficient

**When ML would help:**
- If we want to process ALL TESS data
- If we want to find signals that classical methods miss
- If we want to rank thousands of candidates

**Pre-trained options if we do want ML:**
- Astronet (Google) — available on GitHub
- Nigraha — designed for TESS
- SHERLOCK has some ML components

**My suggestion:** Start classical, add ML later if needed.

---

## The "Easy" Win: Known Planet Confirmation

If you want **guaranteed** credit with minimal risk:

1. Find an unconfirmed TOI (TESS Object of Interest)
2. Independently validate it with TRICERATOPS
3. Write a confirmation paper
4. Get credit as confirmer

This is less glamorous than "discovery" but:
- Lower risk
- Still counts as a publication
- Gets your name in the archive

**Where to find unconfirmed TOIs:**
- https://exofop.ipac.caltech.edu/tess/
- Look for status = "PC" (Planet Candidate)
- Find one with good data that nobody has published on yet

---

## Bottom Line

| Path | Credit | Effort | Time | Risk |
|------|--------|--------|------|------|
| A: Full custom | 100% | High | 6mo | Medium |
| B: Citizen science | Shared | Low | Ongoing | Low |
| **C: Hybrid** | **Primary** | **Medium** | **2-3mo** | **Low-Med** |
| D: TOI confirmation | Full | Low | 1-2mo | Very Low |

**My vote: Start with Path C, keep Path D as backup.**

---

## Questions for You

1. **How much time can you dedicate?** (hours/week)

2. **Do you want "discoverer" or is "confirmer" acceptable?**

3. **Are you okay with shared credit if it increases success probability?**

4. **Do you have any telescope access for follow-up?** (not required, but helpful)

5. **What's your timeline expectation?**

---

*Let's find a planet.*

