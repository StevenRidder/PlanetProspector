"""
Validate Candidate Workflow

Complete workflow to validate a transit candidate.
"""

from typing import Any, Dict, List
from ..engine import get_engine


def validate_candidate_workflow(
    tic_id: int,
    sectors: List[int],
    period: float,
    epoch: float,
    depth: float,
    duration: float,
    time: List[float],
    flux: List[float],
    flux_err: List[float] = None,
    run_triceratops: bool = True
) -> Dict[str, Any]:
    """
    Validate a transit candidate through vetting and statistical validation.
    
    This workflow:
    1. Runs rule-based vetting checks
    2. Crossmatches against known planet catalogs
    3. Runs TRICERATOPS for statistical validation (optional)
    4. Returns comprehensive validation report
    
    Args:
        tic_id: TESS Input Catalog ID
        sectors: Sectors with data
        period: Orbital period (days)
        epoch: Transit epoch
        depth: Transit depth (fractional)
        duration: Transit duration (days)
        time: Time array
        flux: Flux array
        flux_err: Flux error array
        run_triceratops: Whether to run TRICERATOPS (slower but definitive)
        
    Returns:
        Validation report with recommendations
    """
    engine = get_engine()
    
    results = {
        "tic_id": tic_id,
        "period": period,
        "depth_ppm": depth * 1e6
    }
    
    # Step 1: Rule-based vetting
    vetting_result = engine.run_tool(
        "exoplanet.validate.vetting_checks",
        {
            "time": time,
            "flux": flux,
            "period": period,
            "epoch": epoch,
            "depth": depth,
            "duration": duration
        }
    )
    results["vetting"] = {
        "passed_all": vetting_result.passed_all,
        "checks": [c.dict() for c in vetting_result.checks],
        "recommendation": vetting_result.recommendation
    }
    
    # Step 2: Catalog crossmatch
    crossmatch_result = engine.run_tool(
        "exoplanet.validate.crossmatch_catalogs",
        {
            "tic_id": tic_id,
            "period": period
        }
    )
    results["crossmatch"] = {
        "is_known": crossmatch_result.is_known,
        "known_planets": [p.dict() for p in crossmatch_result.known_planets],
        "recommendation": crossmatch_result.recommendation
    }
    
    # Step 3: TRICERATOPS (if requested and vetting passed)
    if run_triceratops and vetting_result.passed_all and not crossmatch_result.is_known:
        triceratops_result = engine.run_tool(
            "exoplanet.validate.run_triceratops",
            {
                "tic_id": tic_id,
                "sectors": sectors,
                "period": period,
                "epoch": epoch,
                "depth": depth,
                "duration": duration,
                "time": time,
                "flux": flux,
                "flux_err": flux_err
            }
        )
        results["triceratops"] = {
            "fpp": triceratops_result.fpp,
            "planet_probability": triceratops_result.planet_probability,
            "is_validated": triceratops_result.is_validated,
            "status": triceratops_result.validation_status,
            "notes": triceratops_result.notes
        }
    
    # Generate overall recommendation
    if crossmatch_result.is_known:
        results["overall_status"] = "known"
        results["recommendation"] = "This target already has known planets. Check if signal is new."
    elif not vetting_result.passed_all:
        results["overall_status"] = "failed_vetting"
        results["recommendation"] = f"Failed vetting. {vetting_result.recommendation}"
    elif run_triceratops and "triceratops" in results:
        if results["triceratops"]["is_validated"]:
            results["overall_status"] = "validated"
            results["recommendation"] = "STATISTICALLY VALIDATED! FPP < 1%. Ready for paper."
        else:
            results["overall_status"] = results["triceratops"]["status"]
            results["recommendation"] = f"FPP = {results['triceratops']['fpp']:.2%}. {results['triceratops']['notes'][0]}"
    else:
        results["overall_status"] = "pending_validation"
        results["recommendation"] = "Passed vetting. Run TRICERATOPS for statistical validation."
    
    return results

