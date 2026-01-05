"""
Debug script to inspect the raw API response structure
"""

import requests
import json

def debug_api_response():
    """Debug the API response to understand the data structure."""
    
    url = "https://api.elections.kalshi.com/trade-api/v2/markets"
    params = {'limit': 5}
    
    print("=" * 60)
    print("Debugging Kalshi API Response")
    print("=" * 60)
    
    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        
        print("\n1. Response keys:")
        print(f"   {list(data.keys())}")
        
        if 'markets' in data:
            markets = data['markets']
            print(f"\n2. Number of markets: {len(markets)}")
            
            if markets:
                print("\n3. First market structure:")
                print(json.dumps(markets[0], indent=2, default=str))
                
                print("\n4. Available fields in first market:")
                for key in markets[0].keys():
                    value = markets[0][key]
                    value_preview = str(value)[:50] if value is not None else "None"
                    print(f"   {key}: {value_preview}")
                
                print("\n5. All market tickers:")
                for market in markets:
                    print(f"   - {market.get('ticker', 'N/A')}: {market.get('title', 'N/A')[:50]}")
        
        if 'cursor' in data:
            print(f"\n6. Cursor: {data['cursor']}")
        
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 60)

if __name__ == "__main__":
    debug_api_response()
