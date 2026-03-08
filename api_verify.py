import requests
import json

def verify_api():
    print("Checking Zenith Backend Health...")
    try:
        r = requests.get('http://localhost:8000/health')
        print(f"Health Status: {r.status_code} - {r.json()}")
        
        print("\nFetching Intelligence Logs...")
        r = requests.get('http://localhost:8000/email_logs')
        logs = r.json()
        print(f"Total Logs Found: {len(logs)}")
        if logs:
            print(f"Latest Log Entry (Partial): {json.dumps(logs[-1], indent=2)[:500]}...")
        else:
            print("WARNING: No logs found via API!")
            
        print("\nChecking Dashboard serving...")
        r = requests.get('http://localhost:8000/dashboard/')
        print(f"Dashboard serving: {r.status_code}")
        
    except Exception as e:
        print(f"ERROR: {e}")

if __name__ == "__main__":
    verify_api()
