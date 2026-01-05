"""
Find the real Kalshi API endpoint by trying all possible variations
"""

import requests
import re

def test_all_variations():
    """Test all possible API endpoint variations."""
    
    print("=" * 80)
    print("FINDING REAL KALSHI API ENDPOINT")
    print("=" * 80)
    
    # All possible base domains (prioritized by likelihood)
    domains = [
        "api.elections.kalshi.com",  # CURRENT WORKING (as of 2026-01)
        "kalshi.com",
        "api.kalshi.com",
        "trade-api.kalshi.com",
        "elections.kalshi.com",
        "trading-api.kalshi.com",  # OLD - API moved
        "www.kalshi.com",
        "kalshi.co",
        "api.kalshi.co",
    ]
    
    # All possible paths
    paths = [
        "/api/v2/markets",
        "/trade-api/v2/markets",
        "/v2/markets",
        "/api/markets",
        "/markets",
        "/trade/v2/markets",
        "/public/markets",
        "/v1/markets",
    ]
    
    print(f"\nTesting {len(domains)} x {len(paths)} = {len(domains) * len(paths)} combinations...")
    print("Looking for any endpoint that returns JSON with market data\n")
    
    working_endpoints = []
    
    for domain in domains:
        for path in paths:
            url = f"https://{domain}{path}"
            
            try:
                response = requests.get(url, params={'limit': 3}, timeout=5)
                
                # Check if response is JSON
                content_type = response.headers.get('Content-Type', '')
                if 'application/json' in content_type:
                    try:
                        data = response.json()
                        if 'markets' in data or 'data' in data or 'results' in data:
                            print(f"✓ FOUND: {url}")
                            print(f"  Status: {response.status_code}")
                            print(f"  Content-Type: {content_type}")
                            
                            if 'markets' in data:
                                print(f"  Markets count: {len(data['markets'])}")
                            elif 'data' in data:
                                print(f"  Data type: {type(data['data'])}")
                            elif 'results' in data:
                                print(f"  Results count: {len(data['results'])}")
                            
                            working_endpoints.append({
                                'url': url,
                                'status': response.status_code,
                                'content_type': content_type
                            })
                    except:
                        pass
                elif response.status_code == 200:
                    # Check if it might be JSON but wrong content-type
                    try:
                        data = response.json()
                        if 'markets' in data:
                            print(f"✓ FOUND (wrong content-type): {url}")
                            working_endpoints.append({
                                'url': url,
                                'status': response.status_code,
                                'content_type': content_type
                            })
                    except:
                        pass
                
            except requests.exceptions.ConnectionError as e:
                # DNS failure - skip silently
                continue
            except requests.exceptions.Timeout:
                continue
            except Exception:
                continue
    
    print("\n" + "=" * 80)
    print("RESULTS")
    print("=" * 80)
    
    if working_endpoints:
        print(f"\nFound {len(working_endpoints)} working endpoint(s):\n")
        for i, ep in enumerate(working_endpoints, 1):
            print(f"{i}. {ep['url']}")
            print(f"   Status: {ep['status']}")
            print(f"   Content-Type: {ep['content_type']}")
            print()
    else:
        print("\nNo JSON API endpoints found.")
        print("\nPossible reasons:")
        print("  1. API requires authentication (we tested without auth)")
        print("  2. API uses different domain than expected")
        print("  3. API is GraphQL-based, not REST")
        print("  4. API requires specific headers or user-agent")
        print("  5. API is behind Cloudflare/CDN with special requirements")
        
        print("\nNext steps:")
        print("  1. Check Kalshi's official documentation")
        print("  2. Inspect browser network traffic while using kalshi.com")
        print("  3. Look for API calls in the website's JavaScript")
        print("  4. Try with a valid API key for authenticated endpoints")
    
    print("=" * 80)

if __name__ == "__main__":
    test_all_variations()
