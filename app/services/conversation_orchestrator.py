# app/services/conversation_orchestrator.py
"""
Conversation Orchestrator - Integrates all proactive conversation components

This is the main service that coordinates:
- Multi-model response generation (Gemini + fine-tuned)
- Symptom detection (semantic analysis)
- Proactive question injection (natural PHQ-8 exploration)
- Phase transitions (rapport → exploration → inquiry)
- Crisis detection and response
"""
import asyncio
from typing import Dict, Optional, Tuple
from datetime import datetime

from app.models.proactive_session import (
    ProactiveSession,
    ConversationPhase,
    PHQ8Topic,
    TopicCoverage
)
from app.services.multi_model_agent import MultiModelAgent
from app.services.symptom_detector import DepressionSignalDetector
from app.services.proactive_injector import ProactiveQuestionInjector


class ConversationOrchestrator:
    """
    Main orchestrator for proactive mental health conversations

    Coordinates all components to create natural, therapeutic conversations
    that subtly assess PHQ-8 symptoms
    """

    def __init__(
        self,
        gemini_key: str = None,
        openai_key: str = None,
        anthropic_key: str = None
    ):
        # Initialize all components
        self.agent = MultiModelAgent(gemini_key, openai_key, anthropic_key)
        self.detector = DepressionSignalDetector()
        self.injector = ProactiveQuestionInjector()

        # Configuration
        self.crisis_threshold = 0.5
        self.enable_proactive_injection = True

    async def process_message(
        self,
        session: ProactiveSession,
        user_message: str
    ) -> Dict:
        """
        Process user message and generate response

        This is the main entry point that coordinates all components

        Returns:
            {
                "response": str,  # Final response to user
                "detected_symptoms": Dict,  # Symptoms found
                "crisis_detected": bool,  # Crisis flag
                "phase_transition": bool,  # Did phase change
                "coverage_percentage": float,  # PHQ-8 coverage
                "preliminary_score": Optional[int]  # Preliminary PHQ-8 score
            }
        """

        # Step 1: Check for crisis indicators FIRST
        is_crisis, crisis_indicators, urgency = self.detector.detect_crisis_indicators(
            user_message
        )

        if is_crisis and urgency >= self.crisis_threshold:
            # Handle crisis immediately
            return await self._handle_crisis(session, user_message, crisis_indicators, urgency)

        # Step 2: Detect symptoms in user message
        detected_symptoms = await self.detector.analyze_message(
            user_message,
            context=[msg["content"] for msg in session.messages[-3:]]
        )

        # Step 3: Update session with detected symptoms
        self._update_session_symptoms(session, detected_symptoms)

        # Step 4: Add user message to session
        session.add_message("user", user_message, {
            "detected_symptoms": detected_symptoms,
            "is_crisis": is_crisis
        })

        # Step 5: Generate base response from multi-model agent
        agent_response = await self.agent.generate_proactive_response(
            session,
            user_message
        )

        base_response = agent_response["response"]

        # Step 6: Update engagement metrics
        session.user_engagement_score = agent_response.get("engagement_level", 0.5)

        # Step 7: Inject proactive question if appropriate
        final_response = base_response

        if self.enable_proactive_injection and self.injector.should_inject_question(session, user_message):
            # Extract context for natural transitions
            context = self.injector.extract_context_for_transition(
                user_message,
                detected_symptoms
            )

            final_response = self.injector.generate_proactive_question(
                session,
                base_response,
                context
            )

        # Step 8: Add AI response to session
        session.add_message("assistant", final_response, {
            "base_response": base_response,
            "had_proactive_question": final_response != base_response,
            "detected_symptoms": detected_symptoms
        })

        # Step 9: Check for phase transition
        phase_changed = False
        old_phase = session.phase

        if session.should_transition_phase():
            phase_changed = self._transition_phase(session)

        # Step 10: Calculate preliminary score if enough coverage
        preliminary_score = None
        if session.get_coverage_percentage() >= 80:
            preliminary_score, confidence = self.detector.calculate_preliminary_score(
                {topic: (coverage.score_extracted, coverage.confidence, coverage.quotes)
                 for topic, coverage in session.topics_covered.items()
                 if coverage.score_extracted is not None}
            )
            session.preliminary_score = preliminary_score

        # Return comprehensive response
        return {
            "response": final_response,
            "detected_symptoms": detected_symptoms,
            "crisis_detected": is_crisis,
            "crisis_urgency": urgency if is_crisis else 0.0,
            "phase_transition": phase_changed,
            "old_phase": old_phase.value if phase_changed else None,
            "new_phase": session.phase.value,
            "coverage_percentage": session.get_coverage_percentage(),
            "preliminary_score": preliminary_score,
            "engagement_score": session.user_engagement_score,
            "turn_count": session.turn_count
        }

    async def _handle_crisis(
        self,
        session: ProactiveSession,
        user_message: str,
        crisis_indicators: list,
        urgency: float
    ) -> Dict:
        """
        Handle crisis situation with immediate support
        """

        # Mark session as crisis mode
        session.phase = ConversationPhase.CRISIS_MODE
        session.crisis_indicators.extend(crisis_indicators)

        # Add message to session
        session.add_message("user", user_message, {
            "is_crisis": True,
            "crisis_indicators": crisis_indicators,
            "urgency": urgency
        })

        # Generate empathetic crisis response
        crisis_response = self._generate_crisis_response(urgency)

        session.add_message("assistant", crisis_response, {
            "is_crisis_response": True
        })

        return {
            "response": crisis_response,
            "detected_symptoms": {},
            "crisis_detected": True,
            "crisis_urgency": urgency,
            "phase_transition": True,
            "old_phase": ConversationPhase.GENTLE_EXPLORATION.value,
            "new_phase": ConversationPhase.CRISIS_MODE.value,
            "coverage_percentage": session.get_coverage_percentage(),
            "preliminary_score": None,
            "engagement_score": 1.0,  # Max engagement for crisis
            "turn_count": session.turn_count
        }

    def _generate_crisis_response(self, urgency: float) -> str:
        """Generate appropriate crisis response"""

        if urgency >= 0.8:
            # High urgency - immediate resources
            return """I'm really concerned about what you've shared. Your safety is the most important thing right now.

Please reach out for immediate help:
• National Suicide Prevention Lifeline: 988 (call or text)
• Crisis Text Line: Text HOME to 741741
• Emergency Services: 911

You don't have to face this alone. These people are trained to help and available 24/7.

I'm here to listen, but I want to make sure you get the immediate support you need. Can you reach out to one of these resources right now?"""

        else:
            # Moderate urgency - supportive with resources
            return """I hear how much pain you're in, and I'm glad you shared this with me. These feelings can be overwhelming, but they can also get better with the right support.

If you're having thoughts of harming yourself, please consider:
• National Suicide Prevention Lifeline: 988
• Crisis Text Line: Text HOME to 741741

Would you be open to talking with someone who specializes in these situations? I care about your wellbeing and want to make sure you get the support you deserve.

Can you tell me - are you safe right now?"""

    def _update_session_symptoms(
        self,
        session: ProactiveSession,
        detected_symptoms: Dict[PHQ8Topic, Tuple[int, float, list]]
    ):
        """Update session with newly detected symptoms"""

        for topic, (severity, confidence, quotes) in detected_symptoms.items():
            # Update or create topic coverage
            if topic not in session.topics_covered:
                session.topics_covered[topic] = TopicCoverage(topic=topic)

            coverage = session.topics_covered[topic]

            # Update with higher confidence detection
            if coverage.confidence < confidence:
                coverage.score_extracted = severity
                coverage.confidence = confidence
                coverage.conversation_turn = session.turn_count
                coverage.mentioned_by_user = True

            # Always add quotes
            coverage.quotes.extend(quotes)

            # Update session-level symptom tracking
            symptom_key = f"{topic.value}_{severity}"
            session.detected_symptoms[symptom_key] = severity

    def _transition_phase(self, session: ProactiveSession) -> bool:
        """Transition to next conversation phase"""

        transitions = {
            ConversationPhase.RAPPORT_BUILDING: ConversationPhase.GENTLE_EXPLORATION,
            ConversationPhase.GENTLE_EXPLORATION: ConversationPhase.DEEPER_INQUIRY,
            ConversationPhase.DEEPER_INQUIRY: ConversationPhase.ASSESSMENT_COMPLETE
        }

        new_phase = transitions.get(session.phase)

        if new_phase:
            session.phase = new_phase
            return True

        return False

    def get_assessment_summary(self, session: ProactiveSession) -> Dict:
        """
        Get comprehensive assessment summary

        Call this when conversation is complete
        """

        # Calculate final PHQ-8 score
        detected_symptoms = {
            topic: (coverage.score_extracted, coverage.confidence, coverage.quotes)
            for topic, coverage in session.topics_covered.items()
            if coverage.score_extracted is not None
        }

        final_score, confidence = self.detector.calculate_preliminary_score(detected_symptoms)
        interpretation = self.detector.get_phq8_interpretation(final_score)

        # Identify missing topics
        all_topics = set(PHQ8Topic)
        covered_topics = set(session.topics_covered.keys())
        missing_topics = all_topics - covered_topics

        return {
            "session_id": session.session_id,
            "user_id": session.user_id,
            "phq8_score": final_score,
            "score_confidence": confidence,
            "severity": interpretation["severity"],
            "recommendation": interpretation["recommendation"],
            "topics_covered": len(covered_topics),
            "topics_total": len(all_topics),
            "coverage_percentage": session.get_coverage_percentage(),
            "missing_topics": [t.value for t in missing_topics],
            "detected_symptoms": {
                topic.value: {
                    "severity": coverage.score_extracted,
                    "confidence": coverage.confidence,
                    "quotes": coverage.quotes
                }
                for topic, coverage in session.topics_covered.items()
                if coverage.score_extracted is not None
            },
            "conversation_turns": session.turn_count,
            "engagement_score": session.user_engagement_score,
            "crisis_indicators": session.crisis_indicators,
            "started_at": session.started_at.isoformat(),
            "completed_at": session.last_activity.isoformat()
        }


# Convenience function for creating new sessions
def create_new_session(user_id: str, session_id: str = None) -> ProactiveSession:
    """Create a new proactive session"""
    import uuid

    if not session_id:
        session_id = f"session-{uuid.uuid4().hex[:8]}"

    return ProactiveSession(
        session_id=session_id,
        user_id=user_id,
        phase=ConversationPhase.RAPPORT_BUILDING,
        started_at=datetime.now(),
        last_activity=datetime.now()
    )
