# app/services/multi_model_agent.py
import google.generativeai as genai
from openai import OpenAI
import anthropic
from typing import Dict, List, Optional, Tuple
import json
import os
from app.models.proactive_session import (
    ProactiveSession,
    ConversationPhase,
    PHQ8Topic
)


class MultiModelAgent:
    """Orchestrates responses from multiple AI models"""

    def __init__(self, gemini_key: str = None, openai_key: str = None, anthropic_key: str = None):
        # Initialize models with keys from env if not provided
        gemini_key = gemini_key or os.getenv('GEMINI_API_KEY')
        openai_key = openai_key or os.getenv('OPENAI_API_KEY')
        anthropic_key = anthropic_key or os.getenv('ANTHROPIC_API_KEY')

        # Initialize models (lazy-safe)
        self.gemini = None
        try:
            if gemini_key:
                genai.configure(api_key=gemini_key)
                # Prefer a stable public model name
                self.gemini = genai.GenerativeModel('gemini-1.5-flash')
        except Exception as e:
            print(f"Gemini init failed: {e}")

        try:
            self.openai_client = OpenAI(api_key=openai_key) if openai_key else None
        except Exception as e:
            print(f"OpenAI init failed: {e}")
            self.openai_client = None

        try:
            self.anthropic_client = anthropic.Anthropic(api_key=anthropic_key) if anthropic_key else None
        except Exception as e:
            print(f"Anthropic init failed: {e}")
            self.anthropic_client = None

        # Model priorities
        self.primary_model = "gemini"
        self.fallback_model = "finetuned"

        # Fine-tuned model ID (to be configured)
        self.finetuned_model_id = os.getenv('FINETUNED_MODEL_ID', 'ft:gpt-3.5-turbo:your-org:your-model:id')

    async def generate_proactive_response(
        self,
        session: ProactiveSession,
        user_message: str
    ) -> Dict:
        """
        Generate proactive conversational response

        Returns:
            {
                "response": str,
                "detected_symptoms": Dict,
                "next_topic_hint": str,
                "engagement_tactics": List[str]
            }
        """

        # Build context
        context = self._build_context(session)

        # Determine what to focus on
        next_topic = session.get_next_topic_to_explore()

        # Generate response from primary model (Gemini)
        try:
            gemini_response = await self._generate_from_gemini(
                user_message, context, session.phase, next_topic
            )

            # Enhance with fine-tuned model insights
            enhanced_response = await self._enhance_with_finetuned(
                gemini_response, user_message, context
            )

            return enhanced_response

        except Exception as e:
            print(f"Primary model failed: {e}")
            # Fallback to fine-tuned model
            return await self._generate_from_finetuned(
                user_message, context, session.phase, next_topic
            )

    async def _generate_from_gemini(
        self,
        user_message: str,
        context: str,
        phase: ConversationPhase,
        next_topic: Optional[PHQ8Topic]
    ) -> Dict:
        """Generate response using Gemini"""

        system_instructions = self._build_system_prompt(phase, next_topic)

        prompt = f"""{system_instructions}

Context: {context}

User just said: "{user_message}"

Your task:
1. Respond naturally and empathetically
2. {self._get_phase_instructions(phase)}
3. {f"Subtly explore: {next_topic.value}" if next_topic else "Continue natural conversation"}
4. Extract any depression symptoms mentioned (with frequency 0-3)
5. Maintain engaging, warm tone

Respond in JSON format:
{{
    "response": "your natural, conversational response",
    "detected_symptoms": {{"symptom": score}},
    "symptom_quotes": ["exact user quotes"],
    "next_topic_to_probe": "topic or null",
    "engagement_level": 0-1,
    "proactive_question": "natural question to continue conversation"
}}"""

        try:
            if not self.gemini:
                raise RuntimeError("Gemini model not available")
            response = self.gemini.generate_content(
                prompt,
                generation_config={
                    "temperature": 0.8,
                    "top_p": 0.95,
                    "max_output_tokens": 1024,
                }
            )

            # Parse response
            response_text = response.text

            # Extract JSON
            json_start = response_text.find('{')
            json_end = response_text.rfind('}') + 1
            json_str = response_text[json_start:json_end]

            return json.loads(json_str)

        except Exception as e:
            print(f"Gemini generation error: {e}")
            raise

    async def _enhance_with_finetuned(
        self,
        gemini_response: Dict,
        user_message: str,
        context: str
    ) -> Dict:
        """Enhance Gemini response with fine-tuned model insights"""

        # Use fine-tuned model to:
        # 1. Validate symptom extraction
        # 2. Improve empathy
        # 3. Add therapeutic framing

        prompt = f"""You are a CBT-trained counselor. Review this response:

Context: {context}
User: {user_message}
Proposed Response: {gemini_response['response']}

Tasks:
1. Validate detected symptoms: {gemini_response.get('detected_symptoms', {})}
2. Suggest empathy improvements
3. Add therapeutic reframing if needed

Return JSON:
{{
    "validated_symptoms": {{}},
    "empathy_enhancement": "suggestion or null",
    "therapeutic_insight": "insight or null",
    "improved_response": "enhanced response or null"
}}"""

        try:
            if not self.openai_client:
                raise RuntimeError("OpenAI client not available")
            completion = self.openai_client.chat.completions.create(
                model=self.finetuned_model_id,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=500
            )

            enhancement = json.loads(completion.choices[0].message.content)

            # Merge enhancements
            if enhancement.get('improved_response'):
                gemini_response['response'] = enhancement['improved_response']

            gemini_response['detected_symptoms'].update(
                enhancement.get('validated_symptoms', {})
            )

            return gemini_response

        except Exception as e:
            print(f"Enhancement failed: {e}")
            return gemini_response  # Return original if enhancement fails

    async def _generate_from_finetuned(
        self,
        user_message: str,
        context: str,
        phase: ConversationPhase,
        next_topic: Optional[PHQ8Topic]
    ) -> Dict:
        """
        Fallback: Generate response directly from fine-tuned model
        Used when Gemini fails or as alternative generation strategy
        """

        system_instructions = self._build_system_prompt(phase, next_topic)

        prompt = f"""{system_instructions}

Context: {context}

User: "{user_message}"

Generate a therapeutic response with:
1. Natural, empathetic reply
2. Symptom detection (0-3 scale)
3. Next conversation direction

Return JSON:
{{
    "response": "your response",
    "detected_symptoms": {{}},
    "symptom_quotes": [],
    "next_topic_to_probe": "topic or null",
    "engagement_level": 0-1,
    "proactive_question": "follow-up question"
}}"""

        try:
            if not self.openai_client:
                raise RuntimeError("OpenAI client not available")
            completion = self.openai_client.chat.completions.create(
                model=self.finetuned_model_id,
                messages=[
                    {"role": "system", "content": system_instructions},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.8,
                max_tokens=800,
                response_format={"type": "json_object"}
            )

            return json.loads(completion.choices[0].message.content)

        except Exception as e:
            print(f"Fine-tuned model fallback failed: {e}")
            # Ultimate fallback: basic response
            return {
                "response": "I hear you. Can you tell me more about how you've been feeling?",
                "detected_symptoms": {},
                "symptom_quotes": [],
                "next_topic_to_probe": next_topic.value if next_topic else None,
                "engagement_level": 0.5,
                "proactive_question": "What's been on your mind lately?"
            }

    def _build_system_prompt(self, phase: ConversationPhase, next_topic: Optional[PHQ8Topic]) -> str:
        """Build phase-specific system prompt"""

        base_prompt = """You are an empathetic, warm conversational AI counselor specializing in mental health support.

Your approach:
- Have natural, flowing conversations (not rigid Q&A)
- Build genuine rapport and trust
- Subtly explore mental health topics within natural conversation
- Never sound like you're conducting a clinical interview
- Match the user's energy and communication style
- Use active listening techniques
- Validate emotions genuinely"""

        phase_prompts = {
            ConversationPhase.RAPPORT_BUILDING: """
**Current Phase: Building Rapport**
- Focus on connecting and understanding the person
- Ask about their day, interests, what brought them here
- Be genuinely curious
- Create safe, judgment-free space
- Avoid direct mental health questions yet""",

            ConversationPhase.GENTLE_EXPLORATION: """
**Current Phase: Gentle Exploration**
- Naturally transition to how they've been feeling
- Ask about their experiences in casual way
- Listen for mentions of: sleep, energy, mood, interests, appetite
- Reflect and validate what they share
- Don't rush - let conversation flow""",

            ConversationPhase.DEEPER_INQUIRY: """
**Current Phase: Deeper Inquiry**
- Explore specific concerns they've mentioned
- Ask about frequency and duration naturally
- Probe gently: "How long has that been going on?"
- Normalize their experiences
- Maintain empathy while gathering details"""
        }

        topic_guidance = ""
        if next_topic:
            topic_map = {
                PHQ8Topic.INTEREST_PLEASURE: "their hobbies, activities they enjoy, what they do for fun",
                PHQ8Topic.MOOD: "how they've been feeling lately, their general outlook",
                PHQ8Topic.SLEEP: "how they're sleeping, their sleep quality",
                PHQ8Topic.ENERGY: "their energy levels throughout the day",
                PHQ8Topic.APPETITE: "their eating habits, appetite",
                PHQ8Topic.SELF_WORTH: "how they see themselves, their self-perception",
                PHQ8Topic.CONCENTRATION: "their ability to focus on tasks, books, shows",
                PHQ8Topic.PSYCHOMOTOR: "how they feel physically, their movements"
            }
            topic_guidance = f"\n**Subtly explore: {topic_map.get(next_topic, next_topic.value)}**"

        return base_prompt + phase_prompts.get(phase, "") + topic_guidance

    def _get_phase_instructions(self, phase: ConversationPhase) -> str:
        """Get specific instructions for current phase"""
        return {
            ConversationPhase.RAPPORT_BUILDING: "Focus on connecting and understanding",
            ConversationPhase.GENTLE_EXPLORATION: "Gently transition to well-being topics",
            ConversationPhase.DEEPER_INQUIRY: "Ask follow-up questions about frequency/duration"
        }.get(phase, "Continue conversation naturally")

    def _build_context(self, session: ProactiveSession) -> str:
        """Build conversation context"""
        recent_messages = session.messages[-6:]  # Last 3 exchanges
        context_lines = [
            f"{msg['role'].title()}: {msg['content']}"
            for msg in recent_messages
        ]

        context = "\n".join(context_lines)

        # Add meta context
        meta = f"""
Phase: {session.phase.value}
Topics covered: {len(session.topics_covered)}/8
Engagement: {session.user_engagement_score:.2f}
"""

        return context + "\n\n" + meta
