"""
Seed the email log with 5 realistic mock emails immediately.
Run: python seed_emails.py
"""
import sys
sys.path.insert(0, '.')
import requests
# Monkey-patch to increase timeout for seed
_orig_post = requests.post
def _post_long(*a, **kw):
    kw['timeout'] = kw.get('timeout', 120)
    return _orig_post(*a, **kw)
requests.post = _post_long
from email_engine import EmailEngine
import time

MOCK_EMAILS = [
    {
        "uid": "seed_001", "message_id": "<seed_001@zenith>", "references": "",
        "sender": "alice.johnson@customer.com", "sender_raw": "Alice Johnson <alice.johnson@customer.com>",
        "subject": "Order arrived completely damaged!",
        "timestamp": "2026-03-05T18:00:00Z",
        "body": "Hi, I ordered a laptop stand (Order #78432) and it arrived completely smashed. The box was intact but the product inside is broken. I paid $120 for this! I demand a full refund immediately or I will dispute the charge with my bank. This is completely unacceptable."
    },
    {
        "uid": "seed_002", "message_id": "<seed_002@zenith>", "references": "",
        "sender": "bob.smith@enterprise.com", "sender_raw": "Bob Smith <bob.smith@enterprise.com>",
        "subject": "Payment failed but card was charged twice",
        "timestamp": "2026-03-05T18:05:00Z",
        "body": "Hello support team, I attempted to purchase your Pro subscription yesterday and the payment failed. However, I can see TWO charges of $49.99 on my bank statement. My account still shows free tier. Please refund both charges immediately and escalate this to billing. I have been a customer for 3 years."
    },
    {
        "uid": "seed_003", "message_id": "<seed_003@zenith>", "references": "",
        "sender": "priya.k@startup.io", "sender_raw": "Priya K <priya.k@startup.io>",
        "subject": "App crashes on iOS when opening billing section",
        "timestamp": "2026-03-05T18:10:00Z",
        "body": "Your mobile app keeps crashing every time I try to open the billing or subscription section on iOS 17. I have tried reinstalling 3 times. I cannot manage my plan at all. This bug needs to be fixed urgently as I need to upgrade before the end of month."
    },
    {
        "uid": "seed_004", "message_id": "<seed_004@zenith>", "references": "",
        "sender": "happy.customer@gmail.com", "sender_raw": "Happy Customer <happy.customer@gmail.com>",
        "subject": "Amazing customer service experience!",
        "timestamp": "2026-03-05T18:15:00Z",
        "body": "I just wanted to take a moment to say how impressed I am with your support team. My issue was resolved in under 10 minutes and the agent was extremely helpful and professional. The product itself is also fantastic. Keep up the great work!"
    },
    {
        "uid": "seed_005", "message_id": "<seed_005@zenith>", "references": "",
        "sender": "enterprise.admin@bigcorp.com", "sender_raw": "Enterprise Admin <enterprise.admin@bigcorp.com>",
        "subject": "URGENT: Cannot manage team subscriptions - affecting 50 users",
        "timestamp": "2026-03-05T18:20:00Z",
        "body": "URGENT: Our company account cannot add or remove team members from the subscription. We manage 50 user licenses and the admin panel is throwing error 500 when accessing team management. This is blocking our entire onboarding process for new hires starting Monday. We need this resolved IMMEDIATELY or we will have to look at alternative platforms."
    }
]

def main():
    print("\n=== Zenith Email Seed Script ===")
    engine = EmailEngine()
    engine.mock_mode = True  # Force mock mode for seeding
    
    for i, em in enumerate(MOCK_EMAILS, 1):
        print(f"\n[{i}/5] Processing: {em['subject'][:50]}...")
        t0 = time.time()
        analysis = engine.analyze(em)
        if not analysis:
            print("  NLP failed, skipping.")
            continue
        latency = time.time() - t0
        nlu = analysis['nlu_extractions']
        print(f"  Category={nlu.get('category')} | Priority={nlu.get('priority_level','').upper()} | Latency={latency:.2f}s")
        engine.log(em, analysis, latency, True)
        time.sleep(1)
    
    print("\n=== Done! 5 emails seeded into email_auto_reply_log.jsonl ===")
    print("Open http://localhost:3000 -> Email Intelligence to see all data.\n")

if __name__ == "__main__":
    main()
