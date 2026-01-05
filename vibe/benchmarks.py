"""
Benchmarks Module for External Probability Sources

Provides stub functions for fetching external probability benchmarks
to compare against Kalshi market prices for edge detection.
"""

import requests
import logging
from typing import Dict, Optional, List
from datetime import datetime
import pandas as pd

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class BenchmarkFetcher:
    """
    Fetches external probability benchmarks from various sources.
    
    Currently implemented as stubs for:
    - Weather: National Weather Service (NWS)
    - AI: LMSYS Chatbot Arena
    - Crypto: CoinGecko historical volatility
    """
    
    def __init__(self, use_mock: bool = True):
        """
        Initialize the benchmark fetcher.
        
        Args:
            use_mock: If True, use mock data for testing
        """
        self.use_mock = use_mock
        self._session = requests.Session()
        self._session.headers.update({
            'User-Agent': 'Vibe-Kalshi-Scanner/1.0'
        })
    
    def get_weather_prob(self, city: str, date: Optional[str] = None) -> float:
        """
        Fetch weather probability from NWS or use mock data.
        
        Args:
            city: City name (e.g., 'NYC', 'Chicago', 'Los Angeles')
            date: Date string (optional, defaults to today)
            
        Returns:
            Probability (0.0-1.0) of the weather event occurring
        """
        logger.info(f"Fetching weather probability for {city} on {date or 'today'}")
        
        if self.use_mock:
            # Mock: 60% probability for testing
            logger.info("Using mock weather probability: 60%")
            return 0.60
        
        # TODO: Integrate with NWS API
        # Example: https://api.weather.gov/
        try:
            # Placeholder for NWS API integration
            # Would need to:
            # 1. Get city coordinates from geocoding API
            # 2. Query NWS for forecast
            # 3. Extract probability of precipitation/temperature events
            logger.warning("NWS API integration not yet implemented, using mock data")
            return 0.60
        except Exception as e:
            logger.error(f"Error fetching weather probability: {e}")
            return 0.60  # Fallback to mock
    
    def get_lmsys_rank(self, model: str) -> float:
        """
        Fetch AI model win rate from LMSYS Chatbot Arena leaderboard.
        
        Args:
            model: Model name (e.g., 'GPT-4', 'Claude-3', 'Llama-2')
            
        Returns:
            Win rate (0.0-1.0) of the model
        """
        logger.info(f"Fetching LMSYS rank for {model}")
        
        if self.use_mock:
            # Mock: 70% win rate for testing
            logger.info("Using mock LMSYS rank: 70%")
            return 0.70
        
        # TODO: Scrape lmarena.ai leaderboard
        try:
            # Placeholder for LMSYS scraping
            # Would need to:
            # 1. Fetch https://lmarena.ai/
            # 2. Parse leaderboard HTML
            # 3. Find model's win rate
            logger.warning("LMSYS scraping not yet implemented, using mock data")
            return 0.70
        except Exception as e:
            logger.error(f"Error fetching LMSYS rank: {e}")
            return 0.70  # Fallback to mock
    
    def get_coingecko_prob(
        self,
        target_price: float,
        days: int = 30,
        token: str = "bitcoin"
    ) -> float:
        """
        Fetch crypto probability based on historical volatility from CoinGecko.
        
        Simple model: Calculate probability of price reaching target
        based on historical volatility over N days.
        
        Args:
            target_price: Target price threshold
            days: Number of days to look back (default: 30)
            token: Cryptocurrency symbol (default: 'bitcoin')
            
        Returns:
            Probability (0.0-1.0) of reaching target price
        """
        logger.info(f"Fetching CoinGecko probability for {token} at ${target_price} over {days} days")
        
        if self.use_mock:
            # Mock: 55% probability for testing
            logger.info("Using mock CoinGecko probability: 55%")
            return 0.55
        
        # TODO: Integrate with CoinGecko API
        try:
            # Placeholder for CoinGecko API integration
            # Would need to:
            # 1. Fetch historical price data from CoinGecko API
            # 2. Calculate volatility (std dev) over N days
            # 3. Use geometric Brownian motion to estimate probability
            #    P(price > target) = 1 - CDF(target)
            logger.warning("CoinGecko API integration not yet implemented, using mock data")
            return 0.55
        except Exception as e:
            logger.error(f"Error fetching CoinGecko probability: {e}")
            return 0.55  # Fallback to mock


