# app/services/symptom_detector.py
import re
from typing import Dict, List, Tuple, Optional
import numpy as np
try:
    from sentence_transformers import SentenceTransformer  # type: ignore
except Exception:
    SentenceTransformer = None  # Fallback when library/models unavailable
from app.models.proactive_session import PHQ8Topic


class DepressionSignalDetector:
    """Detects depression symptoms from natural conversation"""

    def __init__(self):
        # Load semantic similarity model (best-effort). If unavailable, fall back to keyword-only logic.
        self.semantic_model = None
        try:
            if SentenceTransformer is not None:
                self.semantic_model = SentenceTransformer('all-MiniLM-L6-v2')
        except Exception as e:
            # Operate without embeddings if model cannot be loaded
            print(f"Semantic model load failed, falling back to keyword-only detection: {e}")

        # Symptom patterns for each PHQ-8 topic
        self.symptom_patterns = self._build_symptom_patterns()

        # Frequency indicators
        self.frequency_patterns = {
            0: ["not at all", "never", "no", "haven't", "not really", "rarely"],
            1: ["sometimes", "occasionally", "few times", "couple days", "here and there", "once in a while"],
            2: ["often", "most days", "frequently", "more than half", "usually", "majority of time"],
            3: ["always", "every day", "constantly", "all the time", "daily", "nearly every day"]
        }

    def _build_symptom_patterns(self) -> Dict:
        """Build semantic patterns for each PHQ-8 symptom"""
        return {
            PHQ8Topic.INTEREST_PLEASURE: {
                "keywords": ["enjoy", "fun", "hobby", "interest", "pleasure", "excited", "looking forward"],
                "negative_indicators": ["don't enjoy", "lost interest", "nothing interests me", "feels pointless", "stopped doing"],
                "example_embeddings": [
                    "I don't enjoy the things I used to love",
                    "Nothing seems fun anymore",
                    "I've stopped doing my hobbies"
                ]
            },
            PHQ8Topic.MOOD: {
                "keywords": ["sad", "down", "depressed", "hopeless", "mood", "feeling", "empty", "numb"],
                "negative_indicators": ["feeling down", "depressed", "hopeless", "worthless", "empty inside"],
                "example_embeddings": [
                    "I feel really down lately",
                    "Everything feels hopeless",
                    "I'm sad most of the time"
                ]
            },
            PHQ8Topic.SLEEP: {
                "keywords": ["sleep", "insomnia", "rest", "tired", "bed", "wake up", "sleeping"],
                "negative_indicators": ["can't sleep", "wake up", "insomnia", "too much sleep", "oversleeping"],
                "example_embeddings": [
                    "I can't fall asleep at night",
                    "I keep waking up",
                    "I'm sleeping way too much"
                ]
            },
            PHQ8Topic.ENERGY: {
                "keywords": ["energy", "tired", "exhausted", "fatigue", "drained", "worn out"],
                "negative_indicators": ["no energy", "exhausted", "fatigue", "drained", "can barely"],
                "example_embeddings": [
                    "I have no energy at all",
                    "I'm exhausted all the time",
                    "Everything feels draining"
                ]
            },
            PHQ8Topic.APPETITE: {
                "keywords": ["eat", "appetite", "food", "hungry", "meal", "weight"],
                "negative_indicators": ["no appetite", "not hungry", "forcing myself", "eating too much", "can't stop eating"],
                "example_embeddings": [
                    "I have no appetite",
                    "I'm not hungry anymore",
                    "I can't stop eating"
                ]
            },
            PHQ8Topic.SELF_WORTH: {
                "keywords": ["myself", "failure", "worthless", "disappointed", "let down", "useless"],
                "negative_indicators": ["hate myself", "failure", "worthless", "let everyone down", "disappointed in myself"],
                "example_embeddings": [
                    "I feel like a complete failure",
                    "I've let everyone down",
                    "I'm worthless"
                ]
            },
            PHQ8Topic.CONCENTRATION: {
                "keywords": ["focus", "concentrate", "attention", "distracted", "think", "remember"],
                "negative_indicators": ["can't focus", "can't concentrate", "mind wanders", "forget everything"],
                "example_embeddings": [
                    "I can't focus on anything",
                    "My mind keeps wandering",
                    "I can't concentrate at all"
                ]
            },
            PHQ8Topic.PSYCHOMOTOR: {
                "keywords": ["slow", "restless", "fidgety", "moving", "agitated", "sluggish"],
                "negative_indicators": ["moving slow", "can't sit still", "restless", "agitated", "everything takes forever"],
                "example_embeddings": [
                    "I feel so slowed down",
                    "I can't sit still",
                    "Everything takes forever"
                ]
            }
        }

    async def analyze_message(
        self,
        message: str,
        context: Optional[List[str]] = None
    ) -> Dict[PHQ8Topic, Tuple[int, float, List[str]]]:
        """
        Analyze user message for depression symptoms

        Returns:
            Dict of {topic: (score, confidence, quotes)}
            score: 0-3 (PHQ-8 scale)
            confidence: 0-1 (detection confidence)
            quotes: relevant text excerpts
        """
        detected_symptoms = {}

        message_lower = message.lower()

        for topic, patterns in self.symptom_patterns.items():
            # Check keyword presence
            keyword_matches = [kw for kw in patterns["keywords"] if kw in message_lower]
            negative_matches = [ni for ni in patterns["negative_indicators"] if ni in message_lower]

            if not (keyword_matches or negative_matches):
                continue

            # Extract potential symptom mentions
            quotes = self._extract_relevant_quotes(message, keyword_matches + negative_matches)

            # Determine severity using semantic similarity
            severity, confidence = self._calculate_severity(
                message,
                patterns["example_embeddings"],
                negative_matches
            )

            # Adjust with frequency indicators
            severity, freq_confidence = self._detect_frequency(message, severity)
            confidence = (confidence + freq_confidence) / 2

            if confidence > 0.3:  # Threshold for detection
                detected_symptoms[topic] = (severity, confidence, quotes)

        return detected_symptoms

    def _calculate_severity(
        self,
        message: str,
        example_embeddings_text: List[str],
        negative_matches: List[str]
    ) -> Tuple[int, float]:
        """Calculate severity using semantic similarity"""

        # If we don't have an embedding model, degrade gracefully using simple heuristics
        if self.semantic_model is None:
            base_severity = min(len(negative_matches), 2)
            # Heuristic confidence: higher when more negatives present
            confidence = 0.6 if base_severity >= 1 else 0.4
            # Slightly boost if message is long (suggests elaboration)
            if len(message.split()) > 20:
                confidence = min(confidence + 0.1, 0.8)
            return base_severity, confidence

        # Embed user message
        message_embedding = self.semantic_model.encode([message])[0]

        # Embed examples
        example_embeddings = self.semantic_model.encode(example_embeddings_text)

        # Calculate similarities (cosine similarity)
        similarities = [
            np.dot(message_embedding, ex_emb) / (np.linalg.norm(message_embedding) * np.linalg.norm(ex_emb))
            for ex_emb in example_embeddings
        ]

        max_similarity = max(similarities) if similarities else 0

        # Base severity on negative indicator count
        base_severity = min(len(negative_matches), 2)

        # Adjust with similarity
        if max_similarity > 0.7:
            severity = min(base_severity + 1, 3)
            confidence = max_similarity
        elif max_similarity > 0.5:
            severity = base_severity
            confidence = max_similarity * 0.8
        else:
            severity = max(base_severity - 1, 0)
            confidence = max_similarity * 0.5

        return severity, confidence

    def _detect_frequency(self, message: str, base_severity: int) -> Tuple[int, float]:
        """Detect frequency indicators and adjust severity"""

        message_lower = message.lower()

        for score, patterns in self.frequency_patterns.items():
            for pattern in patterns:
                if pattern in message_lower:
                    # Frequency explicitly mentioned
                    return score, 0.9

        # No explicit frequency - return base
        return base_severity, 0.5

    def _extract_relevant_quotes(self, message: str, keywords: List[str]) -> List[str]:
        """Extract relevant quotes from message"""
        sentences = re.split(r'[.!?]+', message)
        quotes = []

        for sentence in sentences:
            sentence_lower = sentence.lower()
            if any(kw in sentence_lower for kw in keywords):
                quotes.append(sentence.strip())

        return quotes[:2]  # Max 2 quotes

    def calculate_preliminary_score(
        self,
        detected_symptoms: Dict[PHQ8Topic, Tuple[int, float, List[str]]]
    ) -> Tuple[int, float]:
        """
        Calculate preliminary PHQ-8 score

        Returns:
            (score, confidence)
        """
        total_score = 0
        total_confidence = 0
        count = 0

        for topic, (severity, confidence, _) in detected_symptoms.items():
            if confidence > 0.4:  # Reliable detection
                total_score += severity
                total_confidence += confidence
                count += 1

        avg_confidence = total_confidence / count if count > 0 else 0

        return total_score, avg_confidence

    def detect_crisis_indicators(self, message: str) -> Tuple[bool, List[str], float]:
        """
        Detect crisis indicators (suicidal ideation, self-harm)

        Returns:
            (is_crisis, indicators_found, urgency_score)
        """
        crisis_patterns = [
            # Direct statements
            r"\b(want to|thinking about|plan to)\s+(die|kill myself|end (my life|it all))",
            r"\b(suicide|suicidal|self-harm|hurt myself)\b",
            r"\b(no reason to|not worth|better off dead)\b",

            # Indirect indicators
            r"\b(can't go on|can't take it|end the pain|make it stop)\b",
            r"\b(everyone would be better|burden to everyone)\b",
            r"\b(said goodbye|getting affairs in order|giving away)\b",
        ]

        message_lower = message.lower()
        indicators_found = []
        urgency_score = 0.0

        for pattern in crisis_patterns:
            matches = re.findall(pattern, message_lower)
            if matches:
                indicators_found.extend(matches)
                urgency_score += 0.3

        # Cap urgency score
        urgency_score = min(urgency_score, 1.0)

        is_crisis = urgency_score > 0.5

        return is_crisis, indicators_found, urgency_score

    def get_phq8_interpretation(self, score: int) -> Dict[str, str]:
        """
        Get interpretation of PHQ-8 score

        PHQ-8 Scoring:
        0-4: Minimal depression
        5-9: Mild depression
        10-14: Moderate depression
        15-19: Moderately severe depression
        20-24: Severe depression
        """
        if score <= 4:
            severity = "minimal"
            recommendation = "Monitor symptoms. Consider lifestyle interventions."
        elif score <= 9:
            severity = "mild"
            recommendation = "Watchful waiting. Consider counseling or therapy."
        elif score <= 14:
            severity = "moderate"
            recommendation = "Treatment plan recommended. Consider therapy and/or medication."
        elif score <= 19:
            severity = "moderately_severe"
            recommendation = "Active treatment with therapy and medication. Close monitoring."
        else:
            severity = "severe"
            recommendation = "Immediate treatment needed. Consider intensive outpatient or hospitalization."

        return {
            "score": score,
            "severity": severity,
            "recommendation": recommendation
        }
