"""
Kalshi Market Scanner
=====================
A production-ready script to fetch and analyze Kalshi prediction market data.

Features:
- Fetches all open markets with automatic pagination
- Rate limiting and retry logic for reliability
- 5-minute cache to reduce API calls
- Liquidity risk assessment
- Clean pandas DataFrame output
"""

import requests
import pandas as pd
import time
import pickle
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from pathlib import Path


class KalshiScanner:
    """Scanner for Kalshi prediction markets with caching and error handling."""
    
    # Updated API endpoint (API moved from trading-api.kalshi.com)
    BASE_URL = "https://api.elections.kalshi.com/trade-api/v2"
    CACHE_FILE = "kalshi_cache.pkl"
    CACHE_DURATION = timedelta(minutes=5)
    
    def __init__(self, 
                 rate_limit_delay: float = 1.5,
                 max_retries: int = 3,
                 cache_dir: Optional[str] = None):
        """
        Initialize the Kalshi scanner.
        
        Args:
            rate_limit_delay: Seconds to wait between API calls (default 1.5s)
            max_retries: Maximum number of retry attempts for failed requests
            cache_dir: Directory for cache file (default: current directory)
        """
        self.rate_limit_delay = rate_limit_delay
        self.max_retries = max_retries
        self.cache_dir = Path(cache_dir) if cache_dir else Path.cwd()
        self.cache_path = self.cache_dir / self.CACHE_FILE
        
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Optional[Dict]:
        """
        Make an HTTP request with retry logic and error handling.
        
        Args:
            endpoint: API endpoint path
            params: Query parameters
            
        Returns:
            JSON response as dict, or None if all retries failed
        """
        url = f"{self.BASE_URL}/{endpoint}"
        
        for attempt in range(self.max_retries):
            try:
                # Make request with minimal configuration for public endpoint
                # Some proxies/CDNs can reject requests with custom headers
                response = requests.get(url, params=params, timeout=15)
                
                # Check if response is successful
                if response.status_code == 200:
                    try:
                        return response.json()
                    except ValueError as e:
                        print(f"⚠️  JSON parse error on attempt {attempt + 1}/{self.max_retries}: {e}")
                        print(f"    Response text: {response.text[:200]}")
                        time.sleep(2 ** attempt)
                        continue
                
                elif response.status_code == 429:
                    # Rate limited - wait longer
                    wait_time = (attempt + 1) * 5
                    print(f"⚠️  Rate limited (429). Waiting {wait_time}s before retry...")
                    time.sleep(wait_time)
                    continue
                    
                elif response.status_code == 401:
                    # 401 on public endpoint - this is unusual but can happen
                    # Could be proxy/CDN issue, regional blocking, or API change
                    wait_time = 2 ** attempt
                    print(f"⚠️  Got 401 Unauthorized (attempt {attempt + 1}/{self.max_retries})")
                    print(f"    URL: {url}")
                    print(f"    This shouldn't happen for public endpoints!")
                    print(f"    Possible causes: proxy/CDN issue, regional blocking, or API change")
                    print(f"    Waiting {wait_time}s and retrying...")
                    time.sleep(wait_time)
                    continue
                    
                else:
                    wait_time = 2 ** attempt
                    print(f"❌ HTTP {response.status_code} (attempt {attempt + 1}/{self.max_retries})")
                    print(f"    Response: {response.text[:300]}")
                    print(f"    Waiting {wait_time}s...")
                    time.sleep(wait_time)
                    continue
                    
            except requests.exceptions.Timeout:
                wait_time = 2 ** attempt
                print(f"⏱️  Request timeout (attempt {attempt + 1}/{self.max_retries})")
                print(f"    Waiting {wait_time}s...")
                time.sleep(wait_time)
                
            except requests.exceptions.RequestException as e:
                wait_time = 2 ** attempt
                print(f"❌ Request error (attempt {attempt + 1}/{self.max_retries}): {e}")
                print(f"    Waiting {wait_time}s...")
                time.sleep(wait_time)
        
        print(f"❌ All {self.max_retries} attempts failed for: {url}")
        print(f"💡 Troubleshooting tips:")
        print(f"   1. Check your internet connection")
        print(f"   2. Try from a different network (VPN/proxy may be blocking)")
        print(f"   3. Verify API is accessible: curl {url}")
        print(f"   4. Check Kalshi status page")
        return None
    
    def fetch_all_markets(self, limit_per_page: int = 100) -> List[Dict]:
        """
        Fetch all open markets using cursor-based pagination.
        
        Args:
            limit_per_page: Number of markets to fetch per request (max 200)
            
        Returns:
            List of market dictionaries
        """
        all_markets = []
        cursor = None
        page = 1
        
        print("🔍 Fetching Kalshi markets...")
        
        while True:
            # Build parameters
            params = {
                'limit': limit_per_page,
                'status': 'open'
            }
            
            if cursor:
                params['cursor'] = cursor
            
            # Make request
            print(f"   Page {page}: Fetching {limit_per_page} markets" + 
                  (f" (cursor: {cursor[:20]}...)" if cursor else ""))
            
            data = self._make_request('markets', params)
            
            if not data:
                print("❌ Failed to fetch markets")
                break
            
            # Extract markets
            markets = data.get('markets', [])
            if not markets:
                print(f"   No more markets found")
                break
            
            all_markets.extend(markets)
            print(f"   ✓ Retrieved {len(markets)} markets (total: {len(all_markets)})")
            
            # Check for next page
            cursor = data.get('cursor')
            if not cursor:
                print(f"✅ Completed! Total markets fetched: {len(all_markets)}")
                break
            
            # Rate limiting
            time.sleep(self.rate_limit_delay)
            page += 1
        
        return all_markets
    
    def _check_cache(self) -> Optional[pd.DataFrame]:
        """
        Check if valid cached data exists.
        
        Returns:
            Cached DataFrame if valid, None otherwise
        """
        if not self.cache_path.exists():
            return None
        
        try:
            with open(self.cache_path, 'rb') as f:
                cached_data = pickle.load(f)
            
            cache_time = cached_data.get('timestamp')
            df = cached_data.get('data')
            
            if cache_time and df is not None:
                age = datetime.now() - cache_time
                if age < self.CACHE_DURATION:
                    remaining = self.CACHE_DURATION - age
                    print(f"📦 Using cached data (expires in {remaining.seconds // 60}m {remaining.seconds % 60}s)")
                    return df
        
        except Exception as e:
            print(f"⚠️  Cache read error: {e}")
        
        return None
    
    def _save_cache(self, df: pd.DataFrame) -> None:
        """
        Save DataFrame to cache file.
        
        Args:
            df: DataFrame to cache
        """
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            
            cached_data = {
                'timestamp': datetime.now(),
                'data': df
            }
            
            with open(self.cache_path, 'wb') as f:
                pickle.dump(cached_data, f)
            
            print(f"💾 Cached data to {self.cache_path}")
            
        except Exception as e:
            print(f"⚠️  Cache write error: {e}")
    
    def _calculate_liquidity_risk(self, volume_24h: float) -> str:
        """
        Calculate liquidity risk based on 24h volume.
        
        Args:
            volume_24h: 24-hour trading volume in dollars
            
        Returns:
            Risk level: 'GREEN', 'YELLOW', or 'RED'
        """
        if volume_24h > 5_000_000:
            return 'GREEN'
        elif volume_24h > 1_000_000:
            return 'YELLOW'
        else:
            return 'RED'
    
    def process_markets(self, markets: List[Dict]) -> pd.DataFrame:
        """
        Process raw market data into a clean DataFrame.
        
        Args:
            markets: List of market dictionaries from API
            
        Returns:
            Processed pandas DataFrame
        """
        print(f"📊 Processing {len(markets)} markets...")
        
        processed = []
        
        for market in markets:
            try:
                # Extract market data
                ticker = market.get('ticker', 'N/A')
                
                # Get pricing data (yes contract)
                yes_bid = market.get('yes_bid', 0) / 100.0  # Convert cents to dollars
                yes_ask = market.get('yes_ask', 0) / 100.0
                
                # Calculate implied probability (mid price)
                if yes_bid and yes_ask:
                    implied_prob = (yes_bid + yes_ask) / 2
                else:
                    implied_prob = yes_ask if yes_ask else yes_bid
                
                # Volume and open interest
                volume_24h = market.get('volume_24h', 0)
                open_interest = market.get('open_interest', 0)
                
                # Other metadata
                tags = ', '.join(market.get('tags', []))
                close_date = market.get('close_time', 'N/A')
                title = market.get('title', 'N/A')
                
                # Calculate liquidity risk
                liquidity_risk = self._calculate_liquidity_risk(volume_24h)
                
                processed.append({
                    'ticker': ticker,
                    'title': title,
                    'yes_bid': round(yes_bid, 4),
                    'yes_ask': round(yes_ask, 4),
                    'implied_prob': round(implied_prob, 4),
                    'volume_24h': volume_24h,
                    'open_interest': open_interest,
                    'liquidity_risk': liquidity_risk,
                    'tags': tags,
                    'close_date': close_date
                })
                
            except Exception as e:
                print(f"⚠️  Error processing market {market.get('ticker', 'unknown')}: {e}")
                continue
        
        df = pd.DataFrame(processed)
        
        # Sort by volume (most liquid first)
        df = df.sort_values('volume_24h', ascending=False).reset_index(drop=True)
        
        print(f"✅ Processed {len(df)} markets successfully")
        
        return df
    
    def scan(self, use_cache: bool = True) -> pd.DataFrame:
        """
        Main method to scan Kalshi markets.
        
        Args:
            use_cache: Whether to use cached data if available
            
        Returns:
            DataFrame with market data
        """
        # Check cache first
        if use_cache:
            cached_df = self._check_cache()
            if cached_df is not None:
                return cached_df
        
        # Fetch fresh data
        markets = self.fetch_all_markets()
        
        if not markets:
            raise Exception("Failed to fetch any markets")
        
        # Process into DataFrame
        df = self.process_markets(markets)
        
        # Save to cache
        self._save_cache(df)
        
        return df


def main():
    """Example usage and testing."""
    print("=" * 60)
    print("Kalshi Market Scanner")
    print("=" * 60)
    print()
    
    # Initialize scanner
    scanner = KalshiScanner(
        rate_limit_delay=1.5,  # 1.5 seconds between requests
        max_retries=3
    )
    
    # Scan markets
    try:
        df = scanner.scan(use_cache=True)
        
        print()
        print("=" * 60)
        print(f"📈 Market Summary")
        print("=" * 60)
        print(f"Total markets: {len(df)}")
        print(f"Liquidity breakdown:")
        print(df['liquidity_risk'].value_counts())
        print()
        
        # Display top 10 by volume
        print("Top 10 Markets by 24h Volume:")
        print("-" * 60)
        display_cols = ['ticker', 'implied_prob', 'volume_24h', 'liquidity_risk']
        print(df[display_cols].head(10).to_string(index=False))
        print()
        
        # Save to CSV for inspection
        output_file = 'kalshi_markets.csv'
        df.to_csv(output_file, index=False)
        print(f"💾 Full data saved to {output_file}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        raise


if __name__ == "__main__":
    main()
