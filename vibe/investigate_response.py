"""
Investigate the actual response from kalshi.com/api/v2/markets
This endpoint returned 200 but failed JSON parsing
"""

import requests
import json

def investigate_response():
    """Investigate the raw response from working endpoint."""
    
    print("=" * 80)
    print("INVESTIGATING KALSHI.COM API RESPONSE")
    print("=" * 80)
    
    # The endpoint that returned 200
    url = "https://kalshi.com/api/v2/markets"
    
    print(f"\nEndpoint: {url}")
    print("Requesting...")
    
    try:
        response = requests.get(url, params={'limit': 5}, timeout=10)
        
        print(f"\nStatus Code: {response.status_code}")
        print(f"Content-Type: {response.headers.get('Content-Type', 'Not specified')}")
        print(f"Content-Length: {response.headers.get('Content-Length', 'Not specified')}")
        
        print(f"\nRaw Response (first 1000 chars):")
        print("-" * 80)
        print(response.text[:1000])
        print("-" * 80)
        
        # Try to parse as JSON
        print("\nAttempting JSON parse...")
        try:
            data = json.loads(response.text)
            print("SUCCESS - Valid JSON!")
            print(f"Top-level keys: {list(data.keys())}")
            
            if 'markets' in data:
                markets = data['markets']
                print(f"Markets count: {len(markets)}")
                if markets:
                    print(f"First market structure:")
                    print(json.dumps(markets[0], indent=2, default=str)[:500])
            else:
                print(f"Full structure (first 500 chars):")
                print(json.dumps(data, indent=2)[:500])
                
        except json.JSONDecodeError as e:
            print(f"JSON Parse Error: {e}")
            print(f"Error at line {e.lineno}, column {e.colno}")
            
            # Check if response is HTML
            if '<html' in response.text.lower() or '<!doctype' in response.text.lower():
                print("\nResponse appears to be HTML, not JSON.")
                print("This might be a redirect page or error page.")
                
                # Look for redirect URLs
                import re
                redirects = re.findall(r'href=["\']([^"\']+)["\']', response.text)
                if redirects:
                    print(f"\nFound potential redirect URLs:")
                    for r in redirects[:10]:
                        print(f"  - {r}")
            
            # Check if empty
            if not response.text.strip():
                print("\nResponse is empty!")
            
            # Check if it's a different format
            if response.text.startswith('{') or response.text.startswith('['):
                print("\nResponse looks like JSON but failed to parse.")
                print("Checking for common issues...")
                
                # Check for BOM
                if response.text.startswith('\ufeff'):
                    print("Found BOM (Byte Order Mark) - trying to remove...")
                    try:
                        data = json.loads(response.text[1:])
                        print("SUCCESS after removing BOM!")
                    except:
                        pass
        
        # Check for CORS or other issues
        print(f"\nResponse Headers:")
        for key, value in response.headers.items():
            print(f"  {key}: {value}")
        
    except Exception as e:
        print(f"\nError: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 80)

if __name__ == "__main__":
    investigate_response()
