# Enterprise Conversational Intelligence & Auto-Resolution Engine v9 (The Perfect Pipeline)

A production-grade, multi-task NLP platform for enterprise-scale customer conversation analysis.

## v9 Key Features
- **Perfect Navigable Pipeline**: Click any of the 9 processing steps to jump directly to the auditable insight card.
- **Category Router**: Dynamic routing into Product, App, Billing, Damage, or Appreciation branches.
- **Shared Transformer Architecture**: BERT-based contextual encoding for high-fidelity multi-head processing.
- **Priority Scoring**: Weighted correlation of Urgency, Escalation Risk, and Negative Sentiment.

## Audit-Ready Output
Produces strict standard JSON for automated downstream resolution:
```json
{
  "category": "Damage Complaint",
  "intent": "Damage Report",
  "priority_score": 0.92,
  "emotion_analysis": ["Frustration", "Anger"]
}
```

## Performance Evaluation (v9)
| Metric | Result | Benchmark |
| :--- | :--- | :--- |
| **Hamming Loss** | 0.1000 | PASS |
| **ROUGE-L** | 0.7407 | PASS |
| **P95 Latency** | 1.84s | < 5s SLA |

## Setup & Execution
1. `pip install -r requirements.txt`
2. `python main.py` (API)
3. Open `frontend/index.html` (Command Center)

---
*Developed for Global Enterprise Support Efficiency.*