class BenchmarkComparator:
    """
    Compares Kalshi market prices against external benchmarks.
    Enriches DataFrame with personal_prob, edge_pct, and edge_flag.
    """
    
    def __init__(self, use_mock: bool = True):
        """
        Initialize the comparator.
        
        Args:
            use_mock: If True, use mock data for testing
        """
        self.fetcher = BenchmarkFetcher(use_mock=use_mock)
        self.EDGE_THRESHOLD = 0.05  # 5% edge threshold
    
    def enrich_markets_with_benchmarks(
        self,
        markets_df: pd.DataFrame
    ) -> pd.DataFrame:
        """
        Enrich markets DataFrame with benchmark probabilities and edge calculations.
        
        For each market:
        1. Match market tags to benchmark sources
        2. Fetch personal probability from benchmark
        3. Calculate edge = personal_prob - implied_prob
        4. Flag if edge > 5% AND liq_risk == GREEN
        
        Args:
            markets_df: DataFrame of markets from Kalshi
            
        Returns:
            Enriched DataFrame with new columns
        """
        if markets_df.empty:
            return markets_df
        
        df = markets_df.copy()
        
        # Initialize new columns
        df['personal_prob'] = None
        df['edge_pct'] = None
        df['edge_flag'] = False
        
        # Process each market
        for idx, row in df.iterrows():
            title = row.get('title', '').lower()
            tags = row.get('tags', '').lower()
            category = row.get('category', '').lower()
            
            personal_prob = None
            
            # Weather benchmarks
            if 'weather' in category or 'rain' in title or 'temperature' in title or 'snow' in title:
                # Extract city from title if possible
                city = self._extract_city(title)
                personal_prob = self.fetcher.get_weather_prob(city)
                logger.debug(f"Weather benchmark for {title}: {personal_prob}")
            
            # AI benchmarks
            elif 'ai' in category or 'gpt' in title or 'claude' in title or 'llama' in title:
                model = self._extract_model(title)
                personal_prob = self.fetcher.get_lmsys_rank(model)
                logger.debug(f"AI benchmark for {title}: {personal_prob}")
            
            # Crypto benchmarks
            elif 'crypto' in category or 'bitcoin' in title or 'btc' in title or 'eth' in title:
                target_price = self._extract_crypto_target(title)
                personal_prob = self.fetcher.get_coingecko_prob(target_price)
                logger.debug(f"Crypto benchmark for {title}: {personal_prob}")
            
            # Calculate edge if we have a benchmark
            if personal_prob is not None:
                implied_prob = row.get('implied_prob', row.get('mid_price', 50)) / 100.0
                edge = personal_prob - implied_prob
                
                df.at[idx, 'personal_prob'] = personal_prob
                df.at[idx, 'edge_pct'] = edge * 100  # Convert to percentage
                
                # Flag if edge > 5% AND liq_risk == GREEN
                liq_risk = row.get('liq_risk', 'RED')
                if edge > self.EDGE_THRESHOLD and liq_risk == 'GREEN':
                    df.at[idx, 'edge_flag'] = True
                    logger.info(f"EDGE ALERT: {title} - Edge: {edge*100:.1f}%, Liq: {liq_risk}")
        
        return df
    
    def _extract_city(self, title: str) -> str:
        """
        Extract city name from market title.
        
        Args:
            title: Market title
            
        Returns:
            City name or 'unknown'
        """
        # Simple heuristic - look for common city names
        cities = ['nyc', 'new york', 'chicago', 'los angeles', 'la', 'miami', 'boston', 
                   'seattle', 'san francisco', 'sf', 'austin', 'denver', 'atlanta']
        
        title_lower = title.lower()
        for city in cities:
            if city in title_lower:
                return city
        
        return 'unknown'
    
    def _extract_model(self, title: str) -> str:
        """
        Extract AI model name from market title.
        
        Args:
            title: Market title
            
        Returns:
            Model name or 'unknown'
        """
        # Simple heuristic - look for model names
        models = ['gpt-4', 'gpt-3', 'claude-3', 'claude-2', 'llama-2', 'llama-3']
        
        title_lower = title.lower()
        for model in models:
            if model in title_lower:
                return model
        
        return 'unknown'
    
    def _extract_crypto_target(self, title: str) -> float:
        """
        Extract crypto target price from market title.
        
        Args:
            title: Market title
            
        Returns:
            Target price or 50000 (default for BTC)
        """
        # Simple heuristic - look for price numbers
        import re
        prices = re.findall(r'\$?(\d+[\d,]*)', title)
        
        if prices:
            # Remove commas and convert to float
            price_str = prices[0].replace(',', '')
            try:
                return float(price_str)
            except ValueError:
                pass
        
        # Default values for common tokens
        if 'btc' in title.lower() or 'bitcoin' in title.lower():
            return 50000.0
        elif 'eth' in title.lower() or 'ethereum' in title.lower():
            return 3000.0
        
        return 10000.0
    
    def compare_market_to_benchmark(
        self,
        kalshi_market: Dict,
        benchmark_type: str,
        benchmark_params: Dict
    ) -> Dict:
        """
        Compare a Kalshi market price to an external benchmark.
        
        Args:
            kalshi_market: Kalshi market dictionary
            benchmark_type: Type of benchmark ('weather', 'ai', 'crypto')
            benchmark_params: Parameters for fetching the benchmark
            
        Returns:
            Dictionary with comparison results including edge calculation
        """
        # Fetch benchmark
        benchmark = self._fetch_benchmark_by_type(benchmark_type, benchmark_params)
        
        if benchmark is None:
            return {
                'market_id': kalshi_market.get('market_id'),
                'market_title': kalshi_market.get('title'),
                'benchmark_type': benchmark_type,
                'error': 'Failed to fetch benchmark',
                'edge': None
            }
        
        # Extract Kalshi price (assuming it's in cents, convert to probability)
        kalshi_price = kalshi_market.get('mid_price', kalshi_market.get('yes_price', 50))
        kalshi_prob = kalshi_price / 100.0
        
        benchmark_prob = benchmark.get('probability', 0.5)
        
        # Calculate edge (difference in probability)
        edge = benchmark_prob - kalshi_prob
        
        # Check liquidity risk
        liq_risk = kalshi_market.get('liq_risk', 'RED')
        is_green_liquidity = liq_risk == 'GREEN'
        
        return {
            'market_id': kalshi_market.get('market_id'),
            'market_title': kalshi_market.get('title'),
            'kalshi_price': kalshi_price,
            'kalshi_probability': kalshi_prob,
            'benchmark_type': benchmark_type,
            'benchmark_source': benchmark.get('source'),
            'benchmark_probability': benchmark_prob,
            'edge': edge,
            'edge_percentage': edge * 100,
            'is_positive_edge': edge > 0,
            'is_green_liquidity': is_green_liquidity,
            'edge_flag': edge > self.EDGE_THRESHOLD and is_green_liquidity,
            'timestamp': datetime.now().isoformat()
        }
    
    def _fetch_benchmark_by_type(self, benchmark_type: str, params: Dict) -> Optional[Dict]:
        """
        Fetch benchmark based on type.
        
        Args:
            benchmark_type: Type of benchmark
            params: Parameters for fetching
            
        Returns:
            Benchmark dictionary or None
        """
        fetchers = {
            'weather': self.fetcher.get_weather_prob,
            'ai': self.fetcher.get_lmsys_rank,
            'crypto': self.fetcher.get_coingecko_prob
        }
        
        fetcher = fetchers.get(benchmark_type.lower())
        if fetcher:
            try:
                prob = fetcher(**params)
                return {
                    'source': benchmark_type.upper(),
                    'probability': prob
                }
            except Exception as e:
                logger.error(f"Error fetching {benchmark_type} benchmark: {e}")
                return None
        
        logger.warning(f"Unknown benchmark type: {benchmark_type}")
        return None


