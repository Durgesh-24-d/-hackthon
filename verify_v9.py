import json
from nlp_engine import NLPEngine

def verify_pipeline():
    print("--- V9 PERFECT PIPELINE VERIFICATION ---")
    engine = NLPEngine()
    
    # Test Case: Damage Complaint (as requested in example)
    conversation = [
        {"speaker": "customer", "text": "The box arrived completely crushed! The product inside is shattered into pieces. I am so angry and I need a refund right now."},
        {"speaker": "agent", "text": "I'm sorry to hear that. Can you provide the order number?"}
    ]
    
    print("\nProcessing 'Damage Complaint' conversation...")
    result = engine.process_conversation(conversation)
    
    # Extract data for JSON verification
    nlu = result.nlu_extractions
    sa = result.sentiment_analysis
    gen = result.generative_outputs
    
    # Build the required "Perfect Pipeline" output
    output = {
        "category": nlu.category,
        "intent": nlu.intent,
        "multi_label_issues": nlu.categories,
        "sentence_sentiments": [s.sentiment for s in sa.sentence_sentiments],
        "conversation_sentiment": sa.conversation_sentiment,
        "urgency": "High" if nlu.urgency_score > 0.7 else "Medium",
        "escalation_risk": round(nlu.escalation_risk_score, 2),
        "emotion_analysis": nlu.emotions,
        "root_cause": nlu.root_cause,
        "summary": gen.auto_summary,
        "suggested_reply": gen.suggested_reply,
        "priority_score": round(nlu.priority_score, 2)
    }
    
    print("\n[VERIFIED JSON OUTPUT]")
    print(json.dumps(output, indent=2))
    
    # Verification assertions
    assert output["category"] == "Damage Complaint", f"Expected Damage Complaint, got {output['category']}"
    assert "Product Damage" in output["multi_label_issues"] or "Delivery Damage" in output["multi_label_issues"], "Missing Damage-related issues"
    assert output["priority_score"] > 0.5, "Priority score should be high for this case"
    
    print("\n--- VERIFICATION SUCCESSFUL ---")
    print("v9 Perfect Pipeline is Audit-Ready.")

if __name__ == "__main__":
    verify_pipeline()
