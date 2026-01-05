"""
Hedger Module for Delta-Neutral Position Management

Provides simple delta-neutral merge logic to hedge positions
and manage risk across correlated markets.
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


class DeltaNeutralHedger:
    """
    Implements delta-neutral hedging strategies for prediction markets.
    
    Features:
    - Calculate delta (exposure) for positions
    - Find hedging pairs for delta-neutral strategies
    - Calculate optimal hedge ratios
    - Generate hedge recommendations
    - Track hedged portfolio exposure
    """
    
    def __init__(self):
        """Initialize the delta-neutral hedger."""
        self._positions: List[Dict] = []
        self._hedges: List[Dict] = []
    
    def calculate_delta(self, position: Dict) -> float:
        """
        Calculate delta (exposure) for a position.
        
        For binary markets:
        - YES position at price P: delta = P/100 (probability-weighted exposure)
        - NO position at price P: delta = -(100-P)/100 (negative exposure)
        
        Args:
            position: Position dictionary with 'yes_price', 'side', 'size'
            
        Returns:
            Delta value (negative = short exposure, positive = long exposure)
        """
        price = position.get('yes_price', position.get('price', 50))
        side = position.get('side', 'YES').upper()
        size = position.get('size', 1)  # in contracts
        
        if side == 'YES':
            # Long YES: positive delta
            delta = (price / 100.0) * size
        elif side == 'NO':
            # Long NO: negative delta (opposite exposure)
            delta = -((100 - price) / 100.0) * size
        else:
            logger.warning(f"Unknown side: {side}")
            delta = 0.0
        
        return delta
    
    def calculate_portfolio_delta(self, positions: List[Dict]) -> float:
        """
        Calculate total delta for a portfolio of positions.
        
        Args:
            positions: List of position dictionaries
            
        Returns:
            Total portfolio delta
        """
        total_delta = sum(self.calculate_delta(pos) for pos in positions)
        return total_delta
    
    def find_hedge_pairs(
        self,
        positions: List[Dict],
        markets: List[Dict],
        correlation_threshold: float = 0.7
    ) -> List[Dict]:
        """
        Find potential hedge pairs for delta-neutral strategies.
        
        Args:
            positions: Current positions
            markets: Available markets to hedge against
            correlation_threshold: Minimum correlation to consider as hedge pair
            
        Returns:
            List of hedge pair recommendations
        """
        hedge_pairs = []
        
        for position in positions:
            position_market_id = position.get('market_id')
            position_delta = self.calculate_delta(position)
            
            # Find markets that could hedge this position
            for market in markets:
                market_id = market.get('id', market.get('market_id'))
                
                # Skip same market
                if market_id == position_market_id:
                    continue
                
                # Check if markets are correlated (simplified - would need correlation data)
                # For now, we use category and title similarity as proxy
                if self._are_markets_correlated(position, market, correlation_threshold):
                    # Calculate hedge ratio
                    hedge_ratio = self._calculate_hedge_ratio(position, market)
                    
                    hedge_pairs.append({
                        'position_market_id': position_market_id,
                        'hedge_market_id': market_id,
                        'position_delta': position_delta,
                        'hedge_ratio': hedge_ratio,
                        'correlation_score': self._estimate_correlation(position, market),
                        'hedge_side': 'NO' if position.get('side') == 'YES' else 'YES',
                        'hedge_price': market.get('yes_price', market.get('price', 50)),
                        'hedge_market_title': market.get('title', ''),
                        'timestamp': datetime.now().isoformat()
                    })
        
        # Sort by correlation score (descending)
        hedge_pairs.sort(key=lambda x: x.get('correlation_score', 0), reverse=True)
        
        return hedge_pairs
    
    def _are_markets_correlated(
        self,
        position: Dict,
        market: Dict,
        threshold: float
    ) -> bool:
        """
        Check if two markets are correlated (simplified heuristic).
        
        Args:
            position: Position dictionary
            market: Market dictionary
            threshold: Correlation threshold
            
        Returns:
            True if markets are likely correlated
        """
        # Check if same category
        position_category = position.get('category', '').lower()
        market_category = market.get('category', '').lower()
        
        if position_category == market_category:
            # Check title similarity (simplified)
            position_title = position.get('title', '').lower()
            market_title = market.get('title', '').lower()
            
            # Check for common keywords
            common_keywords = self._find_common_keywords(position_title, market_title)
            
            if len(common_keywords) >= 2:
                return True
        
        return False
    
    def _estimate_correlation(self, position: Dict, market: Dict) -> float:
        """
        Estimate correlation between two markets (simplified heuristic).
        
        Args:
            position: Position dictionary
            market: Market dictionary
            
        Returns:
            Estimated correlation score (0-1)
        """
        # Start with category match
        score = 0.0
        
        if position.get('category') == market.get('category'):
            score += 0.5
        
        # Add title similarity
        position_title = position.get('title', '').lower()
        market_title = market.get('title', '').lower()
        common_keywords = self._find_common_keywords(position_title, market_title)
        score += min(len(common_keywords) * 0.15, 0.5)
        
        return min(score, 1.0)
    
    def _find_common_keywords(self, title1: str, title2: str) -> List[str]:
        """
        Find common keywords between two titles.
        
        Args:
            title1: First title
            title2: Second title
            
        Returns:
            List of common keywords
        """
        # Simple word matching (would need NLP for better results)
        words1 = set(title1.split())
        words2 = set(title2.split())
        
        # Filter out common stop words
        stop_words = {'will', 'the', 'a', 'an', 'in', 'on', 'at', 'by', 'for', 'to', 'of', 'and', 'or', 'be', 'is', 'are'}
        
        common = words1.intersection(words2) - stop_words
        
        return list(common)
    
    def _calculate_hedge_ratio(self, position: Dict, hedge_market: Dict) -> float:
        """
        Calculate optimal hedge ratio for a position.
        
        Args:
            position: Position to hedge
            hedge_market: Market to use for hedging
            
        Returns:
            Hedge ratio (contracts of hedge market per contract of position)
        """
        position_delta = self.calculate_delta(position)
        
        # Calculate delta of hedge market (assuming opposite side)
        hedge_price = hedge_market.get('yes_price', hedge_market.get('price', 50))
        hedge_side = 'NO' if position.get('side') == 'YES' else 'YES'
        
        if hedge_side == 'YES':
            hedge_delta_per_contract = hedge_price / 100.0
        else:
            hedge_delta_per_contract = -((100 - hedge_price) / 100.0)
        
        # Hedge ratio to neutralize delta
        if hedge_delta_per_contract != 0:
            hedge_ratio = abs(position_delta / hedge_delta_per_contract)
        else:
            hedge_ratio = 0.0
        
        return hedge_ratio
    
    def create_delta_neutral_portfolio(
        self,
        positions: List[Dict],
        markets: List[Dict],
        max_hedges: int = 3
    ) -> Dict:
        """
        Create a delta-neutral portfolio by adding hedges.
        
        Args:
            positions: Current positions
            markets: Available markets for hedging
            max_hedges: Maximum number of hedges to use
            
        Returns:
            Portfolio configuration with hedges
        """
        current_delta = self.calculate_portfolio_delta(positions)
        
        # Find best hedge pairs
        hedge_pairs = self.find_hedge_pairs(positions, markets)
        
        # Select top hedges
        selected_hedges = hedge_pairs[:max_hedges]
        
        # Calculate hedge positions
        hedge_positions = []
        for hedge in selected_hedges:
            hedge_size = hedge.get('hedge_ratio', 0)
            
            hedge_position = {
                'market_id': hedge.get('hedge_market_id'),
                'side': hedge.get('hedge_side'),
                'size': hedge_size,
                'yes_price': hedge.get('hedge_price'),
                'title': hedge.get('hedge_market_title')
            }
            
            hedge_positions.append(hedge_position)
        
        # Calculate new portfolio delta
        all_positions = positions + hedge_positions
        new_delta = self.calculate_portfolio_delta(all_positions)
        
        return {
            'original_delta': current_delta,
            'hedged_delta': new_delta,
            'delta_reduction': abs(current_delta - new_delta),
            'positions': positions,
            'hedge_positions': hedge_positions,
            'total_positions': len(all_positions),
            'hedge_efficiency': abs(new_delta / current_delta) if current_delta != 0 else 0,
            'timestamp': datetime.now().isoformat()
        }
    
    def optimize_hedge(
        self,
        position: Dict,
        available_markets: List[Dict],
        max_cost: Optional[float] = None
    ) -> Optional[Dict]:
        """
        Find optimal hedge for a single position.
        
        Args:
            position: Position to hedge
            available_markets: Markets available for hedging
            max_cost: Maximum cost for hedge (in dollars)
            
        Returns:
            Optimal hedge configuration
        """
        position_delta = self.calculate_delta(position)
        
        best_hedge = None
        best_efficiency = 0.0
        
        for market in available_markets:
            market_id = market.get('id')
            
            # Skip same market
            if market_id == position.get('market_id'):
                continue
            
            # Calculate hedge ratio
            hedge_ratio = self._calculate_hedge_ratio(position, market)
            
            # Calculate hedge cost
            hedge_price = market.get('yes_price', market.get('price', 50))
            hedge_side = 'NO' if position.get('side') == 'YES' else 'YES'
            
            if hedge_side == 'YES':
                hedge_cost = hedge_price * hedge_ratio / 100.0
            else:
                hedge_cost = (100 - hedge_price) * hedge_ratio / 100.0
            
            # Check cost constraint
            if max_cost is not None and hedge_cost > max_cost:
                continue
            
            # Calculate hedge efficiency (delta reduction per dollar)
            hedge_delta = hedge_ratio * (hedge_price / 100.0 if hedge_side == 'YES' else -(100 - hedge_price) / 100.0)
            delta_reduction = abs(position_delta - hedge_delta)
            efficiency = delta_reduction / hedge_cost if hedge_cost > 0 else 0
            
            if efficiency > best_efficiency:
                best_efficiency = efficiency
                best_hedge = {
                    'market_id': market_id,
                    'side': hedge_side,
                    'size': hedge_ratio,
                    'price': hedge_price,
                    'cost_dollars': hedge_cost,
                    'delta_reduction': delta_reduction,
                    'efficiency': efficiency,
                    'title': market.get('title', ''),
                    'correlation': self._estimate_correlation(position, market)
                }
        
        return best_hedge
    
    def generate_hedge_report(self, portfolio: Dict) -> str:
        """
        Generate a human-readable hedge report.
        
        Args:
            portfolio: Portfolio configuration from create_delta_neutral_portfolio
            
        Returns:
            Formatted report string
        """
        report = []
        report.append("=" * 60)
        report.append("DELTA-NEUTRAL HEDGE REPORT")
        report.append("=" * 60)
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        
        report.append("ORIGINAL POSITIONS:")
        for i, pos in enumerate(portfolio.get('positions', []), 1):
            delta = self.calculate_delta(pos)
            report.append(f"  {i}. {pos.get('title', 'Unknown')}")
            report.append(f"     Side: {pos.get('side')}, Size: {pos.get('size')}, Delta: {delta:.2f}")
        report.append("")
        
        report.append(f"ORIGINAL PORTFOLIO DELTA: {portfolio.get('original_delta', 0):.2f}")
        report.append("")
        
        report.append("HEDGE POSITIONS:")
        for i, hedge in enumerate(portfolio.get('hedge_positions', []), 1):
            delta = self.calculate_delta(hedge)
            report.append(f"  {i}. {hedge.get('title', 'Unknown')}")
            report.append(f"     Side: {hedge.get('side')}, Size: {hedge.get('size'):.2f}, Delta: {delta:.2f}")
        report.append("")
        
        report.append(f"HEDGED PORTFOLIO DELTA: {portfolio.get('hedged_delta', 0):.2f}")
        report.append(f"DELTA REDUCTION: {portfolio.get('delta_reduction', 0):.2f}")
        report.append(f"HEDGE EFFICIENCY: {portfolio.get('hedge_efficiency', 0):.1%}")
        report.append("")
        
        report.append("=" * 60)
        
        return "\n".join(report)


    def calculate_hedge_cost(
        self,
        position: Dict,
        hedge_market: Dict,
        hedge_side: str,
        fees_per_contract: float = 0.02
    ) -> Dict:
        """
        Calculate cost to go delta neutral by buying opposite side.
        
        Args:
            position: Current position to hedge
            hedge_market: Market to use for hedging
            hedge_side: Side to buy ('YES' or 'NO')
            fees_per_contract: Trading fee per contract (default: $0.02)
            
        Returns:
            Dictionary with hedge cost and exposure details
        """
        # Calculate current position delta
        position_delta = self.calculate_delta(position)
        
        # Calculate hedge delta per contract
        hedge_price = hedge_market.get('mid_price', hedge_market.get('yes_price', 50))
        hedge_delta_per_contract = hedge_price / 100.0 if hedge_side == 'YES' else -((100 - hedge_price) / 100.0)
        
        # Calculate hedge ratio to neutralize delta
        if hedge_delta_per_contract != 0:
            hedge_ratio = abs(position_delta / hedge_delta_per_contract)
        else:
            hedge_ratio = 0.0
        
        # Calculate hedge cost
        hedge_cost = hedge_price * hedge_ratio / 100.0  # In dollars
        
        # Add fees
        total_fees = hedge_ratio * fees_per_contract
        total_cost = hedge_cost + total_fees
        
        # Calculate net delta after hedge
        hedge_delta = hedge_delta_per_contract * hedge_ratio
        net_delta = position_delta + hedge_delta
        
        return {
            'position_delta': position_delta,
            'hedge_side': hedge_side,
            'hedge_market_id': hedge_market.get('market_id', hedge_market.get('id')),
            'hedge_market_title': hedge_market.get('title', ''),
            'hedge_price': hedge_price,
            'hedge_ratio': hedge_ratio,
            'hedge_cost_dollars': hedge_cost,
            'fees_dollars': total_fees,
            'total_cost_dollars': total_cost,
            'hedge_delta': hedge_delta,
            'net_delta': net_delta,
            'is_neutral': abs(net_delta) < 0.01,
            'timestamp': datetime.now().isoformat()
        }
    
    def simulate_merge_outcome(
        self,
        positions: List[Dict],
        merge_fee: float = 0.02
    ) -> Dict:
        """
        Simulate merge outcome for delta-neutral positions.
        
        Args:
            positions: List of positions (including hedges)
            merge_fee: Fee per contract for merging (default: $0.02)
            
        Returns:
            Dictionary with merge outcome analysis
        """
        if not positions:
            return {'error': 'No positions provided'}
        
        # Calculate total delta
        total_delta = sum(self.calculate_delta(pos) for pos in positions)
        
        # Calculate total cost
        total_cost = sum(
            pos.get('size', 0) * pos.get('yes_price', pos.get('mid_price', 50)) / 100.0
            for pos in positions
        )
        
        # Calculate total fees
        total_fees = sum(pos.get('size', 0) * merge_fee for pos in positions)
        
        # Merge payout: $1 per pair if delta-neutral
        # Simplified: if total_delta ≈ 0, payout = number_of_pairs * $1
        number_of_pairs = len(positions) // 2  # Assuming pairs
        merge_payout = number_of_pairs * 1.0 if abs(total_delta) < 0.01 else 0.0
        
        # Calculate P/L
        net_pnl = merge_payout - total_cost - total_fees
        
        return {
            'total_delta': total_delta,
            'total_cost_dollars': total_cost,
            'total_fees_dollars': total_fees,
            'merge_payout_dollars': merge_payout,
            'net_pnl_dollars': net_pnl,
            'is_delta_neutral': abs(total_delta) < 0.01,
            'number_of_pairs': number_of_pairs,
            'timestamp': datetime.now().isoformat()
        }
    
    def track_positions(self, positions: List[Dict]) -> pd.DataFrame:
        """
        Create a simple position tracker DataFrame.
        
        Args:
            positions: List of position dictionaries
            
        Returns:
            DataFrame with position tracking information
        """
        if not positions:
            return pd.DataFrame()
        
        # Calculate delta for each position
        tracked_positions = []
        for pos in positions:
            delta = self.calculate_delta(pos)
            cost = pos.get('size', 0) * pos.get('yes_price', pos.get('mid_price', 50)) / 100.0
            
            tracked_positions.append({
                'market_id': pos.get('market_id', pos.get('id', '')),
                'title': pos.get('title', ''),
                'side': pos.get('side', ''),
                'size': pos.get('size', 0),
                'price': pos.get('yes_price', pos.get('mid_price', 50)),
                'delta': delta,
                'cost_dollars': cost,
                'timestamp': pos.get('timestamp', datetime.now().isoformat())
            })
        
        df = pd.DataFrame(tracked_positions)
        
        # Add summary columns
        df['exposure_dollars'] = df['delta'].abs() * 100.0
        
        return df


# Convenience functions for quick access
def calculate_delta(position: Dict) -> float:
    """Quick access to delta calculation."""
    hedger = DeltaNeutralHedger()
    return hedger.calculate_delta(position)


def find_hedges(positions: List[Dict], markets: List[Dict]) -> List[Dict]:
    """Quick access to hedge pair finding."""
    hedger = DeltaNeutralHedger()
    return hedger.find_hedge_pairs(positions, markets)


if __name__ == "__main__":
    # Test the hedger
    print("Testing Delta-Neutral Hedger...")
    
    hedger = DeltaNeutralHedger()
    
    # Test delta calculation
    print("\nTesting delta calculation...")
    position1 = {
        'market_id': 'market-1',
        'title': 'Will it rain tomorrow?',
        'side': 'YES',
        'size': 10,
        'yes_price': 55,
        'category': 'weather'
    }
    
    delta1 = hedger.calculate_delta(position1)
    print(f"Position 1 delta: {delta1}")
    
    position2 = {
        'market_id': 'market-2',
        'title': 'Will it be sunny tomorrow?',
        'side': 'NO',
        'size': 5,
        'yes_price': 45,
        'category': 'weather'
    }
    
    delta2 = hedger.calculate_delta(position2)
    print(f"Position 2 delta: {delta2}")
    
    # Test portfolio delta
    print("\nTesting portfolio delta...")
    portfolio_delta = hedger.calculate_portfolio_delta([position1, position2])
    print(f"Portfolio delta: {portfolio_delta}")
    
    # Test hedge pair finding
    print("\nTesting hedge pair finding...")
    markets = [
        {
            'id': 'market-3',
            'title': 'Will temperature exceed 80°F?',
            'yes_price': 60,
            'category': 'weather'
        },
        {
            'id': 'market-4',
            'title': 'Will it snow tomorrow?',
            'yes_price': 20,
            'category': 'weather'
        }
    ]
    
    hedge_pairs = hedger.find_hedge_pairs([position1], markets)
    print(f"Found {len(hedge_pairs)} hedge pairs")
    for pair in hedge_pairs:
        print(f"  - {pair.get('hedge_market_title')} (ratio: {pair.get('hedge_ratio'):.2f})")
    
    # Test delta-neutral portfolio creation
    print("\nTesting delta-neutral portfolio creation...")
    portfolio = hedger.create_delta_neutral_portfolio([position1], markets)
    print(f"Original delta: {portfolio.get('original_delta'):.2f}")
    print(f"Hedged delta: {portfolio.get('hedged_delta'):.2f}")
    print(f"Delta reduction: {portfolio.get('delta_reduction'):.2f}")
    
    # Test hedge report
    print("\nGenerating hedge report...")
    report = hedger.generate_hedge_report(portfolio)
    print(report)
    
    # Test optimal hedge
    print("\nTesting optimal hedge...")
    optimal_hedge = hedger.optimize_hedge(position1, markets)
    if optimal_hedge:
        print(f"Optimal hedge: {optimal_hedge.get('title')}")
        print(f"  Side: {optimal_hedge.get('side')}, Size: {optimal_hedge.get('size'):.2f}")
        print(f"  Cost: ${optimal_hedge.get('cost_dollars'):.2f}")
        print(f"  Efficiency: {optimal_hedge.get('efficiency'):.2f}")
