"""
Fetch Light Curve Tool

Retrieves processed TESS light curves via Lightkurve.
These are the "official" SPOC-processed light curves available for ~200k stars per sector.
"""

from typing import Any, List, Optional, Type
from pydantic import BaseModel, Field
import numpy as np

from ...engine import Tool, ToolMetadata


class FetchLightcurveInput(BaseModel):
    """Input schema for fetching a light curve."""
    
    tic_id: int = Field(..., description="TESS Input Catalog ID")
    sector: Optional[int] = Field(None, description="Specific sector (None = all available)")
    author: str = Field("SPOC", description="Pipeline author: SPOC, TESS-SPOC, QLP, etc.")
    exptime: Optional[int] = Field(None, description="Exposure time in seconds (120, 600, 1800)")
    flux_column: str = Field("pdcsap_flux", description="Which flux column to use")


class LightCurveData(BaseModel):
    """Standardized light curve output."""
    
    tic_id: int
    sectors: List[int]
    time: List[float]  # BJD - 2457000
    flux: List[float]  # Normalized
    flux_err: List[float]
    quality: List[int]
    
    class Config:
        arbitrary_types_allowed = True


class FetchLightcurveTool(Tool):
    """
    Fetch processed TESS light curves from MAST via Lightkurve.
    
    This tool retrieves the official SPOC-processed light curves,
    which are available for the ~200,000 brightest stars observed in each sector.
    
    For fainter stars or stars without official products, use FetchFFILightcurveTool.
    """
    
    @classmethod
    def get_metadata(cls) -> ToolMetadata:
        return ToolMetadata(
            fqtn="exoplanet.ingest.fetch_lightcurve",
            name="Fetch Light Curve",
            description="Retrieve processed TESS light curves via Lightkurve",
            version="1.0.0",
            tags=["ingest", "tess", "lightcurve"]
        )
    
    @classmethod
    def get_input_schema(cls) -> Type[BaseModel]:
        return FetchLightcurveInput
    
    def run(self, inputs: FetchLightcurveInput) -> LightCurveData:
        """
        Fetch and normalize a TESS light curve.
        
        Calls Lightkurve to download from MAST, then normalizes
        and packages into our standard format.
        """
        import lightkurve as lk
        
        # Search for available light curves
        search_result = lk.search_lightcurve(
            f"TIC {inputs.tic_id}",
            mission="TESS",
            sector=inputs.sector,
            author=inputs.author,
            exptime=inputs.exptime
        )
        
        if len(search_result) == 0:
            raise ValueError(
                f"No light curves found for TIC {inputs.tic_id} "
                f"(sector={inputs.sector}, author={inputs.author})"
            )
        
        # Download all matching light curves
        lc_collection = search_result.download_all()
        
        # Stitch together if multiple sectors
        if len(lc_collection) > 1:
            lc = lc_collection.stitch()
        else:
            lc = lc_collection[0]
        
        # Select flux column and clean
        lc = lc.select_flux(inputs.flux_column)
        lc = lc.remove_nans()
        lc = lc.normalize()
        
        # Extract sectors
        sectors = list(set([
            sr.mission[0].split()[-1]  # Extract sector number from mission string
            for sr in search_result
        ]))
        sectors = [int(s) for s in sectors if s.isdigit()]
        
        # Package into standard format
        return LightCurveData(
            tic_id=inputs.tic_id,
            sectors=sorted(sectors),
            time=lc.time.value.tolist(),
            flux=lc.flux.value.tolist(),
            flux_err=lc.flux_err.value.tolist() if lc.flux_err is not None else [0.0] * len(lc.time),
            quality=lc.quality.tolist() if hasattr(lc, 'quality') and lc.quality is not None else [0] * len(lc.time)
        )

