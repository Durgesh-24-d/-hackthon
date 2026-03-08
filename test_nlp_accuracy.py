from nlp_engine import NLPEngine

def test_nlp():
    engine = NLPEngine()
    
    test_cases = [
        "My internet is not working, please help.",
        "I want a refund for my last order.",
        "I was charged twice for my subscription.",
        "The router keeps blinking red."
    ]
    
    for text in test_cases:
        print(f"\nText: {text}")
        payload = [{"speaker": "customer", "text": text}]
        result = engine.process_conversation(payload)
        print(f"Detected Category: {result.nlu_extractions.category}")
        print(f"Detected Intent: {result.nlu_extractions.intent}")
        print(f"Suggested Reply: {result.generative_outputs.suggested_reply[:100]}...")

if __name__ == "__main__":
    test_nlp()
