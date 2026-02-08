import requests
import json
import sqlite3
import time
from database import DatabaseManager

BASE_URL = "http://127.0.0.1:8000"

def test_api():
    print("Testing Interactive API...")
    
    # 1. Add Keyword
    print("[1] Adding keyword 'test_security'...")
    try:
        res = requests.post(f"{BASE_URL}/api/keywords", json={"keyword": "test_security"})
        if res.status_code == 200:
            print("SUCCESS: Keyword added.")
        else:
            print(f"FAILURE: Status {res.status_code}")
    except requests.exceptions.ConnectionError:
        print("FAILURE: Connection refused. Is the dashboard running?")
        return

    # 2. Get Keywords
    print("[2] Fetching keywords...")
    res = requests.get(f"{BASE_URL}/api/keywords")
    keywords = res.json()
    print(f"Keywords: {keywords}")
    keyword_id = None
    found = False
    for k in keywords:
        if k['keyword'] == "test_security":
            found = True
            keyword_id = k['id']
            break
    
    if found:
        print("SUCCESS: Keyword 'test_security' found in list.")
    else:
        print("FAILURE: Keyword not found.")

    # 3. Remove Keyword
    if keyword_id:
        print(f"[3] Removing keyword ID {keyword_id}...")
        res = requests.delete(f"{BASE_URL}/api/keywords/{keyword_id}")
        if res.status_code == 200:
            print("SUCCESS: Keyword removed.")
        else:
            print(f"FAILURE: Status {res.status_code}")
            
    # Verify removal
    res = requests.get(f"{BASE_URL}/api/keywords")
    keywords = res.json()
    if not any(k['keyword'] == 'test_security' for k in keywords):
         print("SUCCESS: Keyword successfully verified as removed.")
    else:
         print("FAILURE: Keyword still present.")

if __name__ == "__main__":
    db = DatabaseManager()
    # Check DB table exists
    with db._get_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT * FROM critical_keywords")
            print("SUCCESS: critical_keywords table exists.")
        except sqlite3.OperationalError:
            print("FAILURE: critical_keywords table missing!")

    try:
        test_api()
    except Exception as e:
        print(f"Error: {e}")
        print("Note: Ensure 'python main.py serve' is running in another terminal.")
