import json
from models import AnalysisResult
from nlp_engine import NLPEngine

def main():
    print("Loading NLP Engine (this will download model weights on first run...)")
    engine = NLPEngine()
    
    sample_conversation = [
        {"speaker": "customer", "text": "I was double-charged for the annual premium plan this month!"},
        {"speaker": "agent", "text": "I can certainly look into that for you. May I have your account number?"},
        {"speaker": "customer", "text": "It's 12345. I am very angry and if this isn't fixed today I am cancelling my subscription and reporting you."},
        {"speaker": "agent", "text": "I apologize for the frustration. I see the duplicate charge of $120.00. I am processing a refund right now."},
    ]
    
    print("\n--- Processing Conversation ---")
    result: AnalysisResult = engine.process_conversation(sample_conversation)
    
    print("\n--- Structured JSON Output ---")
    print(result.model_dump_json(indent=2))

if __name__ == "__main__":
    main()
