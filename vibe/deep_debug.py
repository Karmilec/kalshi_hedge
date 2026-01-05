"""
Comprehensive Deep Debug Script
Investigates the entire data pipeline from API to Dashboard
"""

import requests
import json
from data_loader import KalshiDataLoader
from analyzer import MarketAnalyzer
import pandas as pd

def test_api_direct():
    """Test API directly with various endpoints."""
    print("=" * 80)
    print("PHASE 1: Direct API Testing")
    print("=" * 80)
    
    # Test multiple possible endpoints
    endpoints = [
        "https://api.elections.kalshi.com/trade-api/v2/markets",  # CURRENT WORKING
        "https://api.kalshi.com/trade-api/v2/markets",
        "https://trading-api.kalshi.com/trade-api/v2/markets",  # OLD
        "https://api.elections.kalshi.com/v2/markets",
    ]
    
    for endpoint in endpoints:
        print(f"\nTesting: {endpoint}")
        try:
            response = requests.get(endpoint, params={'limit': 5}, timeout=10)
            print(f"  Status Code: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"  Response Keys: {list(data.keys())}")
                
                if 'markets' in data:
                    markets = data['markets']
                    print(f"  Markets Count: {len(markets)}")
                    
                    if markets:
                        print(f"  First Market Ticker: {markets[0].get('ticker', 'N/A')}")
                        print(f"  First Market Status: {markets[0].get('status', 'N/A')}")
                        print(f"  First Market Volume 24h: {markets[0].get('volume_24h', 'N/A')}")
                        print(f"  First Market Yes Bid: {markets[0].get('yes_bid', 'N/A')}")
                        print(f"  First Market Yes Ask: {markets[0].get('yes_ask', 'N/A')}")
                        print(f"  First Market Category: {markets[0].get('category', 'N/A')}")
                        
                        # Check if markets have valid pricing data
                        has_pricing = markets[0].get('yes_bid', 0) > 0 or markets[0].get('yes_ask', 0) > 0
                        print(f"  Has Valid Pricing: {has_pricing}")
                        
                        # Check volume
                        has_volume = markets[0].get('volume_24h', 0) > 0
                        print(f"  Has Volume: {has_volume}")
                        
                        print(f"  ✓ SUCCESS - This endpoint works!")
                        return endpoint, data
            else:
                print(f"  Error Response: {response.text[:200]}")
                
        except Exception as e:
            print(f"  ✗ FAILED: {str(e)}")
    
    print("\n" + "=" * 80)
    return None, None

def test_data_loader_comprehensive():
    """Test data loader with various configurations."""
    print("\n" + "=" * 80)
    print("PHASE 2: Data Loader Comprehensive Testing")
    print("=" * 80)
    
    loader = KalshiDataLoader(use_pickle_cache=False)
    
    # Test 1: Fetch without any filters
    print("\nTest 2.1: Fetch all markets (no filters)")
    try:
        df = loader.fetch_markets(limit=10, force_refresh=True)
        print(f"  Result: {len(df)} markets")
        if not df.empty:
            print(f"  Columns: {list(df.columns)}")
            print(f"  First row ticker: {df.iloc[0]['ticker']}")
            print(f"  First row yes_bid: {df.iloc[0]['yes_bid']}")
            print(f"  First row yes_ask: {df.iloc[0]['yes_ask']}")
            print(f"  First row mid_price: {df.iloc[0]['mid_price']}")
            print(f"  First row volume_24h: {df.iloc[0]['volume_24h']}")
            print(f"  First row category: {df.iloc[0]['category']}")
        else:
            print("  ✗ EMPTY DataFrame")
    except Exception as e:
        print(f"  ✗ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
    
    # Test 2: Fetch with status filter
    print("\nTest 2.2: Fetch markets with status='open'")
    try:
        df = loader.fetch_markets(status="open", limit=10, force_refresh=True)
        print(f"  Result: {len(df)} markets")
        if not df.empty:
            print(f"  First row ticker: {df.iloc[0]['ticker']}")
        else:
            print("  ✗ EMPTY DataFrame - Status filter may be removing all markets")
    except Exception as e:
        print(f"  ✗ ERROR: {str(e)}")
    
    # Test 3: Fetch without status filter
    print("\nTest 2.3: Fetch markets without status filter")
    try:
        df = loader.fetch_markets(limit=10, force_refresh=True)
        print(f"  Result: {len(df)} markets")
        if not df.empty:
            print(f"  First row ticker: {df.iloc[0]['ticker']}")
            print(f"  First row status field: {df.iloc[0].get('status', 'NOT_IN_DF')}")
        else:
            print("  ✗ EMPTY DataFrame")
    except Exception as e:
        print(f"  ✗ ERROR: {str(e)}")
    
    # Test 4: Check what status values exist in API
    print("\nTest 2.4: Check status values in API response")
    try:
        df = loader.fetch_markets(limit=100, force_refresh=True)
        if not df.empty and 'status' in df.columns:
            status_counts = df['status'].value_counts()
            print(f"  Status values found: {dict(status_counts)}")
        elif not df.empty:
            print(f"  Status column NOT in DataFrame")
            print(f"  Available columns: {list(df.columns)}")
        else:
            print("  ✗ EMPTY DataFrame")
    except Exception as e:
        print(f"  ✗ ERROR: {str(e)}")
    
    # Test 5: Check volume distribution
    print("\nTest 2.5: Check volume distribution")
    try:
        df = loader.fetch_markets(limit=100, force_refresh=True)
        if not df.empty:
            print(f"  Total markets: {len(df)}")
            print(f"  Markets with volume > 0: {(df['volume_24h'] > 0).sum()}")
            print(f"  Markets with volume > 1000: {(df['volume_24h'] > 1000).sum()}")
            print(f"  Markets with volume > 10000: {(df['volume_24h'] > 10000).sum()}")
            print(f"  Average volume: {df['volume_24h'].mean():.2f}")
            print(f"  Max volume: {df['volume_24h'].max()}")
            print(f"  Volume stats:\n{df['volume_24h'].describe()}")
        else:
            print("  ✗ EMPTY DataFrame")
    except Exception as e:
        print(f"  ✗ ERROR: {str(e)}")
    
    print("\n" + "=" * 80)

def test_analyzer_pipeline():
    """Test the full analysis pipeline."""
    print("\n" + "=" * 80)
    print("PHASE 3: Analyzer Pipeline Testing")
    print("=" * 80)
    
    loader = KalshiDataLoader(use_pickle_cache=False)
    analyzer = MarketAnalyzer()
    
    print("\nTest 3.1: Fetch and analyze markets")
    try:
        # Fetch markets
        df = loader.fetch_markets(limit=10, force_refresh=True)
        print(f"  Fetched {len(df)} markets")
        
        if df.empty:
            print("  ✗ Cannot proceed - no markets fetched")
            return
        
        # Convert to list of dicts
        markets_list = df.to_dict('records')
        print(f"  Converted to list: {len(markets_list)} markets")
        
        # Analyze markets
        print("\n  Analyzing markets...")
        analyses = analyzer.analyze_markets_batch(markets_list)
        print(f"  Analyzed {len(analyses)} markets")
        
        if analyses:
            print(f"\n  First analysis keys: {list(analyses[0].keys())}")
            print(f"  First analysis market_id: {analyses[0]['market_id']}")
            print(f"  First analysis edge: {analyses[0]['edge']}")
            print(f"  First analysis ev_percentage: {analyses[0]['ev_percentage']}")
            print(f"  First analysis recommendation: {analyses[0]['recommendation']}")
            print(f"  First analysis liq_risk: {analyses[0]['liq_risk']}")
            
            # Check for significant edges
            significant = [a for a in analyses if a.get('is_significant_edge', False)]
            print(f"\n  Significant edges (>=5%): {len(significant)}")
            
            if significant:
                print(f"  Top edge: {significant[0]['market_title']}")
                print(f"  Top edge value: {significant[0]['edge']*100:.1f}%")
        else:
            print("  ✗ No analyses generated")
            
    except Exception as e:
        print(f"  ✗ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 80)

def test_dashboard_simulation():
    """Simulate dashboard data flow."""
    print("\n" + "=" * 80)
    print("PHASE 4: Dashboard Simulation")
    print("=" * 80)
    
    loader = KalshiDataLoader(use_pickle_cache=False)
    analyzer = MarketAnalyzer()
    
    print("\nTest 4.1: Simulate dashboard refresh flow")
    try:
        # Simulate what dashboard does
        print("  Step 1: Fetch markets with category=None, min_volume=None")
        df = loader.fetch_markets(
            category=None,
            min_volume=None,
            force_refresh=True
        )
        print(f"  Result: {len(df)} markets")
        
        if df.empty:
            print("  ✗ Dashboard would show 'No market data available'")
            return
        
        print("\n  Step 2: Analyze markets")
        analyses = analyzer.analyze_markets_batch(df)
        print(f"  Result: {len(analyses)} analyses")
        
        print("\n  Step 3: Check if analyses have required fields")
        if analyses:
            required_fields = ['market_id', 'market_title', 'edge', 'ev_percentage', 
                           'liq_risk', 'recommendation', 'is_significant_edge']
            missing_fields = []
            for field in required_fields:
                if field not in analyses[0]:
                    missing_fields.append(field)
            
            if missing_fields:
                print(f"  ✗ Missing fields: {missing_fields}")
            else:
                print(f"  ✓ All required fields present")
        
        print("\n  Step 4: Simulate filtering")
        edge_threshold = 0.05
        filtered = [a for a in analyses if a.get('edge', 0) >= edge_threshold]
        print(f"  Markets with edge >= 5%: {len(filtered)}")
        
        print("\n  Step 5: Simulate liquidity filter")
        high_liq = [a for a in analyses if not a.get('is_low_liquidity', True)]
        print(f"  Markets with high liquidity: {len(high_liq)}")
        
        print("\n  ✓ Dashboard simulation complete - data flows correctly")
        
    except Exception as e:
        print(f"  ✗ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 80)

def test_market_data_quality():
    """Test the quality of market data from API."""
    print("\n" + "=" * 80)
    print("PHASE 5: Market Data Quality Analysis")
    print("=" * 80)
    
    loader = KalshiDataLoader(use_pickle_cache=False)
    
    try:
        df = loader.fetch_markets(limit=100, force_refresh=True)
        
        if df.empty:
            print("  ✗ No data to analyze")
            return
        
        print(f"\nTotal markets fetched: {len(df)}")
        
        # Check pricing data
        has_bid = (df['yes_bid'] > 0).sum()
        has_ask = (df['yes_ask'] > 0).sum()
        has_both = ((df['yes_bid'] > 0) & (df['yes_ask'] > 0)).sum()
        
        print(f"\nPricing Data:")
        print(f"  Markets with yes_bid > 0: {has_bid} ({has_bid/len(df)*100:.1f}%)")
        print(f"  Markets with yes_ask > 0: {has_ask} ({has_ask/len(df)*100:.1f}%)")
        print(f"  Markets with both bid/ask > 0: {has_both} ({has_both/len(df)*100:.1f}%)")
        
        # Check volume
        has_vol = (df['volume_24h'] > 0).sum()
        print(f"\nVolume Data:")
        print(f"  Markets with volume_24h > 0: {has_vol} ({has_vol/len(df)*100:.1f}%)")
        print(f"  Volume distribution:")
        print(df['volume_24h'].describe())
        
        # Check categories
        print(f"\nCategory Distribution:")
        print(df['category'].value_counts())
        
        # Check for markets that would be filtered out
        no_pricing = ((df['yes_bid'] == 0) & (df['yes_ask'] == 0)).sum()
        no_volume = (df['volume_24h'] == 0).sum()
        
        print(f"\nPotential Issues:")
        print(f"  Markets with no pricing data: {no_pricing} ({no_pricing/len(df)*100:.1f}%)")
        print(f"  Markets with no volume: {no_volume} ({no_volume/len(df)*100:.1f}%)")
        
        # Show sample markets with issues
        if no_pricing > 0:
            print(f"\nSample markets with no pricing:")
            no_pricing_df = df[(df['yes_bid'] == 0) & (df['yes_ask'] == 0)].head(3)
            for idx, row in no_pricing_df.iterrows():
                print(f"    - {row['ticker']}: {row['title'][:50]}")
        
    except Exception as e:
        print(f"  ✗ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 80)

if __name__ == "__main__":
    print("\n" + "=" * 80)
    print("COMPREHENSIVE DEEP DEBUG - VIBE KALSHI MARKET SCANNER")
    print("=" * 80)
    
    # Run all tests
    working_endpoint, api_data = test_api_direct()
    test_data_loader_comprehensive()
    test_analyzer_pipeline()
    test_dashboard_simulation()
    test_market_data_quality()
    
    print("\n" + "=" * 80)
    print("DEBUG COMPLETE")
    print("=" * 80)
    print("\nReview the output above to identify the root cause.")
    print("Key things to look for:")
    print("  1. Which API endpoint works")
    print("  2. Whether markets have valid pricing data")
    print("  3. Whether status filtering is removing all markets")
    print("  4. Whether volume filtering is removing all markets")
    print("  5. Whether the analyzer is producing valid output")
    print("=" * 80 + "\n")
