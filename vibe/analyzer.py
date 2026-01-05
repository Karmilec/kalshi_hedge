"""
Analyzer Module for Market Edge Detection

Calculates expected value (EV), compares probabilities between
Kalshi prices and external benchmarks, and flags liquidity warnings.
"""

import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import pandas as pd

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MarketAnalyzer:
    """
    Analyzes Kalshi markets for trading edges and liquidity risks.
    
    Features:
    - Calculate Expected Value (EV) based on personal probability vs market price
    - Flag markets with +5% EV edges
    - Warn on low-liquidity markets (<$1M volume)
    - Compare market prices to external benchmarks
    - Generate actionable trading signals
    """
    
    # Constants
    EDGE_THRESHOLD = 0.05  # 5% edge threshold
    LOW_LIQUIDITY_THRESHOLD = 1000000  # $1M in cents (Kalshi uses cents)
    HIGH_LIQUIDITY_THRESHOLD = 5000000  # $5M in cents
    
    def __init__(self):
        """Initialize the market analyzer."""
        self._analysis_history: List[Dict] = []
    
    def calculate_ev(
        self,
        kalshi_price: float,
        personal_probability: float,
        position_size: float = 1000.0
    ) -> Dict:
        """
        Calculate Expected Value (EV) for a market position.
        
        Args:
            kalshi_price: Market price in cents (1-99)
            personal_probability: Your estimated probability (0.0-1.0)
            position_size: Position size in cents (default: 1000 = $10)
            
        Returns:
            Dictionary with EV calculations and metrics
        """
        # Validate inputs
        kalshi_prob = kalshi_price / 100.0
        
        if not (0 <= kalshi_prob <= 1):
            logger.warning(f"Invalid Kalshi probability: {kalshi_prob}")
            return {'error': 'Invalid Kalshi price'}
        
        if not (0 <= personal_probability <= 1):
            logger.warning(f"Invalid personal probability: {personal_probability}")
            return {'error': 'Invalid personal probability'}
        
        # Calculate EV
        # If you buy YES at price P, you pay P and get 100 if correct
        # EV = (personal_prob * (100 - P)) - ((1 - personal_prob) * P)
        ev = (personal_probability * (100 - kalshi_price)) - ((1 - personal_probability) * kalshi_price)
        
        # Calculate EV percentage
        ev_percentage = ev / kalshi_price if kalshi_price > 0 else 0
        
        # Calculate edge (difference in probability)
        edge = personal_probability - kalshi_prob
        
        # Determine if edge is significant
        is_significant_edge = edge >= self.EDGE_THRESHOLD
        
        # Calculate position EV
        position_ev = ev * (position_size / 100.0)
        
        return {
            'kalshi_price': kalshi_price,
            'kalshi_probability': kalshi_prob,
            'personal_probability': personal_probability,
            'edge': edge,
            'edge_percentage': edge * 100,
            'is_significant_edge': is_significant_edge,
            'ev_cents': ev,
            'ev_percentage': ev_percentage * 100,
            'position_size_cents': position_size,
            'position_ev_cents': position_ev,
            'position_ev_dollars': position_ev / 100.0,
            'recommendation': self._get_recommendation(edge, ev_percentage),
            'timestamp': datetime.now().isoformat()
        }
    
    def _get_recommendation(self, edge: float, ev_percentage: float) -> str:
        """
        Generate trading recommendation based on edge and EV.
        
        Args:
            edge: Probability edge (personal - market)
            ev_percentage: Expected value as percentage
            
        Returns:
            Recommendation string
        """
        if edge >= 0.10 and ev_percentage > 10:
            return "STRONG BUY"
        elif edge >= 0.05 and ev_percentage > 5:
            return "BUY"
        elif edge >= 0.02 and ev_percentage > 2:
            return "CONSIDER"
        elif edge <= -0.05:
            return "SELL"  # Short opportunity
        elif edge <= -0.10:
            return "STRONG SELL"
        else:
            return "HOLD"
    
    def analyze_market(
        self,
        market: Dict,
        personal_probability: Optional[float] = None,
        benchmark_probability: Optional[float] = None,
        position_size: float = 1000.0
    ) -> Dict:
        """
        Perform comprehensive analysis of a single market.
        
        Args:
            market: Kalshi market dictionary
            personal_probability: Your estimated probability (optional)
            benchmark_probability: External benchmark probability (optional)
            position_size: Position size in cents
            
        Returns:
            Complete analysis dictionary
        """
        market_id = market.get('market_id', market.get('id', market.get('ticker', 'unknown')))
        
        # Extract market data - support both old and new formats
        kalshi_price = market.get('mid_price', market.get('yes_price', market.get('price', 50)))
        volume = market.get('volume_24h', market.get('volume', 0))
        open_interest = market.get('open_interest', 0)
        
        # Use benchmark as personal probability if personal not provided
        if personal_probability is None and benchmark_probability is not None:
            personal_probability = benchmark_probability
        elif personal_probability is None:
            # Use implied_prob if available, otherwise calculate from price
            personal_probability = market.get('implied_prob', kalshi_price) / 100.0
        
        # Calculate EV
        ev_analysis = self.calculate_ev(
            kalshi_price,
            personal_probability,
            position_size
        )
        
        # Liquidity analysis
        liquidity_analysis = self.analyze_liquidity(market)
        
        # Combine analyses
        analysis = {
            'market_id': market_id,
            'market_title': market.get('title', ''),
            'category': market.get('category', ''),
            'kalshi_price': kalshi_price,
            'volume_cents': volume,
            'volume_dollars': volume / 100.0,
            'open_interest_cents': open_interest,
            'open_interest_dollars': open_interest / 100.0,
            'personal_probability': personal_probability,
            'benchmark_probability': benchmark_probability,
            **ev_analysis,
            **liquidity_analysis,
            'overall_score': self._calculate_overall_score(ev_analysis, liquidity_analysis),
            'timestamp': datetime.now().isoformat()
        }
        
        # Store in history
        self._analysis_history.append(analysis)
        
        return analysis
    
    def analyze_liquidity(self, market: Dict) -> Dict:
        """
        Analyze liquidity of a market.
        
        Args:
            market: Kalshi market dictionary
            
        Returns:
            Liquidity analysis dictionary
        """
        volume = market.get('volume_24h', market.get('volume', 0))
        open_interest = market.get('open_interest', 0)
        volume_dollars = volume / 100.0
        open_interest_dollars = open_interest / 100.0
        
        # Liquidity risk thresholds
        LOW_LIQUIDITY_THRESHOLD = 1000000  # $1M in cents
        MEDIUM_LIQUIDITY_THRESHOLD = 5000000  # $5M in cents
        LOW_OPEN_INTEREST_THRESHOLD = 500000  # $500K in cents
        
        # Determine liquidity risk level
        # RED: volume < $1M AND open_interest < $500K
        if volume < LOW_LIQUIDITY_THRESHOLD and open_interest < LOW_OPEN_INTEREST_THRESHOLD:
            liq_risk = "RED"
            liq_note = "Casino mode: high manipulation risk"
            liquidity_color = "red"
        # YELLOW: $1M-$5M
        elif volume < MEDIUM_LIQUIDITY_THRESHOLD:
            liq_risk = "YELLOW"
            liq_note = "Thin: watch for swings"
            liquidity_color = "yellow"
        # GREEN: >$5M
        else:
            liq_risk = "GREEN"
            liq_note = "Healthy depth"
            liquidity_color = "green"
        
        # Legacy liquidity level for backward compatibility
        if volume >= MEDIUM_LIQUIDITY_THRESHOLD:
            liquidity_level = "HIGH"
        elif volume >= LOW_LIQUIDITY_THRESHOLD:
            liquidity_level = "MEDIUM"
        else:
            liquidity_level = "LOW"
        
        # Check for low liquidity warning
        is_low_liquidity = volume < LOW_LIQUIDITY_THRESHOLD
        
        return {
            'volume_cents': volume,
            'volume_dollars': volume_dollars,
            'open_interest_cents': open_interest,
            'open_interest_dollars': open_interest_dollars,
            'liq_risk': liq_risk,
            'liq_note': liq_note,
            'liquidity_level': liquidity_level,
            'liquidity_color': liquidity_color,
            'is_low_liquidity': is_low_liquidity,
            'low_liquidity_warning': is_low_liquidity,
            'liquidity_threshold_dollars': LOW_LIQUIDITY_THRESHOLD / 100.0
        }
    
    def _calculate_overall_score(
        self,
        ev_analysis: Dict,
        liquidity_analysis: Dict
    ) -> float:
        """
        Calculate overall score for a market (0-100).
        
        Args:
            ev_analysis: EV analysis dictionary
            liquidity_analysis: Liquidity analysis dictionary
            
        Returns:
            Overall score (0-100)
        """
        # Start with EV score
        ev_score = min(abs(ev_analysis.get('ev_percentage', 0)) * 10, 50)
        
        # Add liquidity score (penalize low liquidity)
        liquidity_level = liquidity_analysis.get('liquidity_level', 'LOW')
        liquidity_scores = {
            'HIGH': 50,
            'MEDIUM': 30,
            'LOW': 10
        }
        liquidity_score = liquidity_scores.get(liquidity_level, 10)
        
        # Combine scores
        total_score = ev_score + liquidity_score
        
        # Apply penalty for negative EV
        if ev_analysis.get('ev_percentage', 0) < 0:
            total_score *= 0.5
        
        return min(total_score, 100)
    
    def analyze_markets_batch(
        self,
        markets: List[Dict] | pd.DataFrame,
        personal_probabilities: Optional[Dict[str, float]] = None,
        benchmark_probabilities: Optional[Dict[str, float]] = None,
        position_size: float = 1000.0
    ) -> List[Dict]:
        """
        Analyze multiple markets in batch.
        
        Args:
            markets: List of Kalshi market dictionaries or pandas DataFrame
            personal_probabilities: Dict mapping market_id to personal probability
            benchmark_probabilities: Dict mapping market_id to benchmark probability
            position_size: Position size in cents
            
        Returns:
            List of analysis dictionaries
        """
        analyses = []
        
        # Convert DataFrame to list of dicts if needed
        if isinstance(markets, pd.DataFrame):
            if markets.empty:
                return []
            markets_list = markets.to_dict('records')
        else:
            markets_list = markets
        
        for market in markets_list:
            market_id = market.get('market_id', market.get('id', market.get('ticker', 'unknown')))
            
            personal_prob = personal_probabilities.get(market_id) if personal_probabilities else None
            benchmark_prob = benchmark_probabilities.get(market_id) if benchmark_probabilities else None
            
            analysis = self.analyze_market(
                market,
                personal_probability=personal_prob,
                benchmark_probability=benchmark_prob,
                position_size=position_size
            )
            
            analyses.append(analysis)
        
        return analyses
    
    def filter_edges(
        self,
        analyses: List[Dict],
        min_edge: float = EDGE_THRESHOLD,
        require_high_liquidity: bool = False
    ) -> List[Dict]:
        """
        Filter analyses to find markets with significant edges.
        
        Args:
            analyses: List of analysis dictionaries
            min_edge: Minimum edge threshold (default: 5%)
            require_high_liquidity: Only return high-liquidity markets
            
        Returns:
            Filtered list of analyses
        """
        filtered = []
        
        for analysis in analyses:
            # Check edge threshold
            if analysis.get('edge', 0) < min_edge:
                continue
            
            # Check liquidity requirement
            if require_high_liquidity and analysis.get('is_low_liquidity', True):
                continue
            
            filtered.append(analysis)
        
        # Sort by edge (descending)
        filtered.sort(key=lambda x: x.get('edge', 0), reverse=True)
        
        return filtered
    
    def get_top_opportunities(
        self,
        analyses: List[Dict],
        top_n: int = 10,
        min_edge: float = EDGE_THRESHOLD
    ) -> List[Dict]:
        """
        Get top trading opportunities from analyzed markets.
        
        Args:
            analyses: List of analysis dictionaries
            top_n: Number of top opportunities to return
            min_edge: Minimum edge threshold
            
        Returns:
            List of top opportunities
        """
        # Filter for positive edges
        positive_edges = [
            a for a in analyses
            if a.get('edge', 0) >= min_edge
        ]
        
        # Sort by overall score (descending)
        positive_edges.sort(key=lambda x: x.get('overall_score', 0), reverse=True)
        
        return positive_edges[:top_n]
    
    def get_analysis_summary(self, analyses: List[Dict]) -> Dict:
        """
        Generate summary statistics for a batch of analyses.
        
        Args:
            analyses: List of analysis dictionaries
            
        Returns:
            Summary statistics dictionary
        """
        if not analyses:
            return {'error': 'No analyses provided'}
        
        # Count by recommendation
        recommendations = {}
        for analysis in analyses:
            rec = analysis.get('recommendation', 'UNKNOWN')
            recommendations[rec] = recommendations.get(rec, 0) + 1
        
        # Count by liquidity level
        liquidity_levels = {}
        for analysis in analyses:
            level = analysis.get('liquidity_level', 'UNKNOWN')
            liquidity_levels[level] = liquidity_levels.get(level, 0) + 1
        
        # Count significant edges
        significant_edges = sum(
            1 for a in analyses
            if a.get('is_significant_edge', False)
        )
        
        # Count low liquidity warnings
        low_liquidity_count = sum(
            1 for a in analyses
            if a.get('is_low_liquidity', False)
        )
        
        # Average EV
        avg_ev = sum(a.get('ev_percentage', 0) for a in analyses) / len(analyses)
        
        return {
            'total_markets': len(analyses),
            'recommendations': recommendations,
            'liquidity_levels': liquidity_levels,
            'significant_edges': significant_edges,
            'low_liquidity_warnings': low_liquidity_count,
            'average_ev_percentage': avg_ev,
            'timestamp': datetime.now().isoformat()
        }


