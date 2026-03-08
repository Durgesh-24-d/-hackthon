from typing import List, Literal, Dict, Any
from pydantic import BaseModel, ConfigDict, Field

class SentenceSentiment(BaseModel):
    sentence_idx: int
    speaker: Literal["customer", "agent"]
    sentiment: Literal["positive", "neutral", "negative"]
    score: float = Field(..., ge=-1.0, le=1.0)

class SentimentAnalysis(BaseModel):
    conversation_sentiment: Literal["highly_negative", "negative", "neutral", "positive", "highly_positive"]
    sentence_sentiments: List[SentenceSentiment]

class NLUExtractions(BaseModel):
    intent: str
    categories: List[str]
    urgency_score: float = Field(..., ge=0.0, le=1.0)
    escalation_risk_score: float = Field(..., ge=0.0, le=1.0)
    priority_level: Literal["P1", "P2", "P3", "P4"] = Field(default="P4")
    emotions: List[str] = Field(default_factory=list)
    patterns: List[str] = Field(default_factory=list)
    root_cause: str = Field(default="N/A")
    anomaly_detected: bool = Field(default=False)
    category: str = Field(default="Others")
    priority_score: float = Field(default=0.0)
    churn_risk_score: float = Field(default=0.0)
    entities: List[Dict[str, Any]] = Field(default_factory=list)

class GenerativeOutputs(BaseModel):
    auto_summary: str
    suggested_reply: str

class AnalysisResult(BaseModel):
    analysis_id: str
    nlu_extractions: NLUExtractions
    sentiment_analysis: SentimentAnalysis
    generative_outputs: GenerativeOutputs
    
    model_config = ConfigDict(extra="forbid")
