"""
Vibe - Kalshi Market Edge Scanner

A clean, modular Python prediction market edge scanner focused on Kalshi.
"""

__version__ = "1.0.0"
__author__ = "Vibe Team"

from .data_loader import KalshiDataLoader, load_markets
from .benchmarks import BenchmarkFetcher, BenchmarkComparator
from .analyzer import MarketAnalyzer, calculate_ev, analyze_market
from .hedger import DeltaNeutralHedger, calculate_delta, find_hedges

__all__ = [
    'KalshiDataLoader',
    'load_markets',
    'BenchmarkFetcher',
    'BenchmarkComparator',
    'MarketAnalyzer',
    'calculate_ev',
    'analyze_market',
    'DeltaNeutralHedger',
    'calculate_delta',
    'find_hedges'
]
