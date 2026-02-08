import requests
import time

BASE_URL = "http://127.0.0.1:8000"

def test_scan():
    print("Testing Scan Trigger...")
    try:
        # We try to trigger a 'critical' scan (fastest)
        res = requests.post(f"{BASE_URL}/api/scan/critical")
        print(f"Status: {res.status_code}")
        print(f"Body: {res.text}")
        
        if res.status_code == 200:
            print("PASS: Scan triggered successfully.")
        else:
            print("FAIL: Server returned error.")
            
    except Exception as e:
        print(f"FAIL: Network/Connection Error: {e}")

if __name__ == "__main__":
    test_scan()
