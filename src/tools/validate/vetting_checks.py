"""
Vetting Checks Tool

Rule-based vetting checks to filter out obvious false positives
before running the more expensive TRICERATOPS validation.
"""

from typing import List, Optional, Type
from pydantic import BaseModel, Field

from ...engine import Tool, ToolMetadata


class VettingChecksInput(BaseModel):
    """Input schema for vetting checks."""
    
    # Light curve data
    time: List[float] = Field(..., description="Time array")
    flux: List[float] = Field(..., description="Flux array")
    
    # Transit parameters
    period: float = Field(..., description="Orbital period in days")
    epoch: float = Field(..., description="Transit epoch")
    depth: float = Field(..., description="Transit depth (fractional)")
    duration: float = Field(..., description="Transit duration in days")
    
    # Thresholds
    odd_even_threshold: float = Field(0.1, description="Max allowed odd/even depth difference")
    secondary_depth_max: float = Field(0.1, description="Max secondary eclipse as fraction of primary")
    v_shape_threshold: float = Field(0.5, description="V-shape index threshold")


class VettingResult(BaseModel):
    """Result of a single vetting check."""
    
    check_name: str
    passed: bool
    value: float
    threshold: float
    description: str


class VettingChecksOutput(BaseModel):
    """Output from vetting checks."""
    
    passed_all: bool
    checks: List[VettingResult]
    recommendation: str


