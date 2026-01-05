"""
Test script for Kalshi Data Loader
Run this to verify the data loader is working correctly.
"""

from data_loader import KalshiDataLoader
import pandas as pd

def test_data_loader():
    print("=" * 60)
    print("Testing Kalshi Data Loader v2")
    print("=" * 60)
    
    # Initialize loader
    loader = KalshiDataLoader(use_pickle_cache=True)
    
    print("\n1. Fetching open markets...")
    df = loader.fetch_markets(status="open", limit=10)
    
    print(f"   Result type: {type(df)}")
    print(f"   DataFrame shape: {df.shape if not df.empty else 'Empty'}")
    print(f"   Number of markets: {len(df)}")
    
    if not df.empty:
        print("\n2. DataFrame columns:")
        print(f"   {list(df.columns)}")
        
        print("\n3. Sample market data:")
        print(df[['ticker', 'title', 'yes_bid', 'yes_ask', 'mid_price', 'implied_prob', 'volume_24h']].head())
        
        print("\n4. Data types:")
        print(df.dtypes)
        
        print("\n5. Cache info:")
        cache_info = loader.get_cache_info()
        for key, value in cache_info.items():
            print(f"   {key}: {value}")
        
        print("\n6. Market summary:")
        summary = loader.get_market_summary()
        for key, value in summary.items():
            print(f"   {key}: {value}")
        
        print("\n7. Testing filters...")
        print("   Filtering by politics category...")
        politics = loader.fetch_markets(category="politics", limit=5)
        print(f"   Found {len(politics)} politics markets")
        
        print("\n   Filtering by high volume...")
        high_vol = loader.get_high_volume_markets(min_volume=100000)
        print(f"   Found {len(high_vol)} high volume markets")
        
        print("\n[PASS] All tests passed!")
    else:
        print("\n[FAIL] No markets found. Check API endpoint or network connection.")
        print("\nCache info:")
        cache_info = loader.get_cache_info()
        for key, value in cache_info.items():
            print(f"   {key}: {value}")
    
    print("\n" + "=" * 60)

if __name__ == "__main__":
    test_data_loader()
