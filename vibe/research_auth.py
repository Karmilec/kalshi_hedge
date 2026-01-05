"""
Research Kalshi API authentication methods
Tests different authentication approaches
"""

import requests
import json
import os

def test_auth_methods():
    """Test various authentication methods with api.elections.kalshi.com"""
    
    print("=" * 80)
    print("KALSHI API AUTHENTICATION RESEARCH")
    print("=" * 80)
    
    base_url = "https://api.elections.kalshi.com/trade-api/v2/markets"
    
    # Check for API key in environment
    api_key = os.environ.get('KALSHI_API_KEY', '')
    print(f"\nAPI Key in environment: {'Yes' if api_key else 'No'}")
    if api_key:
        print(f"API Key (first 10 chars): {api_key[:10]}...")
    
    # Test 1: No auth (baseline)
    print("\n" + "-" * 80)
    print("Test 1: No Authentication")
    print("-" * 80)
    try:
        response = requests.get(base_url, params={'limit': 5}, timeout=10)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text[:200]}")
    except Exception as e:
        print(f"Error: {str(e)[:100]}")
    
    # Test 2: API Key in header (Bearer token style)
    print("\n" + "-" * 80)
    print("Test 2: Bearer Token in Authorization Header")
    print("-" * 80)
    if api_key:
        try:
            headers = {
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json'
            }
            response = requests.get(base_url, params={'limit': 5}, headers=headers, timeout=10)
            print(f"Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Success! Markets count: {len(data.get('markets', []))}")
                if data.get('markets'):
                    print(f"First ticker: {data['markets'][0].get('ticker')}")
                return True, 'Bearer', base_url
            else:
                print(f"Response: {response.text[:200]}")
        except Exception as e:
            print(f"Error: {str(e)[:100]}")
    else:
        print("Skipped - No API key available")
    
    # Test 3: API Key in header (custom header)
    print("\n" + "-" * 80)
    print("Test 3: API Key in Custom Header")
    print("-" * 80)
    if api_key:
        try:
            headers = {
                'X-Kalshi-API-Key': api_key,
                'Content-Type': 'application/json'
            }
            response = requests.get(base_url, params={'limit': 5}, headers=headers, timeout=10)
            print(f"Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Success! Markets count: {len(data.get('markets', []))}")
                if data.get('markets'):
                    print(f"First ticker: {data['markets'][0].get('ticker')}")
                return True, 'X-Kalshi-API-Key', base_url
            else:
                print(f"Response: {response.text[:200]}")
        except Exception as e:
            print(f"Error: {str(e)[:100]}")
    else:
        print("Skipped - No API key available")
    
    # Test 4: API Key in query parameter
    print("\n" + "-" * 80)
    print("Test 4: API Key in Query Parameter")
    print("-" * 80)
    if api_key:
        try:
            params = {'limit': 5, 'api_key': api_key}
            response = requests.get(base_url, params=params, timeout=10)
            print(f"Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Success! Markets count: {len(data.get('markets', []))}")
                if data.get('markets'):
                    print(f"First ticker: {data['markets'][0].get('ticker')}")
                return True, 'query_param', base_url
            else:
                print(f"Response: {response.text[:200]}")
        except Exception as e:
            print(f"Error: {str(e)[:100]}")
    else:
        print("Skipped - No API key available")
    
    # Test 5: Basic Auth
    print("\n" + "-" * 80)
    print("Test 5: Basic Authentication")
    print("-" * 80)
    if api_key:
        try:
            from requests.auth import HTTPBasicAuth
            auth = HTTPBasicAuth(api_key, '')  # API key as username, empty password
            response = requests.get(base_url, params={'limit': 5}, auth=auth, timeout=10)
            print(f"Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Success! Markets count: {len(data.get('markets', []))}")
                if data.get('markets'):
                    print(f"First ticker: {data['markets'][0].get('ticker')}")
                return True, 'basic_auth', base_url
            else:
                print(f"Response: {response.text[:200]}")
        except Exception as e:
            print(f"Error: {str(e)[:100]}")
    else:
        print("Skipped - No API key available")
    
    # Test 6: Try different endpoints
    print("\n" + "-" * 80)
    print("Test 6: Alternative Endpoints with Bearer Token")
    print("-" * 80)
    if api_key:
        alt_endpoints = [
            "https://api.elections.kalshi.com/trade-api/v2/markets",  # Current working
            "https://trading-api.kalshi.com/v2/markets",  # OLD
            "https://api.kalshi.com/v2/markets",
            "https://kalshi.com/api/v2/markets",
        ]
        
        for endpoint in alt_endpoints:
            try:
                headers = {
                    'Authorization': f'Bearer {api_key}',
                    'Content-Type': 'application/json'
                }
                response = requests.get(endpoint, params={'limit': 5}, headers=headers, timeout=10)
                print(f"\nEndpoint: {endpoint}")
                print(f"Status: {response.status_code}")
                
                if response.status_code == 200:
                    data = response.json()
                    print(f"Success! Markets count: {len(data.get('markets', []))}")
                    if data.get('markets'):
                        print(f"First ticker: {data['markets'][0].get('ticker')}")
                    return True, 'Bearer', endpoint
                elif response.status_code != 404:
                    print(f"Response: {response.text[:200]}")
            except Exception as e:
                print(f"Error: {str(e)[:100]}")
    
    print("\n" + "=" * 80)
    print("CONCLUSION")
    print("=" * 80)
    print("\nAll authentication methods failed or no API key provided.")
    print("\nTo get an API key:")
    print("  1. Visit: https://trade.kalshi.com/")
    print("  2. Create an account")
    print("  3. Go to: https://trade.kalshi.com/profile/api-keys")
    print("  4. Generate an API key")
    print("  5. Add to .env file: KALSHI_API_KEY=your_key_here")
    print("\n" + "=" * 80)
    
    return False, None, None

if __name__ == "__main__":
    # Load .env file if exists
    from dotenv import load_dotenv
    load_dotenv()
    
    success, method, url = test_auth_methods()
    
    if success:
        print(f"\n*** FOUND WORKING AUTH METHOD: {method} ***")
        print(f"*** ENDPOINT: {url} ***")
