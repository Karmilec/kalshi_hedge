"""
Research script to find the correct Kalshi API endpoint
Tests multiple possible endpoints based on Kalshi documentation patterns
"""

import requests
import json

def test_endpoint(url, name):
    """Test a single endpoint and return results."""
    print(f"\nTesting: {name}")
    print(f"URL: {url}")
    
    try:
        # Try with no auth first
        response = requests.get(url, params={'limit': 5}, timeout=10)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Response Keys: {list(data.keys())}")
            
            if 'markets' in data:
                markets = data['markets']
                print(f"Markets Count: {len(markets)}")
                
                if markets:
                    print(f"First Ticker: {markets[0].get('ticker', 'N/A')}")
                    print(f"First Title: {markets[0].get('title', 'N/A')[:50]}...")
                    print(f"Has Pricing: {markets[0].get('yes_bid', 0) > 0 or markets[0].get('yes_ask', 0) > 0}")
                    print(f"Has Volume: {markets[0].get('volume_24h', 0) > 0}")
                    print(f"Status: {markets[0].get('status', 'N/A')}")
                    print("\n*** SUCCESS - This endpoint works! ***")
                    return True, url, data
            else:
                print(f"Response structure: {json.dumps(data, indent=2)[:500]}")
        elif response.status_code == 401:
            print("Requires authentication")
        elif response.status_code == 403:
            print("Forbidden - may need auth")
        elif response.status_code == 404:
            print("Not found - endpoint doesn't exist")
        else:
            print(f"Error: {response.text[:200]}")
            
    except requests.exceptions.ConnectionError as e:
        if "NameResolutionError" in str(e) or "getaddrinfo failed" in str(e):
            print("DNS Resolution Failed - Domain doesn't exist")
        else:
            print(f"Connection Error: {str(e)[:100]}")
    except requests.exceptions.Timeout:
        print("Timeout")
    except Exception as e:
        print(f"Error: {str(e)[:100]}")
    
    return False, None, None

def main():
    print("=" * 80)
    print("KALSHI API ENDPOINT RESEARCH")
    print("=" * 80)
    
    # Based on Kalshi documentation patterns and common API structures
    endpoints_to_test = [
        # Current working endpoint (as of 2026-01)
        ("https://api.elections.kalshi.com/trade-api/v2/markets", "Elections API v2 (WORKING)"),
        
        # Official Kalshi API patterns
        ("https://api.kalshi.com/trade-api/v2/markets", "Official Kalshi API v2"),
        ("https://api.kalshi.com/v2/markets", "Official Kalshi API v2 (alt)"),
        ("https://api.kalshi.com/markets", "Official Kalshi API v1"),
        
        # Elections-specific patterns
        ("https://elections.kalshi.com/trade-api/v2/markets", "Elections API v2"),
        ("https://elections.kalshi.com/v2/markets", "Elections API v2 (alt)"),
        
        # Trading API patterns (OLD - moved to api.elections.kalshi.com)
        ("https://trading-api.kalshi.com/v2/markets", "Trading API v2 (OLD)"),
        ("https://trading-api.kalshi.com/trade-api/v2/markets", "Trading API v2 full (OLD)"),
        
        # Public API patterns
        ("https://public-api.kalshi.com/markets", "Public API"),
        ("https://public.kalshi.com/markets", "Public API (alt)"),
        
        # Demo/test patterns
        ("https://demo-api.kalshi.com/markets", "Demo API"),
        ("https://sandbox-api.kalshi.com/markets", "Sandbox API"),
    ]
    
    print(f"\nTesting {len(endpoints_to_test)} possible endpoints...")
    print("Looking for working public endpoint (no auth required)\n")
    
    working_endpoints = []
    
    for url, name in endpoints_to_test:
        works, working_url, data = test_endpoint(url, name)
        if works:
            working_endpoints.append((working_url, name, data))
            print(f"\n{'='*80}")
            print(f"FOUND WORKING ENDPOINT: {working_url}")
            print(f"{'='*80}")
            # Don't break, continue to find all working endpoints
    
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    
    if working_endpoints:
        print(f"\nFound {len(working_endpoints)} working endpoint(s):\n")
        for i, (url, name, data) in enumerate(working_endpoints, 1):
            print(f"{i}. {name}")
            print(f"   URL: {url}")
            if data and 'markets' in data:
                print(f"   Markets in response: {len(data['markets'])}")
            print()
    else:
        print("\nNo working public endpoints found.")
        print("Possible reasons:")
        print("  1. All endpoints require authentication")
        print("  2. API structure has changed significantly")
        print("  3. Network/firewall blocking requests")
        print("  4. Kalshi API is currently down")
        print("\nRecommendations:")
        print("  1. Check official Kalshi API documentation")
        print("  2. Try with API key authentication")
        print("  3. Contact Kalshi support for correct endpoint")
    
    print("=" * 80)

if __name__ == "__main__":
    main()