# Convenience functions for quick access
def calculate_ev(kalshi_price: float, personal_probability: float) -> Dict:
    """Quick access to EV calculation."""
    analyzer = MarketAnalyzer()
    return analyzer.calculate_ev(kalshi_price, personal_probability)


def analyze_market(market: Dict, personal_probability: Optional[float] = None) -> Dict:
    """Quick access to market analysis."""
    analyzer = MarketAnalyzer()
    return analyzer.analyze_market(market, personal_probability)


if __name__ == "__main__":
    # Test the analyzer
    print("Testing Market Analyzer...")
    
    analyzer = MarketAnalyzer()
    
    # Test EV calculation
    print("\nTesting EV calculation...")
    ev_result = analyzer.calculate_ev(
        kalshi_price=55,  # 55 cents = 55% probability
        personal_probability=0.65,  # Your estimate: 65%
        position_size=1000
    )
    print(ev_result)
    
    # Test market analysis
    print("\nTesting market analysis...")
    sample_market = {
        'market_id': 'test-market-1',
        'title': 'Test Market: Will it rain tomorrow?',
        'category': 'weather',
        'mid_price': 55,
        'volume_24h': 1500000,  # $15,000 volume
        'open_interest': 200000  # $2,000 open interest
    }
    
    analysis = analyzer.analyze_market(
        sample_market,
        personal_probability=0.65
    )
    print(analysis)
    
    # Test liquidity analysis
    print("\nTesting liquidity analysis...")
    low_liq_market = {
        'market_id': 'test-market-2',
        'title': 'Low Liquidity Market',
        'volume_24h': 500000,  # $5,000 volume (below threshold)
        'open_interest': 100000  # $1,000 open interest
    }
    
    liq_analysis = analyzer.analyze_liquidity(low_liq_market)
    print(liq_analysis)
    
    # Test batch analysis
    print("\nTesting batch analysis...")
    markets = [sample_market, low_liq_market]
    batch_analyses = analyzer.analyze_markets_batch(markets)
    print(f"Analyzed {len(batch_analyses)} markets")
    
    # Test filtering
    print("\nFiltering for edges...")
    edges = analyzer.filter_edges(batch_analyses, min_edge=0.05)
    print(f"Found {len(edges)} markets with >=5% edge")
    
    # Test summary
    print("\nGenerating summary...")
    summary = analyzer.get_analysis_summary(batch_analyses)
    print(summary)
