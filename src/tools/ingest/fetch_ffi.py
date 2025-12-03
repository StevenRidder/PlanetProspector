"""
Fetch FFI Light Curve Tool

Extracts light curves from TESS Full Frame Images using eleanor.
This enables access to millions of stars that don't have official SPOC products.
"""

from typing import List, Optional, Type
from pydantic import BaseModel, Field

from ...engine import Tool, ToolMetadata
from .fetch_lightcurve import LightCurveData


class FetchFFIInput(BaseModel):
    """Input schema for FFI light curve extraction."""
    
    tic_id: Optional[int] = Field(None, description="TESS Input Catalog ID")
    ra: Optional[float] = Field(None, description="Right Ascension in degrees")
    dec: Optional[float] = Field(None, description="Declination in degrees")
    sector: int = Field(..., description="TESS sector number")
    aperture: str = Field("pipeline", description="Aperture type: pipeline, small, large, custom")
    regressors: str = Field("corner", description="Systematics regressors: corner, row, column, all")
    
    def model_post_init(self, __context):
        if self.tic_id is None and (self.ra is None or self.dec is None):
            raise ValueError("Either tic_id or (ra, dec) must be provided")


class FetchFFILightcurveTool(Tool):
    """
    Extract light curves from TESS Full Frame Images using eleanor.
    
    This is the key tool for accessing the "edges" - the millions of fainter
    stars that don't have official SPOC light curves. These targets have
    less competition from professional pipelines.
    
    eleanor performs:
    - Target pixel file extraction from FFIs
    - Background subtraction
    - Aperture photometry
    - Systematics correction using PCA
    """
    
    @classmethod
    def get_metadata(cls) -> ToolMetadata:
        return ToolMetadata(
            fqtn="exoplanet.ingest.fetch_ffi_lightcurve",
            name="Fetch FFI Light Curve",
            description="Extract light curves from TESS FFIs using eleanor",
            version="1.0.0",
            tags=["ingest", "tess", "ffi", "eleanor"]
        )
    
    @classmethod
    def get_input_schema(cls) -> Type[BaseModel]:
        return FetchFFIInput
    
    def run(self, inputs: FetchFFIInput) -> LightCurveData:
        """
        Extract a light curve from TESS FFI data.
        
        Uses eleanor to download FFI cutouts and perform
        aperture photometry with systematics correction.
        """
        import eleanor
        import numpy as np
        
        # Create source object
        if inputs.tic_id is not None:
            star = eleanor.Source(tic=inputs.tic_id, sector=inputs.sector)
        else:
            star = eleanor.Source(
                coords=(inputs.ra, inputs.dec),
                sector=inputs.sector
            )
        
        # Extract target data with systematics correction
        data = eleanor.TargetData(
            star,
            height=15,  # Pixel cutout size
            width=15,
            bkg_size=31,
            regressors=inputs.regressors
        )
        
        # Get corrected flux
        time = data.time
        
        # Choose flux based on aperture
        if inputs.aperture == "pipeline":
            flux = data.corr_flux  # Systematics-corrected
        elif inputs.aperture == "raw":
            flux = data.raw_flux
        else:
            flux = data.corr_flux
        
        # Clean up NaNs and normalize
        mask = np.isfinite(flux) & np.isfinite(time)
        time = time[mask]
        flux = flux[mask]
        
        # Normalize
        median_flux = np.median(flux)
        flux = flux / median_flux
        
        # Estimate errors (simple approximation)
        flux_err = np.ones_like(flux) * np.std(flux) / np.sqrt(len(flux))
        
        # Get TIC ID from star object
        tic_id = inputs.tic_id or int(star.tic)
        
        return LightCurveData(
            tic_id=tic_id,
            sectors=[inputs.sector],
            time=time.tolist(),
            flux=flux.tolist(),
            flux_err=flux_err.tolist(),
            quality=[0] * len(time)  # eleanor doesn't provide quality flags
        )

