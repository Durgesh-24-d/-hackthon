"""
Zenith Absolute v12.0 - Omni-Portal Worker
Polls Email, WhatsApp, and Slack simultaneously and processes each message
through the full 12-stage sequential NLP pipeline, then auto-replies on the
same platform.
"""
import os
import time
import json
import uuid
import requests
import threading
from typing import List, Dict, Any
from portal_manager import PortalManager

API_URL = "http://localhost:8000/process"
LOG_FILE = "omni_processing_log.jsonl"
POLL_INTERVAL = 5

PLATFORM_ICONS = {
    "email":    "EMAIL",
    "slack":    "SLACK",
    "whatsapp": "WHATSAPP",
}

class OmniWorker:
    def __init__(self):
        self.portal_manager = PortalManager()
        self.lock = threading.Lock()
        print("[ZENITH v12.0] Omni-Portal Worker initialized — Email | Slack | WhatsApp")

    def run_cycle(self):
        all_messages = self.portal_manager.get_all_messages()
        if not all_messages:
            print(f"[{time.strftime('%H:%M:%S')}] Omni-Portal polling... no new messages.")
            return

        threads = []
        for msg in all_messages:
            t = threading.Thread(target=self._process_message, args=(msg,))
            threads.append(t)
            t.start()
        for t in threads:
            t.join()

    def _process_message(self, msg: Dict[str, Any]):
        platform = msg.get("platform", "unknown")
        start = time.time()
        print(f"[{PLATFORM_ICONS.get(platform, platform.upper())}] Intake: {msg['sender']} — {msg['subject']}")

        try:
            payload = {
                "sentences": [{"speaker": "customer", "text": msg["body"]}]
            }
            res = requests.post(API_URL, json=payload, timeout=10)
            if res.status_code != 200:
                print(f"  Pipeline error: {res.text}")
                return

            analysis = res.json()
            latency = time.time() - start
            nlu = analysis["nlu_extractions"]
            gen = analysis["generative_outputs"]

            priority = nlu["priority_level"]
            reply_text = gen["suggested_reply"]

            # Platform-aware automated reply
            if priority != "critical":
                self.portal_manager.reply(platform, msg["sender"], reply_text)
                dispatched = True
            else:
                print(f"  [ESCALATION] Human-in-the-loop required for {msg['sender']}")
                dispatched = False

            # Structured log entry
            log_entry = {
                "timestamp":      time.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "message_id":     msg.get("id", str(uuid.uuid4())[:8]),
                "platform":       platform,
                "sender":         msg["sender"],
                "subject":        msg["subject"],
                "latency_s":      round(latency, 2),
                "category":       nlu.get("category", "—"),
                "intent":         nlu.get("intent", "—"),
                "urgency":        nlu.get("urgency_score", 0),
                "priority":       priority,
                "churn_risk":     nlu.get("churn_risk_score", 0),
                "anomaly":        nlu.get("anomaly_detected", False),
                "root_cause":     nlu.get("root_cause", "—"),
                "emotions":       nlu.get("emotions", []),
                "sentiment":      analysis["sentiment_analysis"]["conversation_sentiment"],
                "summary":        gen["auto_summary"],
                "suggested_reply": reply_text,
                "auto_reply_sent": dispatched,
                "full_analysis":  analysis,
            }

            with self.lock:
                with open(LOG_FILE, "a") as f:
                    f.write(json.dumps(log_entry) + "\n")

            status = "DISPATCHED" if dispatched else "ESCALATED"
            print(f"  [{status}] {platform.upper()} | Priority: {priority} | {latency:.2f}s")

        except Exception as e:
            print(f"  [ERROR] {e}")


def main():
    worker = OmniWorker()
    while True:
        worker.run_cycle()
        time.sleep(POLL_INTERVAL)

if __name__ == "__main__":
    main()
