from email_engine import EmailEngine
import time

def verify_system():
    engine = EmailEngine()
    engine.mock_mode = True # Force mock mode for verification
    print("\nStarting System Verification (3 Cycles)...")
    
    for i in range(1, 4):
        print(f"\n--- Cycle {i} ---")
        results = engine.run_cycle()
        if results:
            for res in results:
                print(f"Verified Entry: {res['detected_intent']} | {res['sentiment']}")
        else:
            print("No emails to process in this cycle.")
        time.sleep(2)
    
    print("\nVerification Complete.")

if __name__ == "__main__":
    verify_system()
