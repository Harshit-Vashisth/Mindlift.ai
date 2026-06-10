# app/services/severity_analyzer.py
"""
Depression Severity Analyzer

Interprets PHQ-8 scores and provides clinical recommendations
"""
from enum import Enum
from typing import List
from pydantic import BaseModel


class SeverityLevel(str, Enum):
    """PHQ-8 severity levels"""
    NONE_MINIMAL = "none_minimal"        # 0-4
    MILD = "mild"                         # 5-9
    MODERATE = "moderate"                 # 10-14
    MODERATELY_SEVERE = "moderately_severe"  # 15-19
    SEVERE = "severe"                     # 20-24


class SeverityAnalysis(BaseModel):
    """Analysis result for PHQ-8 score"""
    score: int
    severity_level: SeverityLevel
    interpretation: str
    recommendations: List[str]
    requires_immediate_attention: bool
    suggested_treatment: str


class DepressionSeverityAnalyzer:
    """
    Analyzes PHQ-8 scores and provides clinical interpretations

    PHQ-8 Scoring:
    - 0-4: None-minimal depression
    - 5-9: Mild depression
    - 10-14: Moderate depression
    - 15-19: Moderately severe depression
    - 20-24: Severe depression
    """

    def calculate_severity(self, phq8_score: int) -> SeverityAnalysis:
        """
        Calculate severity level and provide recommendations

        Args:
            phq8_score: Total PHQ-8 score (0-24)

        Returns:
            SeverityAnalysis with interpretation and recommendations
        """

        # Ensure score is within valid range
        phq8_score = max(0, min(24, phq8_score))

        if phq8_score <= 4:
            return self._analyze_none_minimal(phq8_score)
        elif phq8_score <= 9:
            return self._analyze_mild(phq8_score)
        elif phq8_score <= 14:
            return self._analyze_moderate(phq8_score)
        elif phq8_score <= 19:
            return self._analyze_moderately_severe(phq8_score)
        else:
            return self._analyze_severe(phq8_score)

    def _analyze_none_minimal(self, score: int) -> SeverityAnalysis:
        """None to minimal depression (0-4)"""
        return SeverityAnalysis(
            score=score,
            severity_level=SeverityLevel.NONE_MINIMAL,
            interpretation="You're showing minimal signs of depression, which is great! It sounds like you're managing things well overall.",
            recommendations=[
                "Continue with activities you enjoy",
                "Maintain healthy sleep and eating habits",
                "Stay connected with friends and family",
                "Consider stress management techniques like mindfulness or exercise",
                "Monitor your mood and reach out if things change"
            ],
            requires_immediate_attention=False,
            suggested_treatment="No treatment needed. Continue self-care and wellness activities."
        )

    def _analyze_mild(self, score: int) -> SeverityAnalysis:
        """Mild depression (5-9)"""
        return SeverityAnalysis(
            score=score,
            severity_level=SeverityLevel.MILD,
            interpretation="You're experiencing some mild symptoms of depression. These are worth paying attention to and addressing early.",
            recommendations=[
                "Consider talking to a counselor or therapist",
                "Engage in regular physical activity (30 min, 3-5x/week)",
                "Practice good sleep hygiene",
                "Connect with supportive friends and family",
                "Try stress reduction techniques (meditation, deep breathing)",
                "Consider joining a support group",
                "Monitor symptoms - if they worsen, seek professional help"
            ],
            requires_immediate_attention=False,
            suggested_treatment="Watchful waiting with self-help strategies. Consider counseling or psychotherapy if symptoms persist."
        )

    def _analyze_moderate(self, score: int) -> SeverityAnalysis:
        """Moderate depression (10-14)"""
        return SeverityAnalysis(
            score=score,
            severity_level=SeverityLevel.MODERATE,
            interpretation="You're experiencing moderate symptoms of depression that are likely affecting your daily life. Professional support would be beneficial.",
            recommendations=[
                "Schedule an appointment with a mental health professional (therapist or psychiatrist)",
                "Consider evidence-based therapy (CBT, IPT, or similar)",
                "Discuss whether medication might be helpful with a doctor",
                "Create a structured daily routine",
                "Engage in behavioral activation (scheduled activities)",
                "Maintain social connections even when you don't feel like it",
                "Practice self-compassion and avoid self-criticism",
                "Consider online therapy if in-person isn't accessible"
            ],
            requires_immediate_attention=False,
            suggested_treatment="Active treatment recommended: psychotherapy and/or antidepressant medication. Regular follow-up."
        )

    def _analyze_moderately_severe(self, score: int) -> SeverityAnalysis:
        """Moderately severe depression (15-19)"""
        return SeverityAnalysis(
            score=score,
            severity_level=SeverityLevel.MODERATELY_SEVERE,
            interpretation="You're experiencing moderately severe depression that is significantly impacting your life. It's important to seek professional help soon.",
            recommendations=[
                "Contact a mental health professional within the next few days",
                "Consider both therapy AND medication - combination is often most effective",
                "Ask your doctor about antidepressant options",
                "Consider intensive outpatient programs if available",
                "Tell someone you trust about what you're going through",
                "Create a safety plan if you have any thoughts of self-harm",
                "Avoid major life decisions while feeling this way",
                "Be patient with yourself - recovery takes time",
                "Schedule regular follow-ups (weekly or bi-weekly)"
            ],
            requires_immediate_attention=True,
            suggested_treatment="Active treatment with close monitoring: psychotherapy AND medication recommended. Consider intensive outpatient treatment."
        )

    def _analyze_severe(self, score: int) -> SeverityAnalysis:
        """Severe depression (20-24)"""
        return SeverityAnalysis(
            score=score,
            severity_level=SeverityLevel.SEVERE,
            interpretation="You're experiencing severe depression symptoms. This requires immediate professional attention and support.",
            recommendations=[
                "Seek professional help TODAY - call a mental health crisis line or go to emergency room if needed",
                "Contact a psychiatrist or mental health clinic immediately",
                "Consider medication - often necessary at this severity level",
                "May need intensive treatment: intensive outpatient program (IOP) or partial hospitalization",
                "Create a safety plan and share it with someone you trust",
                "Remove access to means of self-harm if having those thoughts",
                "Have someone check in on you daily",
                "Don't make major decisions or changes right now",
                "Know that with proper treatment, you WILL feel better",
                "Call 988 (Suicide & Crisis Lifeline) if having thoughts of self-harm"
            ],
            requires_immediate_attention=True,
            suggested_treatment="Immediate treatment required: medication, intensive psychotherapy, and close monitoring. Consider hospitalization if safety concerns exist."
        )

    def get_treatment_urgency(self, score: int) -> str:
        """Get urgency level for treatment"""
        if score <= 4:
            return "No urgency - monitor and maintain wellness"
        elif score <= 9:
            return "Low urgency - consider scheduling within 2-4 weeks"
        elif score <= 14:
            return "Moderate urgency - schedule within 1-2 weeks"
        elif score <= 19:
            return "High urgency - seek help within 2-3 days"
        else:
            return "Immediate urgency - seek help today or tomorrow"

    def get_risk_level(self, score: int) -> str:
        """Get risk level description"""
        if score <= 4:
            return "Low risk"
        elif score <= 9:
            return "Mild risk"
        elif score <= 14:
            return "Moderate risk"
        elif score <= 19:
            return "High risk"
        else:
            return "Severe risk"

    def should_recommend_medication(self, score: int) -> bool:
        """Determine if medication should be recommended"""
        return score >= 10  # Moderate or higher

    def should_recommend_therapy(self, score: int) -> bool:
        """Determine if therapy should be recommended"""
        return score >= 5  # Mild or higher

    def needs_safety_planning(self, score: int) -> bool:
        """Determine if safety planning is needed"""
        return score >= 15  # Moderately severe or higher
