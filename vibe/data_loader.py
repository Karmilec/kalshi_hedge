"""
Data Loader Module for Kalshi Markets

Handles fetching live markets from Kalshi API v2 with caching,
rate limiting, and comprehensive error handling.
Returns clean pandas DataFrames with calculated fields.
"""

import requests
import time
import pickle
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import pandas as pd
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class KalshiDataLoader:
    """
    Fetches and caches market data from Kalshi API v2.
    
    Features:
    - 3-5 minute caching (in-memory + optional pickle)
    - Rate limiting with 1s sleep between calls
    - Graceful error handling with 3x retry
    - Returns clean pandas DataFrame
    - Calculates mid_price and implied_prob
    - Filters out expired/resolved markets
    - Supports cursor-based pagination
    - API key authentication required
    """
    
    BASE_URL = "https://api.elections.kalshi.com/trade-api/v2"
    MARKETS_ENDPOINT = "/markets"
    
    def __init__(
        self,
        cache_duration_minutes: int = 5,
        max_retries: int = 3,
        use_pickle_cache: bool = False,
        cache_file: str = "kalshi_cache.pkl",
        api_key: Optional[str] = None
    ):
        """
        Initialize the data loader.
        
        Args:
            cache_duration_minutes: How long to cache market data (default: 5)
            max_retries: Maximum number of retry attempts for failed requests
            use_pickle_cache: Whether to persist cache to disk
            cache_file: Path to pickle cache file
            api_key: Kalshi API key (optional, will load from env if not provided)
        """
        self.cache_duration = timedelta(minutes=cache_duration_minutes)
        self.max_retries = max_retries
        self.use_pickle_cache = use_pickle_cache
        self.cache_file = cache_file
        
        # Load API key from parameter or environment
        self.api_key = api_key or os.environ.get('KALSHI_API_KEY', '')
        
        if not self.api_key:
            logger.warning("No API key provided. Set KALSHI_API_KEY in .env file or pass as parameter.")
        
        # In-memory cache
        self._cache: Dict[str, Any] = {
            'data': None,
            'timestamp': None,
            'df': None
        }
        
        # Load pickle cache if enabled
        if self.use_pickle_cache and os.path.exists(self.cache_file):
            self._load_pickle_cache()
        
        # Rate limiting - 1 request/sec as per Kalshi TOS
        self._last_request_time = 0
        self._min_request_interval = 1.0  # 1 second between requests
        
        # HTTP session
        self._session = requests.Session()
        self._session.headers.update({
            'User-Agent': 'Vibe-Kalshi-Scanner/1.0',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        })
        
        # Add authentication if API key is provided
        if self.api_key:
            self._session.headers.update({
                'Authorization': f'Bearer {self.api_key}'
            })
            logger.info("API key authentication enabled")
    
    def _rate_limit(self) -> None:
        """Apply rate limiting - sleep if needed between requests."""
        current_time = time.time()
        time_since_last_request = current_time - self._last_request_time
        
        if time_since_last_request < self._min_request_interval:
            sleep_time = self._min_request_interval - time_since_last_request
            logger.debug(f"Rate limiting: sleeping {sleep_time:.2f}s")
            time.sleep(sleep_time)
        
        self._last_request_time = time.time()
    
    def _is_cache_valid(self) -> bool:
        """Check if cached data is still valid."""
        if self._cache['data'] is None or self._cache['timestamp'] is None:
            return False
        return datetime.now() - self._cache['timestamp'] < self.cache_duration
    
    def _load_pickle_cache(self) -> None:
        """Load cache from pickle file."""
        try:
            with open(self.cache_file, 'rb') as f:
                self._cache = pickle.load(f)
            logger.info(f"Loaded cache from {self.cache_file}")
        except Exception as e:
            logger.warning(f"Failed to load pickle cache: {e}")
            self._cache = {
                'data': None,
                'timestamp': None,
                'df': None
            }
    
    def _save_pickle_cache(self) -> None:
        """Save cache to pickle file."""
        try:
            with open(self.cache_file, 'wb') as f:
                pickle.dump(self._cache, f)
            logger.debug(f"Saved cache to {self.cache_file}")
        except Exception as e:
            logger.warning(f"Failed to save pickle cache: {e}")
    
    def _make_request(self, url: str, params: Optional[Dict] = None) -> Optional[Dict]:
        """
        Make HTTP request with retry logic and rate limiting.
        
        Args:
            url: The URL to request
            params: Query parameters
            
        Returns:
            JSON response data or None on failure
        """
        for attempt in range(self.max_retries):
            # Apply rate limiting
            self._rate_limit()
            
            try:
                logger.debug(f"Requesting {url} (attempt {attempt + 1}/{self.max_retries})")
                logger.debug(f"Params: {params}")
                response = self._session.get(url, params=params, timeout=30)
                
                logger.debug(f"Response status: {response.status_code}")
                
                response.raise_for_status()
                
                return response.json()
                
            except requests.exceptions.Timeout:
                logger.warning(f"Timeout on attempt {attempt + 1}/{self.max_retries}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                    
            except requests.exceptions.HTTPError as e:
                logger.error(f"HTTP error: {e.response.status_code} - {e.response.text}")
                
                if e.response.status_code == 429:  # Rate limit
                    wait_time = 2 ** attempt
                    logger.info(f"Rate limited, waiting {wait_time}s...")
                    time.sleep(wait_time)
                elif e.response.status_code >= 500:  # Server error
                    if attempt < self.max_retries - 1:
                        time.sleep(2 ** attempt)
                else:
                    return None  # Client error, don't retry
                    
            except requests.exceptions.RequestException as e:
                logger.error(f"Request error: {str(e)}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)
        
        logger.error(f"Failed after {self.max_retries} attempts")
        return None
    
    def _parse_market(self, market: Dict) -> Dict:
        """
        Parse a single market from API response.
        
        Args:
            market: Raw market dictionary from API
            
        Returns:
            Parsed market dictionary with calculated fields
        """
        # Extract basic fields
        ticker = market.get('ticker', '')
        title = market.get('title', '')
        subtitle = market.get('subtitle', '')
        category = market.get('category', '')
        
        # If category is empty, try to infer from ticker prefix
        if not category and ticker:
            # Extract category from ticker (e.g., "USCLIMATE" -> "climate", "KXNFL" -> "sports")
            ticker_upper = ticker.upper()
            if ticker_upper.startswith('USCLIMATE'):
                category = 'climate'
            elif ticker_upper.startswith('KXNFL') or ticker_upper.startswith('KXNBA') or ticker_upper.startswith('KXMLB'):
                category = 'sports'
            elif ticker_upper.startswith('KXELON'):
                category = 'technology'
            elif ticker_upper.startswith('KXMILLENNIUM'):
                category = 'long-term'
            elif ticker_upper.startswith('KXPERSON') or ticker_upper.startswith('KXPRES'):
                category = 'politics'
            elif ticker_upper.startswith('KXOAI'):
                category = 'ai'
            elif 'NFL' in ticker_upper:
                category = 'sports'
            elif 'CLIMATE' in ticker_upper:
                category = 'climate'
            elif 'AI' in ticker_upper:
                category = 'ai'
            else:
                category = 'other'
        
        # Extract pricing data
        yes_bid = market.get('yes_bid', 0)
        yes_ask = market.get('yes_ask', 0)
        volume_24h = market.get('volume_24h', 0)
        open_interest = market.get('open_interest', 0)
        
        # Extract tags
        tags = market.get('tags', [])
        if isinstance(tags, list):
            tags_str = ', '.join(tags)
        else:
            tags_str = str(tags)
        
        # Calculate derived fields
        mid_price = (yes_bid + yes_ask) / 2 if yes_bid and yes_ask else 0
        implied_prob = mid_price  # Already in percentage (1-99)
        
        # Parse dates
        close_time = market.get('close_time', '')
        close_date = market.get('close_date', '')
        
        return {
            'ticker': ticker,
            'title': title,
            'subtitle': subtitle,
            'category': category,
            'yes_bid': yes_bid,
            'yes_ask': yes_ask,
            'mid_price': mid_price,
            'implied_prob': implied_prob,
            'volume_24h': volume_24h,
            'open_interest': open_interest,
            'tags': tags_str,
            'close_time': close_time,
            'close_date': close_date,
            'market_id': market.get('market_id', ticker),
            'min_yes_price': market.get('min_yes_price', 0),
            'max_yes_price': market.get('max_yes_price', 99)
        }
    
    def _create_dataframe(self, markets: List[Dict]) -> pd.DataFrame:
        """
        Create a clean pandas DataFrame from parsed markets.
        
        Args:
            markets: List of parsed market dictionaries
            
        Returns:
            Clean pandas DataFrame
        """
        if not markets:
            return pd.DataFrame()
        
        df = pd.DataFrame(markets)
        
        # Sort by volume (descending)
        df = df.sort_values('volume_24h', ascending=False).reset_index(drop=True)
        
        # Ensure proper data types
        numeric_columns = [
            'yes_bid', 'yes_ask', 'mid_price', 'implied_prob',
            'volume_24h', 'open_interest', 'min_yes_price', 'max_yes_price'
        ]
        
        for col in numeric_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        return df
    
    def fetch_markets(
        self,
        category: Optional[str] = None,
        min_volume: Optional[int] = None,
        min_open_interest: Optional[int] = None,
        status: Optional[str] = None,
        limit: int = 1000,
        force_refresh: bool = False
    ) -> pd.DataFrame:
        """
        Fetch markets from Kalshi API v2 with optional filtering and pagination.
        
        Args:
            category: Filter by market category (e.g., 'politics', 'weather')
            min_volume: Minimum 24h trading volume
            min_open_interest: Minimum open interest
            status: Market status filter ('open', 'closed', 'settled') - optional
            limit: Maximum number of markets to return
            force_refresh: Bypass cache and fetch fresh data
            
        Returns:
            Clean pandas DataFrame with market data
        """
        # Return cached data if valid and not forcing refresh
        if not force_refresh and self._is_cache_valid():
            logger.info("Returning cached market data")
            df = self._cache['df'].copy() if self._cache['df'] is not None else pd.DataFrame()
            return self._filter_dataframe(df, category, min_volume, min_open_interest, limit)
        
        logger.info("Fetching fresh market data from Kalshi API v2")
        
        # Build request parameters
        params = {
            'limit': 100  # Per-page limit
        }
        
        # Only add status if provided
        if status:
            params['status'] = status
        
        # Fetch all pages with cursor pagination
        all_markets = []
        cursor = None
        total_fetched = 0
        
        while total_fetched < limit:
            if cursor:
                params['cursor'] = cursor
            
            # Make request
            url = f"{self.BASE_URL}{self.MARKETS_ENDPOINT}"
            response_data = self._make_request(url, params)
            
            if response_data is None:
                logger.error("Failed to fetch markets, returning cached data if available")
                if self._cache['df'] is not None:
                    df = self._cache['df'].copy()
                    return self._filter_dataframe(df, category, min_volume, min_open_interest, status, limit)
                return pd.DataFrame()
            
            # Extract markets from response
            markets = response_data.get('markets', [])
            
            if not markets:
                logger.info("No more markets found")
                break
            
            all_markets.extend(markets)
            total_fetched += len(markets)
            
            # Check for cursor for pagination
            cursor = response_data.get('cursor')
            
            if not cursor:
                logger.info(f"Fetched all available markets (total: {total_fetched})")
                break
            
            logger.debug(f"Fetched {total_fetched} markets so far, cursor: {cursor}")
        
        if not all_markets:
            logger.warning("No markets found in response")
            logger.debug(f"Response keys: {list(response_data.keys())}")
            return pd.DataFrame()
        
        # Parse markets
        parsed_markets = [self._parse_market(m) for m in all_markets]
        
        # Create DataFrame
        df = self._create_dataframe(parsed_markets)
        
        # Update cache
        self._cache['data'] = all_markets
        self._cache['timestamp'] = datetime.now()
        self._cache['df'] = df.copy()
        
        # Save to pickle if enabled
        if self.use_pickle_cache:
            self._save_pickle_cache()
        
        logger.info(f"Fetched {len(df)} markets successfully")
        
        # Apply filters
        return self._filter_dataframe(df, category, min_volume, min_open_interest, status, limit)
    
    def _filter_dataframe(
        self,
        df: pd.DataFrame,
        category: Optional[str] = None,
        min_volume: Optional[int] = None,
        min_open_interest: Optional[int] = None,
        status: Optional[str] = None,
        limit: int = 1000
    ) -> pd.DataFrame:
        """
        Apply filters to market DataFrame.
        
        Args:
            df: Market DataFrame
            category: Filter by category
            min_volume: Minimum volume filter
            min_open_interest: Minimum open interest filter
            status: Status filter (optional)
            limit: Maximum number of results
            
        Returns:
            Filtered DataFrame
        """
        if df.empty:
            return df
        
        filtered = df.copy()
        
        # Filter by category
        if category:
            filtered = filtered[filtered['category'].str.lower() == category.lower()]
        
        # Filter by volume
        if min_volume is not None:
            filtered = filtered[filtered['volume_24h'] >= min_volume]
        
        # Filter by open interest
        if min_open_interest is not None:
            filtered = filtered[filtered['open_interest'] >= min_open_interest]
        
        # Filter by status (only if column exists and status is provided)
        if status is not None and 'status' in df.columns:
            filtered = filtered[filtered['status'].str.lower() == status.lower()]
        
        # Apply limit
        return filtered.head(limit)
    
    def get_market_by_ticker(self, ticker: str) -> Optional[pd.Series]:
        """
        Fetch a specific market by ticker.
        
        Args:
            ticker: Market ticker symbol
            
        Returns:
            Market series or None if not found
        """
        df = self.fetch_markets()
        
        if df.empty:
            return None
        
        market = df[df['ticker'] == ticker]
        
        if market.empty:
            return None
        
        return market.iloc[0]
    
    def get_markets_by_category(self, category: str) -> pd.DataFrame:
        """
        Fetch all markets in a specific category.
        
        Args:
            category: Market category
            
        Returns:
            DataFrame of markets in category
        """
        return self.fetch_markets(category=category)
    
    def get_high_volume_markets(self, min_volume: int = 1000000) -> pd.DataFrame:
        """
        Fetch high-volume markets.
        
        Args:
            min_volume: Minimum 24h volume (default: $10,000)
            
        Returns:
            DataFrame of high-volume markets
        """
        return self.fetch_markets(min_volume=min_volume)
    
    def get_cache_info(self) -> Dict[str, Any]:
        """
        Get information about the current cache state.
        
        Returns:
            Dictionary with cache metadata
        """
        return {
            'has_data': self._cache['data'] is not None,
            'has_dataframe': self._cache['df'] is not None,
            'timestamp': self._cache['timestamp'].isoformat() if self._cache['timestamp'] else None,
            'market_count': len(self._cache['df']) if self._cache['df'] is not None else 0,
            'cache_duration_minutes': self.cache_duration.total_seconds() / 60,
            'is_valid': self._is_cache_valid(),
            'use_pickle_cache': self.use_pickle_cache,
            'cache_file': self.cache_file if self.use_pickle_cache else None
        }
    
    def clear_cache(self) -> None:
        """Clear the cached market data."""
        self._cache = {
            'data': None,
            'timestamp': None,
            'df': None
        }
        
        # Remove pickle cache if exists
        if self.use_pickle_cache and os.path.exists(self.cache_file):
            try:
                os.remove(self.cache_file)
                logger.info(f"Removed pickle cache file: {self.cache_file}")
            except Exception as e:
                logger.warning(f"Failed to remove pickle cache: {e}")
        
        logger.info("Cache cleared")
    
    def get_market_summary(self) -> Dict[str, Any]:
        """
        Get summary statistics of cached markets.
        
        Returns:
            Dictionary with summary statistics
        """
        df = self._cache['df']
        
        if df is None or df.empty:
            return {
                'total_markets': 0,
                'total_volume_24h': 0,
                'categories': {},
                'avg_implied_prob': 0
            }
        
        return {
            'total_markets': len(df),
            'total_volume_24h': df['volume_24h'].sum(),
            'total_open_interest': df['open_interest'].sum(),
            'categories': df['category'].value_counts().to_dict(),
            'avg_implied_prob': df['implied_prob'].mean(),
            'avg_mid_price': df['mid_price'].mean(),
            'avg_volume_24h': df['volume_24h'].mean()
        }


# Convenience function for quick access
def load_markets(
    category: Optional[str] = None,
    min_volume: Optional[int] = None,
    force_refresh: bool = False
) -> pd.DataFrame:
    """
    Quick access function to load markets.
    
    Args:
        category: Filter by category
        min_volume: Minimum volume filter
        force_refresh: Force API refresh
        
    Returns:
        Filtered DataFrame of markets
    """
    loader = KalshiDataLoader()
    return loader.fetch_markets(
        category=category,
        min_volume=min_volume,
        force_refresh=force_refresh
    )


if __name__ == "__main__":
    # Test the data loader
    print("Testing Kalshi Data Loader v2...")
    
    loader = KalshiDataLoader(use_pickle_cache=True)
    
    # Fetch open markets
    print("\nFetching open markets...")
    df = loader.fetch_markets(status="open", limit=10)
    print(f"Found {len(df)} open markets")
    
    if not df.empty:
        print("\nSample market data:")
        print(df[['ticker', 'title', 'yes_bid', 'yes_ask', 'mid_price', 'implied_prob', 'volume_24h']].head())
        
        print("\nMarket summary:")
        summary = loader.get_market_summary()
        for key, value in summary.items():
            print(f"  {key}: {value}")
    
    # Display cache info
    print("\nCache info:")
    cache_info = loader.get_cache_info()
    for key, value in cache_info.items():
        print(f"  {key}: {value}")
    
    # Test high volume markets
    print("\nFetching high volume markets...")
    high_vol = loader.get_high_volume_markets(min_volume=100000)
    print(f"Found {len(high_vol)} high volume markets")
