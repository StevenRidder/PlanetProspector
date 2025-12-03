"""
Benchmarking Suite for PlanetProspector

This module provides tools for:
1. Testing against known TESS planets
2. Injection-recovery analysis
3. Sensitivity mapping
4. False positive rate estimation

These benchmarks are essential for the methods paper.
"""

from .known_planets import BENCHMARK_PLANETS, get_benchmark_sample
from .run_benchmarks import run_recovery_benchmark
from .injection_recovery import inject_transit, run_injection_recovery

__all__ = [
    "BENCHMARK_PLANETS",
    "get_benchmark_sample",
    "run_recovery_benchmark",
    "inject_transit",
    "run_injection_recovery",
]

