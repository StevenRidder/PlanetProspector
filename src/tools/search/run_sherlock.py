"""
SHERLOCK Pipeline Tool

Runs the complete SHERLOCK pipeline on a target.
SHERLOCK is a batteries-included solution that handles:
- Light curve download
- Detrending
- Transit search (TLS)
- Multi-signal detection
- Vetting
- Report generation

This is the "easy mode" - one call does everything.
"""

from typing import List, Optional, Type
from pydantic import BaseModel, Field
from pathlib import Path

from ...engine import Tool, ToolMetadata


class RunSherlockInput(BaseModel):
    """Input schema for SHERLOCK pipeline."""
    
    # Target specification (one of these)
    tic_id: Optional[int] = Field(None, description="TESS Input Catalog ID")
    target_name: Optional[str] = Field(None, description="Target name (e.g., 'TIC 12345')")
    
    # Sector selection
    sectors: Optional[List[int]] = Field(None, description="Specific sectors (None = all)")
    
    # Search parameters
    period_min: float = Field(0.5, description="Minimum period (days)")
    period_max: float = Field(25.0, description="Maximum period (days)")
    
    # Detection settings
    signal_depth_min_ppm: float = Field(100.0, description="Minimum transit depth in ppm")
    snr_min: float = Field(5.0, description="Minimum SNR for detection")
    sde_min: float = Field(5.0, description="Minimum SDE for detection")
    
    # Multi-signal detection
    max_signals: int = Field(5, description="Maximum number of signals to search for")
    
    # Output
    output_dir: Optional[str] = Field(None, description="Output directory for reports")


class SherlockSignal(BaseModel):
    """A signal detected by SHERLOCK."""
    
    signal_id: int
    period: float
    epoch: float
    depth_ppm: float
    duration_hours: float
    snr: float
    sde: float
    
    # Vetting results
    passed_vetting: bool
    odd_even_pass: bool
    secondary_eclipse_pass: bool
    
    # Classification
    classification: str  # "planet_candidate", "eclipsing_binary", "systematic", etc.


class RunSherlockOutput(BaseModel):
    """Output from SHERLOCK pipeline."""
    
    target: str
    sectors_analyzed: List[int]
    signals: List[SherlockSignal]
    report_path: Optional[str] = None
    
    # Summary
    total_signals_found: int
    planet_candidates: int
    eclipsing_binaries: int


class RunSherlockTool(Tool):
    """
    Run the complete SHERLOCK exoplanet detection pipeline.
    
    SHERLOCK (Searching for Hints of Exoplanets fRom Lightcurves 
    Of spaCe-based seeKers) is a full end-to-end pipeline that:
    
    1. Downloads light curves from MAST
    2. Applies multiple detrending methods
    3. Searches for transit signals with TLS
    4. Detects multiple signals iteratively
    5. Performs automatic vetting
    6. Generates reports with plots
    
    This is the recommended tool for systematic planet searches.
    
    GitHub: https://github.com/franpoz/SHERLOCK
    """
    
    @classmethod
    def get_metadata(cls) -> ToolMetadata:
        return ToolMetadata(
            fqtn="exoplanet.search.run_sherlock",
            name="Run SHERLOCK",
            description="Complete SHERLOCK exoplanet detection pipeline",
            version="1.0.0",
            tags=["search", "transit", "sherlock", "pipeline", "vetting"]
        )
    
    @classmethod
    def get_input_schema(cls) -> Type[BaseModel]:
        return RunSherlockInput
    
    def run(self, inputs: RunSherlockInput) -> RunSherlockOutput:
        """
        Execute SHERLOCK pipeline on target.
        
        Note: SHERLOCK requires specific setup and may take several minutes
        to run depending on the number of sectors.
        """
        # SHERLOCK import - this is a heavyweight import
        try:
            from sherlockpipe import Sherlock
            from sherlockpipe.objectinfo.InputObjectInfo import InputObjectInfo
            from sherlockpipe.objectinfo.MissionInputObjectInfo import MissionInputObjectInfo
        except ImportError:
            raise ImportError(
                "SHERLOCK not installed. Install with: pip install sherlockpipe"
            )
        
        import tempfile
        from pathlib import Path
        
        # Determine target
        if inputs.tic_id:
            target = f"TIC {inputs.tic_id}"
        elif inputs.target_name:
            target = inputs.target_name
        else:
            raise ValueError("Either tic_id or target_name must be provided")
        
        # Setup output directory
        if inputs.output_dir:
            output_path = Path(inputs.output_dir)
            output_path.mkdir(parents=True, exist_ok=True)
        else:
            output_path = Path(tempfile.mkdtemp(prefix="sherlock_"))
        
        # Configure SHERLOCK
        # Note: SHERLOCK configuration is complex, this is a simplified version
        object_info = MissionInputObjectInfo(
            target,
            sectors=inputs.sectors if inputs.sectors else "all"
        )
        
        sherlock = Sherlock(
            object_info=object_info,
            sherlock_dir=str(output_path)
        )
        
        # Configure search parameters
        sherlock.period_min = inputs.period_min
        sherlock.period_max = inputs.period_max
        sherlock.snr_min = inputs.snr_min
        sherlock.sde_min = inputs.sde_min
        sherlock.signal_depth_min_ppm = inputs.signal_depth_min_ppm
        sherlock.max_runs = inputs.max_signals
        
        # Run the pipeline
        sherlock.run()
        
        # Parse results
        # SHERLOCK writes results to files, we need to read them back
        signals = []
        planet_candidates = 0
        eclipsing_binaries = 0
        
        # Try to read SHERLOCK's output
        results_file = output_path / "candidates.csv"
        if results_file.exists():
            import pandas as pd
            df = pd.read_csv(results_file)
            
            for idx, row in df.iterrows():
                classification = row.get('classification', 'unknown')
                passed = classification in ['planet_candidate', 'pc']
                
                signal = SherlockSignal(
                    signal_id=idx + 1,
                    period=float(row.get('period', 0)),
                    epoch=float(row.get('t0', 0)),
                    depth_ppm=float(row.get('depth_ppm', 0)),
                    duration_hours=float(row.get('duration', 0)) * 24,
                    snr=float(row.get('snr', 0)),
                    sde=float(row.get('sde', 0)),
                    passed_vetting=passed,
                    odd_even_pass=row.get('odd_even', True),
                    secondary_eclipse_pass=row.get('secondary', True),
                    classification=classification
                )
                signals.append(signal)
                
                if classification in ['planet_candidate', 'pc']:
                    planet_candidates += 1
                elif classification in ['eclipsing_binary', 'eb']:
                    eclipsing_binaries += 1
        
        # Get sectors analyzed
        sectors_analyzed = inputs.sectors if inputs.sectors else []
        
        return RunSherlockOutput(
            target=target,
            sectors_analyzed=sectors_analyzed,
            signals=signals,
            report_path=str(output_path),
            total_signals_found=len(signals),
            planet_candidates=planet_candidates,
            eclipsing_binaries=eclipsing_binaries
        )

