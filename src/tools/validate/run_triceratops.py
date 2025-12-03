"""
TRICERATOPS Validation Tool

Calculates the False Positive Probability (FPP) for a transit candidate.
This is the key tool for statistically validating planet candidates
without requiring expensive follow-up observations.

If FPP < 0.01 (1%), the candidate can be considered statistically validated.
"""

from typing import List, Optional, Type
from pydantic import BaseModel, Field

from ...engine import Tool, ToolMetadata


class RunTRICERATOPSInput(BaseModel):
    """Input schema for TRICERATOPS validation."""
    
    tic_id: int = Field(..., description="TESS Input Catalog ID")
    sectors: List[int] = Field(..., description="TESS sectors with data")
    
    # Transit parameters
    period: float = Field(..., description="Orbital period in days")
    epoch: float = Field(..., description="Transit epoch (T0)")
    depth: float = Field(..., description="Transit depth (fractional, e.g., 0.001)")
    duration: float = Field(..., description="Transit duration in days")
    
    # Light curve (optional, for more accurate calculation)
    time: Optional[List[float]] = Field(None, description="Time array")
    flux: Optional[List[float]] = Field(None, description="Flux array")
    flux_err: Optional[List[float]] = Field(None, description="Flux error array")
    
    # Configuration
    n_simulations: int = Field(1000, description="Number of Monte Carlo simulations")
    contrast_curve_file: Optional[str] = Field(None, description="Path to contrast curve file")


class TRICERATOPSScenario(BaseModel):
    """Probability for a specific false positive scenario."""
    
    scenario: str  # e.g., "TP" (true planet), "EB", "BEB", etc.
    probability: float
    description: str


class RunTRICERATOPSOutput(BaseModel):
    """Output from TRICERATOPS validation."""
    
    tic_id: int
    
    # Main results
    fpp: float  # Total False Positive Probability
    nfpp: float  # Nearby False Positive Probability
    planet_probability: float  # Probability of being a true planet
    
    # Detailed scenario probabilities
    scenarios: List[TRICERATOPSScenario]
    
    # Validation result
    is_validated: bool  # True if FPP < 0.01
    validation_status: str  # "validated", "likely_planet", "ambiguous", "likely_fp"
    
    # Notes
    notes: List[str]


class RunTRICERATOPSTool(Tool):
    """
    Run TRICERATOPS to calculate False Positive Probability.
    
    TRICERATOPS (Tool for Rating Interesting Candidate Exoplanets and
    Reliability Analysis of Transits Originating from Proximate Stars)
    calculates the probability that a transit signal is:
    
    - TP: True transiting planet
    - EB: Eclipsing binary (target star)
    - EBx2P: EB with twice the period
    - BEB: Background eclipsing binary
    - BEBx2P: BEB with twice the period
    - NEB: Nearby eclipsing binary
    - NEBx2P: NEB with twice the period
    - NTP: Nearby transiting planet (blended)
    
    A candidate with FPP < 0.01 (1%) is considered "statistically validated"
    and can be published as a confirmed planet without RV follow-up.
    
    GitHub: https://github.com/stevengiacalone/triceratops
    """
    
    @classmethod
    def get_metadata(cls) -> ToolMetadata:
        return ToolMetadata(
            fqtn="exoplanet.validate.run_triceratops",
            name="Run TRICERATOPS",
            description="Calculate False Positive Probability for transit candidate",
            version="1.0.0",
            tags=["validate", "triceratops", "fpp", "planet"]
        )
    
    @classmethod
    def get_input_schema(cls) -> Type[BaseModel]:
        return RunTRICERATOPSInput
    
    def run(self, inputs: RunTRICERATOPSInput) -> RunTRICERATOPSOutput:
        """
        Calculate FPP using TRICERATOPS.
        """
        try:
            import triceratops.triceratops as tr
        except ImportError:
            raise ImportError(
                "TRICERATOPS not installed. Install with: pip install triceratops"
            )
        
        import numpy as np
        
        # Create TRICERATOPS target object
        target = tr.target(ID=inputs.tic_id, sectors=inputs.sectors)
        
        # Calculate probabilities
        if inputs.time is not None and inputs.flux is not None:
            # Use provided light curve
            target.calc_probs(
                time=np.array(inputs.time),
                flux_0=np.array(inputs.flux),
                flux_err_0=np.array(inputs.flux_err) if inputs.flux_err else None,
                period=inputs.period,
                epoch=inputs.epoch,
                depth=inputs.depth,
                duration=inputs.duration,
                N=inputs.n_simulations
            )
        else:
            # TRICERATOPS will fetch the light curve
            target.calc_probs(
                period=inputs.period,
                epoch=inputs.epoch,
                depth=inputs.depth,
                duration=inputs.duration,
                N=inputs.n_simulations
            )
        
        # Extract results
        fpp = float(target.FPP)
        nfpp = float(target.NFPP)
        
        # Calculate planet probability
        planet_prob = 1.0 - fpp
        
        # Build scenario list
        scenarios = []
        scenario_descriptions = {
            'TP': 'True transiting planet around target star',
            'EB': 'Eclipsing binary (target is the binary)',
            'EBx2P': 'Eclipsing binary at twice the orbital period',
            'BEB': 'Background eclipsing binary',
            'BEBx2P': 'Background eclipsing binary at twice the period',
            'NEB': 'Nearby star is an eclipsing binary',
            'NEBx2P': 'Nearby eclipsing binary at twice the period',
            'NTP': 'Nearby star hosts a transiting planet (blended)',
        }
        
        for scenario_name, prob in target.probs.items():
            scenarios.append(TRICERATOPSScenario(
                scenario=scenario_name,
                probability=float(prob),
                description=scenario_descriptions.get(scenario_name, scenario_name)
            ))
        
        # Sort by probability
        scenarios.sort(key=lambda x: x.probability, reverse=True)
        
        # Determine validation status
        if fpp < 0.01:
            validation_status = "validated"
            is_validated = True
        elif fpp < 0.05:
            validation_status = "likely_planet"
            is_validated = False
        elif fpp < 0.5:
            validation_status = "ambiguous"
            is_validated = False
        else:
            validation_status = "likely_fp"
            is_validated = False
        
        # Generate notes
        notes = []
        if is_validated:
            notes.append(f"FPP = {fpp:.4f} < 0.01: Candidate is STATISTICALLY VALIDATED")
        else:
            notes.append(f"FPP = {fpp:.4f}: Additional vetting recommended")
        
        if nfpp > 0.1:
            notes.append(f"High NFPP ({nfpp:.2f}): Check for nearby contaminating sources")
        
        # Identify dominant false positive scenario if not a planet
        if fpp > 0.01 and scenarios:
            top_fp = [s for s in scenarios if s.scenario != 'TP'][0] if len(scenarios) > 1 else None
            if top_fp and top_fp.probability > 0.1:
                notes.append(f"Most likely FP scenario: {top_fp.scenario} ({top_fp.probability:.2%})")
        
        return RunTRICERATOPSOutput(
            tic_id=inputs.tic_id,
            fpp=fpp,
            nfpp=nfpp,
            planet_probability=planet_prob,
            scenarios=scenarios,
            is_validated=is_validated,
            validation_status=validation_status,
            notes=notes
        )

