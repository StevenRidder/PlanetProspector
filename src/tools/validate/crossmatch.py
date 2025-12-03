"""
Crossmatch Catalogs Tool

Check if a candidate is already known by querying external catalogs.
This prevents us from "discovering" something that's already published.
"""

from typing import List, Optional, Type
from pydantic import BaseModel, Field

from ...engine import Tool, ToolMetadata


class CrossmatchInput(BaseModel):
    """Input schema for catalog crossmatch."""
    
    tic_id: int = Field(..., description="TESS Input Catalog ID")
    ra: Optional[float] = Field(None, description="Right Ascension (degrees)")
    dec: Optional[float] = Field(None, description="Declination (degrees)")
    period: Optional[float] = Field(None, description="Orbital period for matching")
    match_radius_arcsec: float = Field(5.0, description="Crossmatch radius in arcseconds")


class KnownPlanet(BaseModel):
    """Information about a known planet."""
    
    name: str
    discovery_method: str
    period: Optional[float]
    radius: Optional[float]  # Earth radii
    mass: Optional[float]  # Earth masses
    discovery_year: Optional[int]
    reference: Optional[str]


class CrossmatchResult(BaseModel):
    """Result of crossmatch against a catalog."""
    
    catalog: str
    matched: bool
    matches: List[str]
    details: Optional[str]


class CrossmatchOutput(BaseModel):
    """Output from catalog crossmatch."""
    
    tic_id: int
    is_known: bool
    known_planets: List[KnownPlanet]
    catalog_results: List[CrossmatchResult]
    recommendation: str