class VettingChecksTool(Tool):
    """
    Run rule-based vetting checks on a transit candidate.
    
    These are quick sanity checks that catch obvious false positives:
    
    1. Odd/Even Test: Compare depths of odd vs even transits.
       Eclipsing binaries often show different depths.
    
    2. Secondary Eclipse: Search for a dip at phase 0.5.
       Strong secondary suggests self-luminous companion (star, not planet).
    
    3. V-Shape Test: Check transit shape.
       Grazing eclipsing binaries produce V-shaped events.
    
    4. Duration Consistency: Check if duration is physical.
       Very short or very long durations may indicate systematics.
    """
    
    @classmethod
    def get_metadata(cls) -> ToolMetadata:
        return ToolMetadata(
            fqtn="exoplanet.validate.vetting_checks",
            name="Vetting Checks",
            description="Rule-based vetting checks for transit candidates",
            version="1.0.0",
            tags=["validate", "vetting", "false_positive"]
        )
    
    @classmethod
    def get_input_schema(cls) -> Type[BaseModel]:
        return VettingChecksInput
    
    def run(self, inputs: VettingChecksInput) -> VettingChecksOutput:
        """Execute vetting checks."""
        import numpy as np
        
        time = np.array(inputs.time)
        flux = np.array(inputs.flux)
        
        checks = []
        
        # 1. Odd/Even Test
        odd_even_result = self._odd_even_test(
            time, flux, inputs.period, inputs.epoch, inputs.duration,
            inputs.odd_even_threshold
        )
        checks.append(odd_even_result)
        
        # 2. Secondary Eclipse Test
        secondary_result = self._secondary_eclipse_test(
            time, flux, inputs.period, inputs.epoch, inputs.depth,
            inputs.secondary_depth_max
        )
        checks.append(secondary_result)
        
        # 3. V-Shape Test
        vshape_result = self._v_shape_test(
            time, flux, inputs.period, inputs.epoch, inputs.duration,
            inputs.v_shape_threshold
        )
        checks.append(vshape_result)
        
        # 4. Duration Consistency
        duration_result = self._duration_check(inputs.period, inputs.duration)
        checks.append(duration_result)
        
        # Overall result
        passed_all = all(c.passed for c in checks)
        
        # Generate recommendation
        failed_checks = [c.check_name for c in checks if not c.passed]
        if passed_all:
            recommendation = "All vetting checks passed. Proceed to TRICERATOPS validation."
        elif len(failed_checks) == 1:
            recommendation = f"Failed {failed_checks[0]}. Review manually before validation."
        else:
            recommendation = f"Failed multiple checks ({', '.join(failed_checks)}). Likely false positive."
        
        return VettingChecksOutput(
            passed_all=passed_all,
            checks=checks,
            recommendation=recommendation
        )
    
    def _odd_even_test(self, time, flux, period, epoch, duration, threshold):
        """Compare odd vs even transit depths."""
        import numpy as np
        
        # Fold light curve
        phase = ((time - epoch) % period) / period
        phase[phase > 0.5] -= 1
        
        # Find in-transit points
        transit_half_phase = (duration / period) / 2
        in_transit = np.abs(phase) < transit_half_phase
        
        if np.sum(in_transit) < 4:
            return VettingResult(
                check_name="odd_even",
                passed=True,  # Can't test, assume pass
                value=0.0,
                threshold=threshold,
                description="Insufficient transits for odd/even test"
            )
        
        # Separate odd and even transits
        transit_number = np.floor((time - epoch) / period).astype(int)
        odd_mask = in_transit & (transit_number % 2 == 1)
        even_mask = in_transit & (transit_number % 2 == 0)
        
        if np.sum(odd_mask) < 2 or np.sum(even_mask) < 2:
            return VettingResult(
                check_name="odd_even",
                passed=True,
                value=0.0,
                threshold=threshold,
                description="Insufficient data for odd/even comparison"
            )
        
        odd_depth = 1 - np.median(flux[odd_mask])
        even_depth = 1 - np.median(flux[even_mask])
        
        diff = abs(odd_depth - even_depth) / max(odd_depth, even_depth)
        passed = diff < threshold
        
        return VettingResult(
            check_name="odd_even",
            passed=passed,
            value=diff,
            threshold=threshold,
            description=f"Odd/even depth difference: {diff:.3f} (threshold: {threshold})"
        )
    
    def _secondary_eclipse_test(self, time, flux, period, epoch, depth, max_secondary):
        """Search for secondary eclipse at phase 0.5."""
        import numpy as np
        
        # Fold at phase 0.5
        secondary_epoch = epoch + period / 2
        phase = ((time - secondary_epoch) % period) / period
        phase[phase > 0.5] -= 1
        
        # Search for dip near phase 0
        near_secondary = np.abs(phase) < 0.05
        
        if np.sum(near_secondary) < 5:
            return VettingResult(
                check_name="secondary_eclipse",
                passed=True,
                value=0.0,
                threshold=max_secondary,
                description="Insufficient data near secondary phase"
            )
        
        secondary_depth = 1 - np.median(flux[near_secondary])
        ratio = secondary_depth / depth if depth > 0 else 0
        passed = ratio < max_secondary
        
        return VettingResult(
            check_name="secondary_eclipse",
            passed=passed,
            value=ratio,
            threshold=max_secondary,
            description=f"Secondary/primary depth ratio: {ratio:.3f} (threshold: {max_secondary})"
        )
    
    def _v_shape_test(self, time, flux, period, epoch, duration, threshold):
        """Check for V-shaped transit (grazing binary indicator)."""
        import numpy as np
        
        # Fold light curve
        phase = ((time - epoch) % period) / period
        phase[phase > 0.5] -= 1
        
        # Find in-transit points
        transit_half_phase = (duration / period) / 2
        in_transit = np.abs(phase) < transit_half_phase
        
        if np.sum(in_transit) < 10:
            return VettingResult(
                check_name="v_shape",
                passed=True,
                value=0.0,
                threshold=threshold,
                description="Insufficient in-transit points for V-shape test"
            )
        
        # Calculate V-shape index
        # A V-shape has minimum at center, linear increase to edges
        # A U-shape has flat bottom
        in_transit_phase = phase[in_transit]
        in_transit_flux = flux[in_transit]
        
        # Normalize phase to [-1, 1] within transit
        norm_phase = in_transit_phase / transit_half_phase
        
        # Fit linear model to each half
        left_mask = norm_phase < 0
        right_mask = norm_phase > 0
        
        if np.sum(left_mask) < 3 or np.sum(right_mask) < 3:
            return VettingResult(
                check_name="v_shape",
                passed=True,
                value=0.0,
                threshold=threshold,
                description="Insufficient points per transit half"
            )
        
        # Simple V-shape metric: correlation of |phase| with flux
        v_shape_index = np.corrcoef(np.abs(norm_phase), in_transit_flux)[0, 1]
        v_shape_index = abs(v_shape_index) if not np.isnan(v_shape_index) else 0
        
        passed = v_shape_index < threshold
        
        return VettingResult(
            check_name="v_shape",
            passed=passed,
            value=v_shape_index,
            threshold=threshold,
            description=f"V-shape index: {v_shape_index:.3f} (threshold: {threshold})"
        )
    
    def _duration_check(self, period, duration):
        """Check if transit duration is physically plausible."""
        # Duration should typically be 1-10% of period for planets
        ratio = duration / period
        
        passed = 0.005 < ratio < 0.15
        
        return VettingResult(
            check_name="duration_consistency",
            passed=passed,
            value=ratio,
            threshold=0.15,
            description=f"Duration/period ratio: {ratio:.4f} (expected: 0.005-0.15)"
        )