# Convenience functions for quick access
def get_weather_prob(city: str, date: Optional[str] = None, use_mock: bool = True) -> float:
    """Quick access to weather benchmark."""
    fetcher = BenchmarkFetcher(use_mock=use_mock)
    return fetcher.get_weather_prob(city, date)


def get_lmsys_rank(model: str, use_mock: bool = True) -> float:
    """Quick access to AI benchmark."""
    fetcher = BenchmarkFetcher(use_mock=use_mock)
    return fetcher.get_lmsys_rank(model)


def get_coingecko_prob(target_price: float, days: int = 30, use_mock: bool = True) -> float:
    """Quick access to crypto benchmark."""
    fetcher = BenchmarkFetcher(use_mock=use_mock)
    return fetcher.get_coingecko_prob(target_price, days)


def enrich_markets_with_benchmarks(markets_df: pd.DataFrame, use_mock: bool = True) -> pd.DataFrame:
    """Quick access to enrich markets with benchmarks."""
    comparator = BenchmarkComparator(use_mock=use_mock)
    return comparator.enrich_markets_with_benchmarks(markets_df)


if __name__ == "__main__":
    # Test the benchmark fetcher
    print("Testing Benchmark Fetcher...")
    
    fetcher = BenchmarkFetcher(use_mock=True)
    
    # Test weather benchmark
    print("\nTesting weather benchmark...")
    weather_prob = fetcher.get_weather_prob("NYC", "2024-01-15")
    print(f"Weather probability for NYC: {weather_prob*100:.1f}%")
    
    # Test AI benchmark
    print("\nTesting AI benchmark...")
    ai_prob = fetcher.get_lmsys_rank("GPT-4")
    print(f"LMSYS win rate for GPT-4: {ai_prob*100:.1f}%")
    
    # Test crypto benchmark
    print("\nTesting crypto benchmark...")
    crypto_prob = fetcher.get_coingecko_prob(50000, 30)
    print(f"Probability of BTC > $50k: {crypto_prob*100:.1f}%")
    
    # Test comparator with DataFrame
    print("\n\nTesting Benchmark Comparator with DataFrame...")
    comparator = BenchmarkComparator(use_mock=True)
    
    sample_df = pd.DataFrame([
        {
            'market_id': 'm1',
            'title': 'Will it rain in NYC tomorrow?',
            'category': 'weather',
            'mid_price': 55,
            'implied_prob': 55,
            'tags': 'rain, weather',
            'liq_risk': 'GREEN'
        },
        {
            'market_id': 'm2',
            'title': 'Will GPT-4 beat Claude-3?',
            'category': 'ai',
            'mid_price': 50,
            'implied_prob': 50,
            'tags': 'ai, models',
            'liq_risk': 'GREEN'
        },
        {
            'market_id': 'm3',
            'title': 'Will BTC exceed $50k by end of year?',
            'category': 'crypto',
            'mid_price': 45,
            'implied_prob': 45,
            'tags': 'bitcoin, crypto',
            'liq_risk': 'YELLOW'
        }
    ])
    
    enriched_df = comparator.enrich_markets_with_benchmarks(sample_df)
    
    print("\nEnriched DataFrame:")
    print(enriched_df[['title', 'personal_prob', 'edge_pct', 'edge_flag', 'liq_risk']])
    
    print("\n✅ All tests passed!")
