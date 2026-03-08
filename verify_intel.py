import requests
import json

payload = {
    "sentences": [
        {"speaker": "customer", "text": "Help! Emergency! My medical data is gone and surgery is tomorrow!"},
        {"speaker": "agent", "text": "I will check it now."}
    ]
}

try:
    r = requests.post("http://localhost:8000/process", json=payload)
    print(json.dumps(r.json(), indent=2))
except Exception as e:
    print(f"Error: {e}")
