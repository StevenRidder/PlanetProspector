"""
Search Targets Tool

Find stars in a region of sky that are observable by TESS.
Useful for building target lists to scan.
"""

from typing import List, Optional, Type
from pydantic import BaseModel, Field

from ...engine import Tool, ToolMetadata


class SearchTargetsInput(BaseModel):
    """Input schema for target search."""
    
    ra: float = Field(..., description="Right Ascension center in degrees")
    dec: float = Field(..., description="Declination center in degrees")
    radius: float = Field(1.0, description="Search radius in degrees")
    sector: Optional[int] = Field(None, description="Filter by TESS sector")
    mag_min: float = Field(6.0, description="Minimum TESS magnitude")
    mag_max: float = Field(16.0, description="Maximum TESS magnitude")
    limit: int = Field(1000, description="Maximum number of results")


class TargetInfo(BaseModel):
    """Information about a potential target."""
    
    tic_id: int
    ra: float
    dec: float
    tmag: float  # TESS magnitude
    teff: Optional[float] = None  # Effective temperature
    radius: Optional[float] = None  # Stellar radius in solar radii
    mass: Optional[float] = None  # Stellar mass in solar masses
    distance: Optional[float] = None  # Distance in parsecs
    has_spoc_lc: bool = False  # Has official SPOC light curve


class SearchTargetsOutput(BaseModel):
    """Output from target search."""
    
    targets: List[TargetInfo]
    total_found: int


class SearchTargetsTool(Tool):
    """
    Search for TESS targets in a region of sky.
    
    Queries the TESS Input Catalog (TIC) to find stars
    that can be observed, with their stellar parameters.
    
    Useful for:
    - Building target lists for systematic searches
    - Finding faint stars in FFIs (set mag_min > 12)
    - Focusing on specific stellar types
    """
    
    @classmethod
    def get_metadata(cls) -> ToolMetadata:
        return ToolMetadata(
            fqtn="exoplanet.ingest.search_targets",
            name="Search Targets",
            description="Find TESS-observable stars in a region of sky",
            version="1.0.0",
            tags=["ingest", "tess", "catalog"]
        )
    
    @classmethod
    def get_input_schema(cls) -> Type[BaseModel]:
        return SearchTargetsInput
    
    def run(self, inputs: SearchTargetsInput) -> SearchTargetsOutput:
        """
        Query TIC for stars in the specified region.
        """
        from astroquery.mast import Catalogs
        from astropy.coordinates import SkyCoord
        import astropy.units as u
        
        # Create coordinate object
        coord = SkyCoord(ra=inputs.ra, dec=inputs.dec, unit="deg")
        
        # Query TIC
        catalog_data = Catalogs.query_region(
            coord,
            radius=inputs.radius * u.deg,
            catalog="TIC"
        )
        
        # Filter by magnitude
        mask = (
            (catalog_data['Tmag'] >= inputs.mag_min) &
            (catalog_data['Tmag'] <= inputs.mag_max) &
            (catalog_data['Tmag'].mask == False)  # Exclude masked values
        )
        catalog_data = catalog_data[mask]
        
        # Sort by brightness and limit
        catalog_data.sort('Tmag')
        if len(catalog_data) > inputs.limit:
            catalog_data = catalog_data[:inputs.limit]
        
        # Convert to our format
        targets = []
        for row in catalog_data:
            targets.append(TargetInfo(
                tic_id=int(row['ID']),
                ra=float(row['ra']),
                dec=float(row['dec']),
                tmag=float(row['Tmag']),
                teff=float(row['Teff']) if row['Teff'] and not row['Teff'].mask else None,
                radius=float(row['rad']) if row['rad'] and not row['rad'].mask else None,
                mass=float(row['mass']) if row['mass'] and not row['mass'].mask else None,
                distance=float(row['d']) if row['d'] and not row['d'].mask else None,
                has_spoc_lc=False  # Would need to check MAST for this
            ))
        
        return SearchTargetsOutput(
            targets=targets,
            total_found=len(catalog_data)
        )

