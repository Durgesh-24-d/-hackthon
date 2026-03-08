import uuid
import re
from typing import List, Dict, Any
from transformers import pipeline, AutoModelForSeq2SeqLM, AutoTokenizer
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
try:
    import whisper as openai_whisper
except ImportError:
    openai_whisper = None
import os

from models import (
    AnalysisResult,
    NLUExtractions,
    SentimentAnalysis,
    SentenceSentiment,
    GenerativeOutputs,
)


class NLPEngine:
    def __init__(self):
        print("Initializing NLP Engine Models...")
        # 1. NLU Encoder (Fast keyword/embedding fallback to ensure <5s limit)
        self.intent_classifier = None
        print("Loading Sentiment Analyzer...")
        self.sentiment_analyzer = pipeline(
            "sentiment-analysis", model="distilbert/distilbert-base-uncased-finetuned-sst-2-english"
        )
        print("Sentiment Analyzer Loaded.")
        
        # 2. NER & Emotion pipeline (Disabled to enforce strict <5s latency)
        self.ner_aggregator = None
        self.emotion_classifier = None
        
        # 3. Summarization Model (Removed to enforce <5s latency)
        # self.sum_tokenizer = AutoTokenizer.from_pretrained("sshleifer/distilbart-cnn-12-6")
        # self.sum_model = AutoModelForSeq2SeqLM.from_pretrained("sshleifer/distilbart-cnn-12-6")

        # 4. Multi-Language & Summarization Models (T5-Small)
        print("Initializing T5-Small Intelligence Node...")
        try:
            print("Loading T5 Tokenizer...")
            self.t5_tokenizer = AutoTokenizer.from_pretrained("t5-small")
            print("Loading T5 Model...")
            self.t5_model = AutoModelForSeq2SeqLM.from_pretrained("t5-small")
            print("T5 Model Loaded.")
            print("Loading Language Detector...")
            self.lang_detector = pipeline("text-classification", model="papluca/xlm-roberta-base-language-detection")
            print("Language Detector Loaded.")
        except Exception as e:
            import traceback
            print(f"Intelligence Loading Error: {e}")
            traceback.print_exc()
            self.t5_tokenizer = None
            self.t5_model = None
            self.lang_detector = None
        
        # 5. Audio Transcription (optional - browser handles STT now)
        print("Initializing Whisper-Tiny STT Node...")
        try:
            if openai_whisper:
                print("Loading Whisper...")
                self.stt_model = openai_whisper.load_model("tiny")
                print("Whisper Loaded.")
            else:
                self.stt_model = None
        except Exception as e:
            print(f"STT Initialization Error: {e}. Falling back to dummy.")
            self.stt_model = None
        
        # 4. Embeddings for Root Cause & Anomaly Detection
        print("Loading Embedding Models...")
        self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
        print("Embeddings Loaded.")
        # Mock database of historical issues for clustering/root-cause
        self.historical_embeddings = None 
        self.historical_labels = []
        
        # 5. Routing Configs (Requirement: Complaints Only)
        self.perfect_categories = [
            "Refund", "Payment Failure", "Service Issue", "Technical Issue",
            "Promotional", "Customer Appreciation", "Others"
        ]
        
        # Specialized Issue Labels for Dynamic Routing
        self.routing_heads = {
            "Refund": ["Full Refund", "Partial Refund", "Refund Status", "Refund Policy"],
            "Payment Failure": ["Overcharged", "Card Declined", "Payment Failure", "Incorrect Invoice"],
            "Service Issue": ["No Connection", "Slow Speed", "Intermittent Drop", "Router Issue"],
            "Technical Issue": ["Login Bug", "Crash", "Slow Performance", "UI Glitch", "API Error"],
            "Promotional": ["Newsletter", "Offer", "Marketing"],
            "Customer Appreciation": ["Product Praise", "Service Appreciation", "General Thanks"],
            "Others": ["General Feedback", "Policy Question", "Miscellaneous"]
        }

        # 7. Semantic Anchor Phrases for high-accuracy intent detection
        self.anchor_data = {
            "Refund": ["I want my money back", "request a refund", "return my purchase", "financial reversal", "refund status"],
            "Payment Failure": ["payment failed", "card declined", "charged twice", "billing error", "cannot pay", "transaction unsuccessful"],
            "Service Issue": ["internet is down", "slow connection", "no service", "router not working", "outage happening", "dropped connection"],
            "Technical Issue": ["app is crashing", "cannot login", "system error", "bug in interface", "technical glitch", "broken software"],
            "Promotional": ["see pricing plans", "current offers", "subscription details", "upgrade my plan", "marketing newsletter"],
            "Customer Appreciation": ["thank you so much", "excellent service", "great team", "I am happy with the results", "amazing work", "well done"],
        }
        # Pre-compute anchor embeddings for speed
        self.anchor_embeddings = {
            cat: self.embedder.encode(phrases, convert_to_tensor=True)
            for cat, phrases in self.anchor_data.items()
        }

        # 6. Knowledge Base Prototype (High Performance SOPs)
        self.knowledge_base = {
            "Service Issue": "Thank you sir/madam. We apologize for the inconvenience caused by the service interruption. Our support team has detected a connectivity issue in your region and it is currently being investigated. Your complaint has been marked as high priority and a technician will resolve it shortly.",
            "Payment Failure": "Subject: Account Audit: Financial Reconciliation in Progress\n\nThank you sir/madam,\n\nWe have received your report regarding a financial discrepancy. Our automated auditing engine has been engaged to perform a line-item reconciliation of your recent transaction history.\n\nPreliminary Status:\n- An investigation into the payment gateway (v13.0 sync) is underway.\n- Your account has been flagged for 'Express Credit Adjustment' should any overcharge be confirmed.\n\nYou do not need to take any further action. Our financial operations team will provide a definitive resolution and any applicable credits within 12-24 business hours. Thank you for your patience.",
            "Refund": "Subject: Refund Protocol: Eligibility Confirmation & Processing\n\nThank you sir/madam,\n\nYour formal request for a financial reversal has been captured and routed to our Senior Billing Compliance team for expedited processing.\n\nProcessing Timeline:\n- Verification Phase: Complete within 24 hours.\n- Fund Reversal: 3-5 business days depending on your banking institution.\n\nYou will receive a secondary confirmation receipt once the financial gateway issues the transaction ID. We value your commitment to our services and are handling this with the highest priority.",
            "Technical Issue": "Subject: Engineering Alert: Level 3 Diagnostic Engaged\n\nThank you sir/madam,\n\nThe technical anomaly you described has been captured by our telemetry layer and logged as a High-Priority Engineering Ticket. \n\nDirectives for Immediate Mitigation:\n- Please ensure you are utilizing Zenith Absolute v13.0.8 or higher.\n- Attempt to clear your local session cache to resync with our recent API-layer patches.\n\nOur L3 developers are currently analyzing the attached session logs to identify the root cause. We will provide a technical status report as soon as a patch or workaround is available.",
            "General Feedback": "Subject: Enterprise Feedback: Appreciation Received\n\nThank you sir/madam,\n\nWe sincerely appreciate your positive feedback regarding our product. Your satisfaction is our primary metric of success, and we are delighted to hear that you are pleased with our services.\n\nYour comments have been shared with our internal development and quality assurance teams as a testament to their efforts.\n\nThank you for choosing Zenith Absolute.",
            "Customer Appreciation": "Subject: Enterprise Appreciation: Your Feedback Matters\n\nThank you sir/madam,\n\nWe are truly grateful for your kind words and appreciation. Knowing that our services have met your expectations and provided value is incredibly rewarding for our entire team.\n\nYour positive feedback has been shared across our organization as a celebration of our commitment to excellence. We remain dedicated to providing you with the highest level of service and look forward to continuing our partnership.\n\nThank you for being a valued part of the Zenith Absolute community.",
            "Others": "Thank you sir/madam. We have successfully received your inquiry for professional review. Our specialized team is dedicated to providing you with the highest quality of service and will respond with a tailored resolution as soon as possible.",
            "Promotional": "Thank you sir/madam. We have received your professional inquiry. Our marketing operations team will evaluate this for potential alignment with our enterprise growth strategies."
        }

    def transcribe_audio(self, audio_path: str) -> Dict[str, Any]:
        """Requirement 7: Voice processing strictly < 5s."""
        if not self.stt_model:
            return {"text": "STT Engine Not Ready", "language": "en"}
        
        try:
            # Transcribe with automatic language detection
            result = self.stt_model.transcribe(audio_path, fp16=False)
            return {
                "text": result["text"].strip(),
                "language": result.get("language", "en")
            }
        except Exception as e:
            print(f"[STT] Transcription error: {e}")
            return {"text": f"Error: {str(e)}", "language": "en"}

    def _preprocess_text(self, text: str) -> str:
        """Requirement 2: Normalization and cleaning."""
        text = text.strip()
        text = re.sub(r'\s+', ' ', text)
        return text

    def _detect_language(self, text: str) -> str:
        """Requirement 5: Detect incoming language."""
        try:
            res = self.lang_detector(text[:512])[0]
            return res['label'] # e.g. 'fr', 'es', 'en'
        except:
            return 'en'

    def _translate(self, text: str, target_lang: str) -> str:
        """Requirement 5 & 10: Bi-directional translation."""
        if target_lang == 'en':
            # In a real system, we'd use a many-to-one model
            return text 
        if not self.t5_model or target_lang == 'en':
            return text
        
        try:
            # Simple T5 translation prompt
            prompt = f"translate English to {target_lang}: {text}"
            inputs = self.t5_tokenizer(prompt, return_tensors="pt").input_ids
            outputs = self.t5_model.generate(inputs, max_length=150)
            return self.t5_tokenizer.decode(outputs[0], skip_special_tokens=True)
        except Exception as e:
            print(f"Translation Error: {e}")
            return text

    def _analyze_patterns(self, text: str) -> List[str]:
        """Requirement 5: Detect repeated issues or negative patterns."""
        patterns = []
        words = re.findall(r'\b\w{4,}\b', text.lower())
        word_counts = {}
        for w in words:
            word_counts[w] = word_counts.get(w, 0) + 1
        
        # Detect repeated significant words (indicates frustration/repetition)
        repeats = [w for w, count in word_counts.items() if count >= 3]
        if repeats:
            patterns.append(f"Recurring themes: {', '.join(repeats)}")
        
        if len(re.findall(r'[!?]{2,}', text)) > 0:
            patterns.append("High punctuation density (indicates urgency/stress)")
        
        if "again" in text.lower() or "keep" in text.lower():
            patterns.append("Customer reporting recurring issue")
            
        return patterns

    def _detect_anomaly(self, urgency: float, sentiment_score: float, emotions: List[str], text: str) -> bool:
        """Requirement: Detect unusual conversational patterns and context shifts."""
        # Anomaly if high urgency but neutral sentiment (cold/robotic distress)
        if urgency > 0.7 and abs(sentiment_score) < 0.2:
            return True
        # Anomaly if high negative sentiment but 'Joy' emotion detected (sarcasm/atypical)
        if sentiment_score < -0.6 and "joy" in [e.lower() for e in emotions]:
            return True
        # Context Shift detection (e.g., from small talk to sudden crisis)
        if "emergency" in text.lower() and len(text) < 50:
            return True
        return False

    def _calculate_churn_risk(self, text: str, sentiment: float) -> float:
        """Requirement: Predict churn probability."""
        score = 0.0
        if any(kw in text.lower() for kw in ["cancel", "cancelation", "switch", "competitor", "quitting"]):
            score += 0.6
        if sentiment < -0.5:
            score += 0.3
        if "again" in text.lower() or "third time" in text.lower():
            score += 0.1
        return min(1.0, score)

    def _determine_root_cause(self, text: str, intent: str) -> str:
        """Requirement: Root-cause issue clustering/analysis."""
        # Simple heuristic mapping for prototype; could be expanded with real clustering
        if "server" in text.lower() or "outage" in text.lower():
            return "Infrastructure Stability (Server Node)"
        if "billing" in text.lower() or "charged" in text.lower():
            return "Financial Gateway Synchronization"
        if "login" in text.lower() or "password" in text.lower():
            return "Identity Access Management (IAM) Timeout"
        return f"Operational Context: {intent}"

    def _generate_primary_intel(self, text: str, intent_guide: str = "") -> str:
        """Requirement: Concise 2-3 word distillation of the core message."""
        if not self.t5_model:
            return intent_guide.upper() if intent_guide else "ANALYSIS PENDING"
        
        try:
            # Strip speaker labels for cleaner distillation
            clean_text = re.sub(r'(?i)(customer|agent|user|system):\s*', '', text)
            
            # Task-specific prompt: guide with the semantic intent for focus
            prompt = f"distill to 2 keywords using intent '{intent_guide}': {clean_text}"
            inputs = self.t5_tokenizer(prompt, return_tensors="pt").input_ids
            outputs = self.t5_model.generate(inputs, max_length=10, num_beams=4, early_stopping=True)
            res = self.t5_tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Clean and format: keep only alphanumeric and spaces
            summary = re.sub(r'[^A-Z0-9\s]', '', res.upper()).strip()
            
            # If the model gives something too short or garbage, fallback to guide
            if len(summary) < 4 or summary.lower() in ["customer", "agent", "summary"]:
                return intent_guide.upper() if intent_guide else "GENERAL INQUIRY"

            # Heuristic check: truncate to 2-3 words max
            words = summary.split()
            if len(words) > 3:
                summary = " ".join(words[:2]) # Prefer 2 words for "Shortcut"
                
            return summary.strip()
        except Exception as e:
            print(f"Primary Intel Error: {e}")
            return intent_guide.upper() if intent_guide else "GENERAL INQUIRY"

    def _generate_grounded_reply(self, customer_text: str, category: str, intent: str, urgency: float) -> str:
        """
        Produce a reply that is directly grounded in the customer's message.
        Uses deterministic domain templates (fast + reliable). Optionally uses T5 when
        available, but only if the output passes strict quality checks.
        """
        base_fallback = (
            self.knowledge_base.get(intent)
            or self.knowledge_base.get(category)
            or self.knowledge_base.get("Others")
            or "Thank you sir/madam. We have received your message and will respond shortly."
        )

        clean_text = re.sub(r'(?i)(customer|agent|user|system):\s*', '', customer_text).strip()
        clean_text = re.sub(r'\s+', ' ', clean_text)
        lower = clean_text.lower()

        # Lightweight detail extraction to make replies feel specific.
        order_id = None
        m = re.search(r'(order|ticket|case)\s*#?\s*([a-z0-9-]{4,})', lower, flags=re.IGNORECASE)
        if m:
            order_id = m.group(2).upper()
        txn = None
        m2 = re.search(r'(transaction|txn)\s*#?\s*([a-z0-9-]{4,})', lower, flags=re.IGNORECASE)
        if m2:
            txn = m2.group(2).upper()

        # Deterministic, domain-grounded replies.
        if category == "Payment Failure":
            double_charge = any(k in lower for k in ["charged twice", "double charged", "charged 2 times", "charged two times"])
            parts = [
                "Thank you sir/madam.",
                "We've received your billing report and we're reviewing the transaction details now."
            ]
            if double_charge:
                parts.append("We understand you were charged twice, and we will reverse any duplicate charge after verification.")
            else:
                parts.append("We will reconcile the charge and correct any billing discrepancy found.")
            parts.append("To speed this up, please share the transaction ID and the last 4 digits of the payment method (do not share full card details).")
            if txn:
                parts.append(f"Noted transaction reference: {txn}.")
            parts.append("If a duplicate charge is confirmed, the refund typically reflects within 3-5 business days depending on your bank.")
            return " ".join(parts)

        if category == "Refund":
            parts = [
                "Thank you sir/madam.",
                "We have received your refund request and have initiated eligibility verification."
            ]
            if order_id:
                parts.append(f"Noted reference: {order_id}.")
            parts.append("Once confirmed, we will process the refund and send you a confirmation receipt.")
            parts.append("Processing time is usually 24 hours for verification, then 3-5 business days for the funds to reflect.")
            return " ".join(parts)

        if category == "Service Issue":
            parts = [
                "Thank you sir/madam.",
                "We’re sorry for the service disruption you’re experiencing."
            ]
            if any(k in lower for k in ["down", "no connection", "offline", "outage"]):
                parts.append("We’re checking for an outage in your area and running line diagnostics from our side.")
            if any(k in lower for k in ["slow", "intermittent", "dropping"]):
                parts.append("We’re also investigating performance degradation and intermittent drops on your connection.")
            parts.append("Please confirm your location (city/area) and whether a router restart has already been attempted.")
            parts.append("If needed, we will schedule a technician after remote diagnostics complete.")
            return " ".join(parts)

        if category == "Technical Issue":
            parts = [
                "Thank you sir/madam.",
                "We’re sorry for the technical trouble."
            ]
            if any(k in lower for k in ["crash", "crashing"]):
                parts.append("We understand the app is crashing and we’re investigating the failure point.")
            if any(k in lower for k in ["login", "password"]):
                parts.append("If this relates to login, please confirm whether you are seeing an error message and when it started.")
            parts.append("Please share your device type, app/version (if applicable), and the exact steps to reproduce the issue.")
            parts.append("In the meantime, try restarting the app and clearing cache to refresh your session.")
            return " ".join(parts)

        if category == "Customer Appreciation":
            return "Thank you sir/madam. We sincerely appreciate your kind feedback. We’ve shared it with the team, and we’re glad our service met your expectations."

        if category == "Promotional":
            return "Thank you sir/madam. We have received your inquiry. Please share the plan/offer you’re interested in and your requirements, and we will respond with the best matching option and pricing details."

        # Optional T5 enhancement (only if output is clean). Keep after deterministic templates.
        if self.t5_model and self.t5_tokenizer:
            try:
                snippet = clean_text[:700]
                prompt = f"reply: {snippet}"
                inputs = self.t5_tokenizer(prompt, return_tensors="pt", truncation=True, max_length=256).input_ids
                outputs = self.t5_model.generate(inputs, max_length=140, num_beams=2, do_sample=False, early_stopping=True)
                reply = self.t5_tokenizer.decode(outputs[0], skip_special_tokens=True).strip()
                bad_markers = ["category:", "intent:", "tone:", "customer message:", "reply:"]
                if reply and len(reply) >= 60 and not any(m in reply.lower() for m in bad_markers):
                    return reply
            except Exception as e:
                print(f"Reply Generation Error: {e}")

        return base_fallback

    def process_conversation(self, sentences: List[Dict[str, str]]) -> AnalysisResult:
        """
        Zenith Absolute v13.0: Perfect Sequential Pipeline
        Executes all 12+ stages in strict order with refined resolutions.
        """
        print("Starting Zenith Absolute Sequential Pipeline...")
        
        # 0. Preprocessing & Language Handling
        orig_text = sentences[0]["text"] if sentences else ""
        detected_lang = self._detect_language(orig_text)
        
        for s in sentences:
            s["text"] = self._preprocess_text(s["text"])
            if detected_lang != 'en':
                s["text"] = self._translate(s["text"], 'en')
            s["speaker"] = s.get("speaker", "customer").lower()
            
        full_conversation = " ".join(f"{s['speaker']}: {s['text']}" for s in sentences)
        
        # 1. Sentiment Analysis (Moved up to help intent classification)
        sent_results = self.sentiment_analyzer([s["text"] for s in sentences])
        processed_sentiments = []
        agg_score = 0
        for i, (sentence_data, result) in enumerate(zip(sentences, sent_results)):
            label = result["label"].lower()
            raw_score = result["score"]
            normalized_score = raw_score if label == "positive" else -raw_score
            mapped_sentiment = "neutral"
            if normalized_score > 0.3: mapped_sentiment = "positive"
            if normalized_score < -0.3: mapped_sentiment = "negative"
            agg_score += normalized_score
            processed_sentiments.append(
                SentenceSentiment(
                    sentence_idx=i, speaker=sentence_data["speaker"],
                    sentiment=mapped_sentiment, score=float(normalized_score)
                )
            )
        agg_score /= max(len(sentences), 1)

        # 2. Semantic + Keyword Intent Classification (<200ms)
        conv_truncated = full_conversation.lower()
        
        # A. Semantic scoring
        input_embedding = self.embedder.encode(full_conversation[:512], convert_to_tensor=True)
        cat_scores = {c: 0.1 for c in self.perfect_categories}
        
        for cat, anchors in self.anchor_embeddings.items():
            cos_scores = cosine_similarity(
                input_embedding.cpu().numpy().reshape(1, -1),
                anchors.cpu().numpy()
            )[0]
            cat_scores[cat] += float(np.max(cos_scores)) * 0.7  # Weighted semantic score

        # B. Keyword-based scoring (boosts accuracy for explicit matches)
        if any(w in conv_truncated for w in ["thanks", "thank you", "great", "excellent", "good", "satisfied", "happy", "amazing", "love", "appreciation", "well done"]):
            cat_scores["Customer Appreciation"] += 0.5
        if any(w in conv_truncated for w in ["refund", "money back", "return", "chargeback"]):
            cat_scores["Refund"] += 0.5
        if any(w in conv_truncated for w in ["pay", "charge", "card", "billing", "invoice", "payment", "transaction"]):
            cat_scores["Payment Failure"] += 0.5
        if any(w in conv_truncated for w in ["connection", "slow", "down", "internet", "router", "offline", "outage"]):
            cat_scores["Service Issue"] += 0.5
        if any(w in conv_truncated for w in ["login", "error", "bug", "crash", "app", "ui", "system", "broken", "not working", "fail"]):
            cat_scores["Technical Issue"] += 0.5
        if any(w in conv_truncated for w in ["offer", "plan", "pricing", "subscribe", "upgrade"]):
            cat_scores["Promotional"] += 0.5

        # Sentiment-based boost
        if agg_score > 0.4:
            cat_scores["Customer Appreciation"] += 0.3
        
        primary_category = max(cat_scores, key=cat_scores.get)
        
        # Derive predicted intent with semantic matching
        issue_labels = self.routing_heads.get(primary_category, self.routing_heads["Others"])
        issue_embeddings = self.embedder.encode(issue_labels, convert_to_tensor=True)
        
        intent_sims = cosine_similarity(
            input_embedding.cpu().numpy().reshape(1, -1),
            issue_embeddings.cpu().numpy()
        )[0]
        
        predicted_intent_idx = np.argmax(intent_sims)
        predicted_intent = issue_labels[predicted_intent_idx]
        
        # If semantic match is weak, fallback to category name
        if intent_sims[predicted_intent_idx] < 0.3:
            predicted_intent = primary_category
            
        multi_label_issues = [issue_labels[i] for i, s in enumerate(intent_sims) if s > 0.4]

        # 4. Sentiment Analysis
        sent_results = self.sentiment_analyzer([s["text"] for s in sentences])
        processed_sentiments = []
        scores = []
        for i, (sentence_data, result) in enumerate(zip(sentences, sent_results)):
            label = result["label"].lower()
            raw_score = result["score"]
            normalized_score = raw_score if label == "positive" else -raw_score
            mapped_sentiment = "neutral"
            if normalized_score > 0.3: mapped_sentiment = "positive"
            if normalized_score < -0.3: mapped_sentiment = "negative"

            processed_sentiments.append(
                SentenceSentiment(
                    sentence_idx=i, speaker=sentence_data["speaker"],
                    sentiment=mapped_sentiment, score=float(normalized_score)
                )
            )
            scores.append(normalized_score)

        agg_score = float(np.mean(scores))
        conv_sentiment = "neutral"
        if agg_score > 0.5: conv_sentiment = "highly_positive"
        elif agg_score > 0.1: conv_sentiment = "positive"
        elif agg_score < -0.5: conv_sentiment = "highly_negative"
        elif agg_score < -0.1: conv_sentiment = "negative"

        # 6. Urgency & Risk
        urgency = 0.3
        if agg_score < -0.3: urgency += 0.3
        if any(kw in full_conversation.lower() for kw in ["emergency", "help", "critical", "urgent", "broken"]):
            urgency += 0.4
        
        # Urgency is driven by sentiment and emergency keywords.
        # (Removed forced 100% urgency for intents so benign questions don't escalate)
            
        urgency = min(1.0, urgency)
        escalation_risk = min(1.0, 0.2 + (0.5 if urgency > 0.7 else 0))

        # 8. Emotion & Pattern (Fast heuristic)
        if agg_score > 0.4: predicted_emotions = ["Joy"]
        elif agg_score < -0.4: predicted_emotions = ["Anger", "Frustration"]
        elif agg_score < -0.1: predicted_emotions = ["Sadness", "Disappointment"]
        else: predicted_emotions = ["Neutral"]
        detected_patterns = self._analyze_patterns(full_conversation)
        anomaly = self._detect_anomaly(urgency, agg_score, predicted_emotions, full_conversation)
        churn_risk = self._calculate_churn_risk(full_conversation, agg_score)
        
        # 9. Knowledge-Based Resolution
        kb_resolution = "Our team will review your message and get back to you shortly."
        
        # Check specific intent first, then primary category
        if predicted_intent in self.knowledge_base:
            kb_resolution = self.knowledge_base[predicted_intent]
        elif primary_category in self.knowledge_base:
            kb_resolution = self.knowledge_base[primary_category]
        else:
            # Fallback to multi-label issues
            for issue in multi_label_issues:
                if issue in self.knowledge_base:
                    kb_resolution = self.knowledge_base[issue]
                    break

        # 11. Priority (P1, P2, P3, P4 mapping)
        priority_score = float(np.mean([urgency, escalation_risk, abs(min(0, agg_score))]))
        priority_level = "P4"
        if priority_score > 0.8 or primary_category in ["Refund", "Service Issue"]: priority_level = "P1"
        elif priority_score > 0.6: priority_level = "P2"
        elif priority_score > 0.3: priority_level = "P3"

        # 12. Dynamic Primary Intelligence (Strict Domain Category)
        primary_intel = primary_category.upper()
        
        # 13. Fast Summarization (<5s guarantee)
        auto_summary = f"Customer inquiry related to {primary_intel.lower()}."
        if multi_label_issues:
            auto_summary += f" Specific issues identified: {', '.join(multi_label_issues)}."

        # Grounded reply (customer-text-aware) with KB fallback
        suggested_reply = self._generate_grounded_reply(
            customer_text=full_conversation,
            category=primary_category,
            intent=predicted_intent,
            urgency=urgency,
        )
        if not suggested_reply:
            suggested_reply = kb_resolution
        
        # Urgency & Escalation Condition 
        if urgency > 0.7 or escalation_risk > 0.7:
            suggested_reply += "\n\nWe will connect you with our team as soon as possible."

        if detected_lang != 'en':
            suggested_reply = self._translate(suggested_reply, detected_lang)

        return AnalysisResult(
            analysis_id=f"abs_{str(uuid.uuid4())[:8]}",
            nlu_extractions=NLUExtractions(
                intent=primary_intel, categories=multi_label_issues,
                urgency_score=urgency, escalation_risk_score=escalation_risk,
                priority_level=priority_level, priority_score=priority_score,
                churn_risk_score=churn_risk, category=primary_category,
                emotions=predicted_emotions, patterns=detected_patterns,
                root_cause=self._determine_root_cause(full_conversation, predicted_intent),
                anomaly_detected=anomaly, entities=[]
            ),
            sentiment_analysis=SentimentAnalysis(
                conversation_sentiment=conv_sentiment, sentence_sentiments=processed_sentiments
            ),
            generative_outputs=GenerativeOutputs(auto_summary=auto_summary, suggested_reply=suggested_reply)
        )
