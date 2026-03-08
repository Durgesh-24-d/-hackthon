import os
import time
import json
import requests
import uuid
from email_manager import EmailManager
from typing import List, Dict

# Configuration (In production, load from .env)
API_URL = "http://localhost:8000/process"
POLL_INTERVAL = 5 # seconds
LOG_FILE = "email_processing_log.jsonl"

class ZenithWorker:
    def __init__(self, mock_mode=True):
        self.mock_mode = mock_mode
        if not mock_mode:
            self.email_manager = EmailManager(
                os.getenv("EMAIL_USER", ""),
                os.getenv("EMAIL_PASS", ""),
                os.getenv("IMAP_SERVER", "imap.gmail.com"),
                os.getenv("SMTP_SERVER", "smtp.gmail.com")
            )
        else:
            print("Zenith Worker started in MOCK MODE.")
            self.email_manager = None

    def run_cycle(self):
        print(f"[{time.strftime('%H:%M:%S')}] Polling for new intelligence...")
        
        emails = self._get_emails()
        if not emails:
            return

        for email_data in emails:
            start_time = time.time()
            print(f"Processing Email from: {email_data['sender']} - '{email_data['subject']}'")
            
            # 1. Pipeline Execution
            try:
                # Prepare payload for nlp_engine
                payload = {"sentences": [{"speaker": "customer", "text": email_data["body"]}]}
                response = requests.post(API_URL, json=payload)
                
                if response.status_code != 200:
                    print(f"Pipeline Error: {response.text}")
                    continue
                
                analysis = response.json()
                latency = time.time() - start_time
                
                # 2. Automated Resolution Dispatch
                suggested_reply = analysis["generative_outputs"]["suggested_reply"]
                priority = analysis["nlu_extractions"]["priority_level"]
                
                # Auto-resolve logic (e.g., auto-reply if priority is not critical)
                if priority != "critical":
                    if not self.mock_mode:
                        self.email_manager.send_reply(
                            email_data["sender"], 
                            email_data["subject"], 
                            suggested_reply, 
                            email_data.get("id")
                        )
                        print(f"Auto-Reply Sent to {email_data['sender']}")
                    else:
                        print(f"MOCK: Auto-Reply Sent to {email_data['sender']} (Priority: {priority})")
                else:
                    print(f"Escalation Triggered for {email_data['sender']} (Critical Priority)")

                # 3. Logging for Dashboard
                log_entry = {
                    "timestamp": time.strftime('%Y-%m-%dT%H:%M:%SZ'),
                    "email_id": email_data.get("id", str(uuid.uuid4())[:8]),
                    "sender": email_data["sender"],
                    "subject": email_data["subject"],
                    "latency": f"{latency:.2f}s",
                    "priority": priority,
                    "intent": analysis["nlu_extractions"]["intent"],
                    "auto_reply_sent": priority != "critical",
                    "full_analysis": analysis
                }
                
                with open(LOG_FILE, "a") as f:
                    f.write(json.dumps(log_entry) + "\n")

            except Exception as e:
                print(f"Worker Error: {e}")

    def _get_emails(self) -> List[Dict]:
        if self.mock_mode:
            # Simulate a new email arriving sporadically
            if time.time() % 20 < 5: # Every 20 seconds, simulate an email
                return [{
                    "id": f"mock_{str(uuid.uuid4())[:8]}",
                    "sender": "customer@example.com",
                    "subject": "Broken Item #90210",
                    "body": "Hi, my order arrived broken. I want a refund now!",
                    "timestamp": time.ctime()
                }]
            return []
        else:
            return self.email_manager.fetch_new_emails()

def main():
    worker = ZenithWorker(mock_mode=True)
    while True:
        worker.run_cycle()
        time.sleep(POLL_INTERVAL)

if __name__ == "__main__":
    main()
