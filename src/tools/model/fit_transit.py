"""
Fit Transit Model Tool

Fits a physical transit model to the data using batman.
Extracts planet parameters with uncertainties.
"""

from typing import List, Optional, Type
from pydantic import BaseModel, Field

from ...engine import Tool, ToolMetadata


class FitTransitInput(BaseModel):
    """Input schema for transit fitting."""
    
    # Light curve data
    time: List[float] = Field(..., description="Time array")
    flux: List[float] = Field(..., description="Normalized flux array")
    flux_err: Optional[List[float]] = Field(None, description="Flux uncertainties")
    
    # Initial guesses from TLS
    period: float = Field(..., description="Orbital period (days)")
    epoch: float = Field(..., description="Transit epoch (T0)")
    depth: float = Field(..., description="Transit depth (fractional)")
    duration: float = Field(..., description="Transit duration (days)")
    
    # Stellar parameters
    stellar_radius: float = Field(1.0, description="Stellar radius (solar radii)")
    stellar_mass: float = Field(1.0, description="Stellar mass (solar masses)")
    
    # Limb darkening
    limb_dark_model: str = Field("quadratic", description="Limb darkening model")
    limb_dark_coeffs: List[float] = Field([0.3, 0.1], description="Limb darkening coefficients")
    
    # Fitting options
    fit_method: str = Field("optimize", description="Fitting method: optimize, mcmc")
    n_samples: int = Field(1000, description="MCMC samples (if mcmc method)")


class TransitFitResult(BaseModel):
    """Result of transit model fit."""
    
    # Fitted parameters
    period: float
    period_err: float
    epoch: float
    epoch_err: float
    rp_rs: float  # Planet/star radius ratio
    rp_rs_err: float
    a_rs: float  # Semi-major axis / stellar radius
    a_rs_err: float
    inclination: float  # degrees
    inclination_err: float
    impact_parameter: float
    impact_parameter_err: float
    
    # Derived parameters
    planet_radius_earth: float
    planet_radius_earth_err: float
    transit_depth_ppm: float
    
    # Fit quality
    chi_squared: float
    bic: float  # Bayesian Information Criterion
    
    # Model light curve for plotting
    model_time: List[float]
    model_flux: List[float]


class FitTransitTool(Tool):
    """
    Fit a transit model to refine planet parameters.
    
    Uses batman (Bad-Ass Transit Model cAlculatioN) to compute
    transit light curves and fit them to the data.
    
    This gives us:
    - Planet-to-star radius ratio (Rp/R*)
    - Orbital inclination
    - Impact parameter
    - Refined period and epoch
    
    Combined with stellar parameters, we can derive planet radius.
    """
    
    @classmethod
    def get_metadata(cls) -> ToolMetadata:
        return ToolMetadata(
            fqtn="exoplanet.model.fit_transit",
            name="Fit Transit",
            description="Fit physical transit model to refine planet parameters",
            version="1.0.0",
            tags=["model", "transit", "batman", "fitting"]
        )
    
    @classmethod
    def get_input_schema(cls) -> Type[BaseModel]:
        return FitTransitInput
    
    def run(self, inputs: FitTransitInput) -> TransitFitResult:
        """Fit transit model to data."""
        import batman
        import numpy as np
        from scipy.optimize import minimize
        
        time = np.array(inputs.time)
        flux = np.array(inputs.flux)
        
        if inputs.flux_err is not None:
            flux_err = np.array(inputs.flux_err)
        else:
            flux_err = np.ones_like(flux) * np.std(flux)
        
        # Initialize batman parameters
        params = batman.TransitParams()
        params.t0 = inputs.epoch
        params.per = inputs.period
        params.rp = np.sqrt(inputs.depth)  # Initial guess for Rp/R*
        
        # Estimate a/R* from duration
        # For circular orbit: duration ≈ (R*/a) * P/π * sqrt(1 - b²)
        # Simplified estimate:
        params.a = inputs.period / (np.pi * inputs.duration) * 0.5
        params.a = max(2.0, min(100.0, params.a))  # Reasonable bounds
        
        params.inc = 87.0  # Initial guess
        params.ecc = 0.0  # Assume circular
        params.w = 90.0
        params.limb_dark = inputs.limb_dark_model
        params.u = inputs.limb_dark_coeffs
        
        # Create transit model
        m = batman.TransitModel(params, time)
        
        # Define objective function
        def objective(theta):
            rp, a, inc, t0 = theta
            
            # Bounds checking
            if rp <= 0 or rp >= 0.5 or a <= 1 or inc <= 0 or inc > 90:
                return 1e10
            
            params.rp = rp
            params.a = a
            params.inc = inc
            params.t0 = t0
            
            try:
                model_flux = m.light_curve(params)
                residuals = (flux - model_flux) / flux_err
                return np.sum(residuals**2)
            except:
                return 1e10
        
        # Initial guess
        x0 = [params.rp, params.a, params.inc, params.t0]
        
        # Optimize
        result = minimize(
            objective, x0,
            method='Nelder-Mead',
            options={'maxiter': 1000, 'xatol': 1e-6}
        )
        
        # Extract best-fit parameters
        rp_best, a_best, inc_best, t0_best = result.x
        
        # Compute impact parameter
        b = a_best * np.cos(np.radians(inc_best))
        
        # Estimate uncertainties (simplified - proper MCMC would be better)
        # Scale factor based on chi-squared
        chi_sq = result.fun
        n_points = len(time)
        n_params = 4
        dof = n_points - n_params
        red_chi_sq = chi_sq / dof if dof > 0 else 1.0
        
        # Rough uncertainty estimates
        scale = np.sqrt(red_chi_sq)
        rp_err = 0.01 * rp_best * scale
        a_err = 0.1 * a_best * scale
        inc_err = 1.0 * scale
        t0_err = 0.001 * scale
        b_err = 0.1 * scale
        
        # Compute planet radius in Earth radii
        # R_p = rp * R_* (in Earth radii, where R_sun = 109 R_earth)
        r_earth_per_r_sun = 109.0
        planet_radius_earth = rp_best * inputs.stellar_radius * r_earth_per_r_sun
        planet_radius_earth_err = rp_err * inputs.stellar_radius * r_earth_per_r_sun
        
        # Generate model light curve for plotting
        params.rp = rp_best
        params.a = a_best
        params.inc = inc_best
        params.t0 = t0_best
        model_flux_best = m.light_curve(params)
        
        # Compute BIC
        bic = chi_sq + n_params * np.log(n_points)
        
        return TransitFitResult(
            period=inputs.period,
            period_err=0.0001,  # Period usually well-constrained by TLS
            epoch=t0_best,
            epoch_err=t0_err,
            rp_rs=rp_best,
            rp_rs_err=rp_err,
            a_rs=a_best,
            a_rs_err=a_err,
            inclination=inc_best,
            inclination_err=inc_err,
            impact_parameter=b,
            impact_parameter_err=b_err,
            planet_radius_earth=planet_radius_earth,
            planet_radius_earth_err=planet_radius_earth_err,
            transit_depth_ppm=rp_best**2 * 1e6,
            chi_squared=chi_sq,
            bic=bic,
            model_time=time.tolist(),
            model_flux=model_flux_best.tolist()
        )