class CrossmatchCatalogsTool(Tool):
    """
    Check if a target already has known planets.
    
    Queries:
    - NASA Exoplanet Archive (confirmed planets)
    - ExoFOP-TESS (TESS Objects of Interest)
    - SIMBAD (general astronomical database)
    
    This is crucial before claiming a discovery!
    """
    
    @classmethod
    def get_metadata(cls) -> ToolMetadata:
        return ToolMetadata(
            fqtn="exoplanet.validate.crossmatch_catalogs",
            name="Crossmatch Catalogs",
            description="Check if target has known planets in external catalogs",
            version="1.0.0",
            tags=["validate", "catalog", "crossmatch"]
        )
    
    @classmethod
    def get_input_schema(cls) -> Type[BaseModel]:
        return CrossmatchInput
    
    def run(self, inputs: CrossmatchInput) -> CrossmatchOutput:
        """Query external catalogs for known planets."""
        
        known_planets = []
        catalog_results = []
        
        # 1. Query NASA Exoplanet Archive
        nea_result = self._query_nasa_archive(inputs.tic_id)
        catalog_results.append(nea_result)
        if nea_result.matched:
            known_planets.extend(self._parse_nea_planets(nea_result))
        
        # 2. Query ExoFOP-TESS for TOIs
        exofop_result = self._query_exofop(inputs.tic_id)
        catalog_results.append(exofop_result)
        
        # 3. Query SIMBAD
        if inputs.ra is not None and inputs.dec is not None:
            simbad_result = self._query_simbad(inputs.ra, inputs.dec, inputs.match_radius_arcsec)
            catalog_results.append(simbad_result)
        
        # Determine overall status
        is_known = len(known_planets) > 0
        
        # Generate recommendation
        if is_known:
            planet_names = [p.name for p in known_planets]
            recommendation = f"Known planet(s) at this target: {', '.join(planet_names)}. Check if your signal matches or is a new planet in the system."
        elif any(r.matched for r in catalog_results):
            recommendation = "No confirmed planets, but target appears in catalogs. Check for TOIs or previous observations."
        else:
            recommendation = "No known planets or TOIs found. Candidate may be novel!"
        
        return CrossmatchOutput(
            tic_id=inputs.tic_id,
            is_known=is_known,
            known_planets=known_planets,
            catalog_results=catalog_results,
            recommendation=recommendation
        )
    
    def _query_nasa_archive(self, tic_id: int) -> CrossmatchResult:
        """Query NASA Exoplanet Archive."""
        try:
            from astroquery.ipac.nexsci.nasa_exoplanet_archive import NasaExoplanetArchive
            
            # Query by TIC ID
            result = NasaExoplanetArchive.query_criteria(
                table="ps",
                select="pl_name,discoverymethod,pl_orbper,pl_rade,pl_masse,disc_year,disc_refname",
                where=f"tic_id={tic_id}"
            )
            
            if len(result) > 0:
                matches = list(set(result['pl_name']))
                return CrossmatchResult(
                    catalog="NASA Exoplanet Archive",
                    matched=True,
                    matches=matches,
                    details=f"Found {len(matches)} confirmed planet(s)"
                )
            else:
                return CrossmatchResult(
                    catalog="NASA Exoplanet Archive",
                    matched=False,
                    matches=[],
                    details="No confirmed planets found"
                )
                
        except Exception as e:
            return CrossmatchResult(
                catalog="NASA Exoplanet Archive",
                matched=False,
                matches=[],
                details=f"Query failed: {str(e)}"
            )
    
    def _query_exofop(self, tic_id: int) -> CrossmatchResult:
        """Query ExoFOP-TESS for TOIs."""
        try:
            import requests
            
            # ExoFOP-TESS API
            url = f"https://exofop.ipac.caltech.edu/tess/target.php?id={tic_id}&json"
            response = requests.get(url, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                
                if 'tois' in data and data['tois']:
                    toi_list = [f"TOI-{t['toi']}" for t in data['tois']]
                    return CrossmatchResult(
                        catalog="ExoFOP-TESS",
                        matched=True,
                        matches=toi_list,
                        details=f"Found {len(toi_list)} TOI(s)"
                    )
                else:
                    return CrossmatchResult(
                        catalog="ExoFOP-TESS",
                        matched=False,
                        matches=[],
                        details="No TOIs found for this target"
                    )
            else:
                return CrossmatchResult(
                    catalog="ExoFOP-TESS",
                    matched=False,
                    matches=[],
                    details=f"Query returned status {response.status_code}"
                )
                
        except Exception as e:
            return CrossmatchResult(
                catalog="ExoFOP-TESS",
                matched=False,
                matches=[],
                details=f"Query failed: {str(e)}"
            )
    
    def _query_simbad(self, ra: float, dec: float, radius_arcsec: float) -> CrossmatchResult:
        """Query SIMBAD for object information."""
        try:
            from astroquery.simbad import Simbad
            from astropy.coordinates import SkyCoord
            import astropy.units as u
            
            coord = SkyCoord(ra=ra, dec=dec, unit="deg")
            result = Simbad.query_region(coord, radius=radius_arcsec * u.arcsec)
            
            if result is not None and len(result) > 0:
                matches = list(result['MAIN_ID'])
                return CrossmatchResult(
                    catalog="SIMBAD",
                    matched=True,
                    matches=matches[:5],  # Limit to first 5
                    details=f"Found {len(result)} object(s) within {radius_arcsec} arcsec"
                )
            else:
                return CrossmatchResult(
                    catalog="SIMBAD",
                    matched=False,
                    matches=[],
                    details="No objects found in SIMBAD"
                )
                
        except Exception as e:
            return CrossmatchResult(
                catalog="SIMBAD",
                matched=False,
                matches=[],
                details=f"Query failed: {str(e)}"
            )
    
    def _parse_nea_planets(self, result: CrossmatchResult) -> List[KnownPlanet]:
        """Parse NASA Exoplanet Archive results into KnownPlanet objects."""
        # This would parse the actual query results
        # Simplified for now
        return [
            KnownPlanet(
                name=name,
                discovery_method="transit",
                period=None,
                radius=None,
                mass=None,
                discovery_year=None,
                reference=None
            )
            for name in result.matches
        ]

