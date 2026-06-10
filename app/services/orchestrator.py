# app/services/orchestrator.py
"""
Main Orchestrator - The Brain

Coordinates all components to create seamless proactive mental health conversations
"""
from typing import Dict, Optional, Tuple, List
import uuid
import random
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
from app.services.severity_analyzer import DepressionSeverityAnalyzer
from app.config.settings import settings


class ProactiveOrchestrator:
    """
    Main orchestrator for proactive conversational assessment
    Coordinates all components to create seamless experience
    """

    def __init__(self):
        # Initialize all services
        self.ai_agent = MultiModelAgent(
            gemini_key=settings.gemini_api_key,
            openai_key=settings.openai_api_key,
            anthropic_key=settings.anthropic_api_key
        )

        self.symptom_detector = DepressionSignalDetector()
        self.question_injector = ProactiveQuestionInjector()
        self.severity_analyzer = DepressionSeverityAnalyzer()

        # Session storage (in production: use Redis/Database)
        self.sessions: Dict[str, ProactiveSession] = {}

    async def start_conversation(self, user_id: str) -> Dict:
        """
        Initialize a new proactive conversation

        Returns:
            {
                "session_id": str,
                "message": str,
                "phase": str
            }
        """

        session_id = str(uuid.uuid4())

        # Create new session
        session = ProactiveSession(
            session_id=session_id,
            user_id=user_id,
            phase=ConversationPhase.RAPPORT_BUILDING,
            topics_covered={},
            messages=[],
            turn_count=0,
            started_at=datetime.now(),
            last_activity=datetime.now()
        )

        # Generate warm opening
        opening_variants = [
            "Hi there! I'm here to chat and support you. How are you doing today?",
            "Hello! Thanks for reaching out. I'd love to hear how you've been doing.",
            "Hey! I'm glad you're here. What's been going on with you lately?",
            "Hi! How are you feeling today? I'm here to listen and help however I can.",
        ]

        opening = random.choice(opening_variants)

        session.add_message("assistant", opening)

        self.sessions[session_id] = session

        return {
            "session_id": session_id,
            "message": opening,
            "phase": session.phase.value,
            "session_started": True
        }

    async def process_message(
        self,
        session_id: str,
        user_message: str
    ) -> Dict:
        """
        Main processing pipeline for user messages

        Pipeline:
        1. Retrieve session
        2. Detect symptoms in user message
        3. Update topic coverage
        4. Generate AI response
        5. Inject proactive question if needed
        6. Update session state
        7. Check for phase transition
        8. Check for crisis
        9. Return response
        """

        session = self.sessions.get(session_id)
        if not session:
            return {"error": "Session not found", "session_id": session_id}

        # Add user message to history
        session.add_message("user", user_message)

        # === STEP 1: Detect symptoms ===
        detected_symptoms = await self.symptom_detector.analyze_message(
            user_message,
            context=[msg["content"] for msg in session.messages[-4:]]
        )

        # === STEP 2: Update topic coverage ===
        self._update_topic_coverage(session, detected_symptoms, user_message)

        # === STEP 3: Check for crisis ===
        is_crisis, crisis_indicators, urgency = self.symptom_detector.detect_crisis_indicators(user_message)

        if is_crisis and urgency >= settings.crisis_urgency_threshold:
            return await self._handle_crisis(session, crisis_indicators)

        # === STEP 4: Generate AI response ===
        ai_response = await self.ai_agent.generate_proactive_response(
            session,
            user_message
        )

        base_response = ai_response["response"]

        # === STEP 5: Inject proactive question if appropriate ===
        should_inject = (
            settings.enable_proactive_injection and
            self.question_injector.should_inject_question(session, user_message)
        )

        if should_inject:
            context = self.question_injector.extract_context_for_transition(
                user_message,
                detected_symptoms
            )

            final_response = self.question_injector.generate_proactive_question(
                session,
                base_response,
                context
            )
        else:
            final_response = base_response

        # === STEP 6: Update engagement metrics ===
        self._update_engagement(session, user_message, ai_response)

        # === STEP 7: Add response to history ===
        session.add_message("assistant", final_response, metadata={
            "symptoms_detected": len(detected_symptoms),
            "proactive_injection": should_inject,
            "phase": session.phase.value
        })

        # === STEP 8: Check phase transition ===
        if session.should_transition_phase():
            session.phase = self._get_next_phase(session.phase)

        # === STEP 9: Calculate preliminary assessment ===
        preliminary_score = None
        confidence = 0.0

        if session.get_coverage_percentage() >= settings.min_coverage_for_scoring:
            preliminary_score, confidence = self._calculate_preliminary_score(session)

        # === STEP 10: Check if assessment is complete ===
        assessment_complete = session.get_coverage_percentage() >= settings.assessment_complete_threshold

        if assessment_complete and session.phase != ConversationPhase.ASSESSMENT_COMPLETE:
            return await self._complete_assessment(session)

        # === Return response ===
        return {
            "session_id": session_id,
            "message": final_response,
            "phase": session.phase.value,
            "progress": {
                "topics_covered": f"{len(session.topics_covered)}/8",
                "percentage": session.get_coverage_percentage(),
                "turn_count": session.turn_count
            },
            "preliminary_assessment": {
                "score": preliminary_score,
                "confidence": confidence
            } if preliminary_score else None,
            "detected_symptoms": [topic.value for topic in detected_symptoms.keys()] if detected_symptoms else [],
            "engagement_level": session.user_engagement_score
        }

    def _update_topic_coverage(
        self,
        session: ProactiveSession,
        detected_symptoms: Dict,
        user_message: str
    ):
        """Update which topics have been covered"""

        for topic, (score, confidence, quotes) in detected_symptoms.items():
            if topic not in session.topics_covered:
                session.topics_covered[topic] = TopicCoverage(
                    topic=topic,
                    mentioned_by_user=True,
                    score_extracted=score,
                    confidence=confidence,
                    conversation_turn=session.turn_count,
                    quotes=quotes
                )
            else:
                # Update existing coverage
                existing = session.topics_covered[topic]

                # Take higher confidence score
                if confidence > existing.confidence:
                    existing.score_extracted = score
                    existing.confidence = confidence
                    existing.quotes.extend(quotes)
                    existing.mentioned_by_user = True

    def _update_engagement(
        self,
        session: ProactiveSession,
        user_message: str,
        ai_response: Dict
    ):
        """Update user engagement metrics"""

        # Message length indicates engagement
        msg_length = len(user_message.split())

        if msg_length > 30:
            engagement_delta = 0.1
        elif msg_length > 10:
            engagement_delta = 0.05
        elif msg_length < 5:
            engagement_delta = -0.05
        else:
            engagement_delta = 0.0

        # Adjust based on AI assessment
        if ai_response.get("engagement_level"):
            ai_engagement = ai_response["engagement_level"]
            engagement_delta = (engagement_delta + (ai_engagement - 0.5)) / 2

        # Update with decay
        session.user_engagement_score = min(1.0, max(0.0,
            session.user_engagement_score * 0.9 + engagement_delta
        ))

    async def _handle_crisis(
        self,
        session: ProactiveSession,
        crisis_indicators: List[str]
    ) -> Dict:
        """Handle crisis situation"""

        session.phase = ConversationPhase.CRISIS_MODE
        session.crisis_indicators.extend(crisis_indicators)

        crisis_response = """I'm really concerned about what you've shared with me. Your safety is the most important thing right now.

If you're having thoughts of hurting yourself, please reach out for immediate help:

🆘 **Call 988** - Suicide & Crisis Lifeline (24/7)
💬 **Text "HELLO" to 741741** - Crisis Text Line
🏥 **Go to your nearest emergency room**
🚨 **Call 911** if you're in immediate danger

I care about your wellbeing, and I want to make sure you get the support you need right now. Are you in a safe place? Is there someone you trust who you can reach out to?"""

        session.add_message("assistant", crisis_response, metadata={
            "crisis_response": True,
            "indicators": crisis_indicators
        })

        return {
            "session_id": session.session_id,
            "message": crisis_response,
            "crisis_detected": True,
            "emergency_resources": {
                "suicide_lifeline": "988",
                "crisis_text": "741741",
                "emergency": "911"
            },
            "phase": "crisis_mode"
        }

    def _get_next_phase(self, current_phase: ConversationPhase) -> ConversationPhase:
        """Determine next conversation phase"""

        phase_progression = {
            ConversationPhase.RAPPORT_BUILDING: ConversationPhase.GENTLE_EXPLORATION,
            ConversationPhase.GENTLE_EXPLORATION: ConversationPhase.DEEPER_INQUIRY,
            ConversationPhase.DEEPER_INQUIRY: ConversationPhase.ASSESSMENT_COMPLETE
        }

        return phase_progression.get(current_phase, current_phase)

    def _calculate_preliminary_score(self, session: ProactiveSession) -> Tuple[int, float]:
        """Calculate preliminary PHQ-8 score from detected symptoms"""

        total_score = 0
        total_confidence = 0
        count = 0

        for topic, coverage in session.topics_covered.items():
            if coverage.score_extracted is not None and coverage.confidence > 0.3:
                total_score += coverage.score_extracted
                total_confidence += coverage.confidence
                count += 1

        avg_confidence = total_confidence / count if count > 0 else 0.0

        return total_score, avg_confidence

    async def _complete_assessment(self, session: ProactiveSession) -> Dict:
        """Complete the assessment and provide results"""

        session.phase = ConversationPhase.ASSESSMENT_COMPLETE

        # Calculate final score
        final_score, confidence = self._calculate_preliminary_score(session)

        # Get severity analysis
        severity_analysis = self.severity_analyzer.calculate_severity(final_score)

        session.preliminary_score = final_score

        # Generate empathetic closing
        closing_message = await self._generate_closing_message(
            session,
            final_score,
            severity_analysis
        )

        session.add_message("assistant", closing_message, metadata={
            "assessment_complete": True,
            "final_score": final_score,
            "severity": severity_analysis.severity_level.value
        })

        return {
            "session_id": session.session_id,
            "message": closing_message,
            "assessment_complete": True,
            "results": {
                "total_score": final_score,
                "confidence": confidence,
                "severity_level": severity_analysis.severity_level.value,
                "interpretation": severity_analysis.interpretation,
                "recommendations": severity_analysis.recommendations,
                "topics_covered": [topic.value for topic in session.topics_covered.keys()],
                "coverage_percentage": session.get_coverage_percentage()
            },
            "phase": "assessment_complete"
        }

    async def _generate_closing_message(
        self,
        session: ProactiveSession,
        score: int,
        severity_analysis
    ) -> str:
        """Generate empathetic closing message"""

        closing_templates = {
            "none_minimal": """Thank you so much for opening up and sharing with me today. Based on our conversation, it seems like you're managing things pretty well overall, which is great to see.

{interpretation}

Keep taking care of yourself and maintaining those healthy habits. If things ever change or you need someone to talk to, I'm here.

Is there anything else you'd like to discuss or any questions you have?""",

            "mild": """I really appreciate you being so honest with me today. From what you've shared, it sounds like you're experiencing some mild challenges that are worth paying attention to.

{interpretation}

Here are some things that might help:
{recommendations}

Remember, reaching out for support - whether to friends, family, or a professional - is a sign of strength, not weakness. How are you feeling about everything we've discussed?""",

            "moderate": """Thank you for trusting me with what you're going through. I can hear that things have been really difficult lately, and I want you to know that what you're experiencing is valid.

{interpretation}

I think it would be really beneficial for you to connect with a mental health professional who can provide more personalized support. Some things that might help in the meantime:
{recommendations}

You don't have to go through this alone. Would you like help finding resources or someone to talk to?""",

            "moderately_severe": """I'm really glad you reached out and shared all of this with me. What you're experiencing sounds incredibly hard, and I'm concerned about how much you're struggling right now.

{interpretation}

I strongly encourage you to speak with a mental health professional soon - like within the next few days if possible. Here's what I recommend:
{recommendations}

Your wellbeing matters so much. Can we talk about next steps to get you some support?""",

            "severe": """Thank you for being so brave in sharing all of this with me. I'm genuinely concerned about what you're going through, and I want you to know that you deserve support and care.

{interpretation}

I really need you to hear this: Please reach out to a mental health professional as soon as possible - ideally today or tomorrow. What you're experiencing needs professional attention, and there are people who can help.

{recommendations}

You are not alone in this, even though it might feel that way. Can I help you find someone to talk to or make a plan for getting help?"""
        }

        severity_key = severity_analysis.severity_level.value
        template = closing_templates.get(severity_key, closing_templates["mild"])

        # Format recommendations as bullet points
        recommendations_text = "\n".join([f"• {rec}" for rec in severity_analysis.recommendations[:4]])

        closing = template.format(
            interpretation=severity_analysis.interpretation,
            recommendations=recommendations_text
        )

        return closing

    def get_session_status(self, session_id: str) -> Optional[Dict]:
        """Get current session status"""

        session = self.sessions.get(session_id)
        if not session:
            return None

        return {
            "session_id": session_id,
            "user_id": session.user_id,
            "phase": session.phase.value,
            "progress": {
                "topics_covered": [topic.value for topic in session.topics_covered.keys()],
                "percentage": session.get_coverage_percentage(),
                "turn_count": session.turn_count
            },
            "engagement_score": session.user_engagement_score,
            "preliminary_score": session.preliminary_score,
            "duration_minutes": (datetime.now() - session.started_at).seconds / 60,
            "crisis_detected": len(session.crisis_indicators) > 0
        }

    def get_all_sessions(self) -> List[Dict]:
        """Get all active sessions (for admin/monitoring)"""
        return [
            self.get_session_status(session_id)
            for session_id in self.sessions.keys()
        ]

    def end_session(self, session_id: str) -> bool:
        """End and remove a session"""
        if session_id in self.sessions:
            del self.sessions[session_id]
            return True
        return False
