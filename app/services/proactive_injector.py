# app/services/proactive_injector.py
from typing import Dict, List, Optional, Tuple
import random
from app.models.proactive_session import ProactiveSession, PHQ8Topic, ConversationPhase


class ProactiveQuestionInjector:
    """
    Intelligently injects PHQ-8 exploration into natural conversation
    Makes questions feel organic, not forced
    """

    def __init__(self):
        self.transition_templates = self._build_transition_templates()
        self.topic_questions = self._build_topic_questions()

    def _build_transition_templates(self) -> Dict[ConversationPhase, List[str]]:
        """Build natural transition phrases for each phase"""
        return {
            ConversationPhase.RAPPORT_BUILDING: [
                "I'm curious, {question}",
                "If you don't mind me asking, {question}",
                "I'd love to hear more about {question}",
                "Can I ask you about {question}?"
            ],

            ConversationPhase.GENTLE_EXPLORATION: [
                "You mentioned {context}. {question}",
                "That makes me wonder, {question}",
                "I'm noticing {observation}. {question}",
                "Speaking of {context}, {question}"
            ],

            ConversationPhase.DEEPER_INQUIRY: [
                "Can you tell me more about {question}",
                "How long have you been experiencing {question}",
                "When you say {quote}, {question}",
                "I want to understand better - {question}"
            ]
        }

    def _build_topic_questions(self) -> Dict[PHQ8Topic, Dict[ConversationPhase, List[str]]]:
        """Build phase-appropriate questions for each PHQ-8 topic"""
        return {
            PHQ8Topic.INTEREST_PLEASURE: {
                ConversationPhase.RAPPORT_BUILDING: [
                    "what do you like to do for fun?",
                    "what are some things you enjoy?",
                    "do you have any hobbies?",
                    "what activities bring you joy?"
                ],
                ConversationPhase.GENTLE_EXPLORATION: [
                    "how have you been feeling about the things you usually enjoy?",
                    "are you still finding pleasure in your hobbies?",
                    "have you been doing the activities you normally love?",
                    "what's your interest level been like lately?"
                ],
                ConversationPhase.DEEPER_INQUIRY: [
                    "how often would you say you've felt interested in your hobbies over the past couple weeks?",
                    "has this change in interest been happening every day, or just sometimes?",
                    "when did you first notice you weren't enjoying things as much?"
                ]
            },

            PHQ8Topic.MOOD: {
                ConversationPhase.RAPPORT_BUILDING: [
                    "how have you been doing overall?",
                    "how's life treating you?",
                    "what's been on your mind lately?",
                    "how are things going for you?"
                ],
                ConversationPhase.GENTLE_EXPLORATION: [
                    "how would you describe your mood recently?",
                    "have you been feeling down at all?",
                    "what's your emotional state been like?",
                    "how are you feeling day to day?"
                ],
                ConversationPhase.DEEPER_INQUIRY: [
                    "how many days over the past two weeks would you say you've felt down?",
                    "are these feelings happening most days, or just occasionally?",
                    "when you feel down, how intense is it?"
                ]
            },

            PHQ8Topic.SLEEP: {
                ConversationPhase.RAPPORT_BUILDING: [
                    "how are you sleeping these days?",
                    "are you getting enough rest?",
                    "how's your sleep quality?",
                    "do you sleep well?"
                ],
                ConversationPhase.GENTLE_EXPLORATION: [
                    "have you noticed any changes in your sleep patterns?",
                    "is falling asleep or staying asleep difficult for you?",
                    "are you sleeping more or less than usual?",
                    "how would you describe your sleep lately?"
                ],
                ConversationPhase.DEEPER_INQUIRY: [
                    "how many nights a week would you say you have trouble sleeping?",
                    "is this happening every night, or just some nights?",
                    "how long has your sleep been disrupted?"
                ]
            },

            PHQ8Topic.ENERGY: {
                ConversationPhase.RAPPORT_BUILDING: [
                    "how are your energy levels?",
                    "do you feel energized or tired lately?",
                    "how's your energy throughout the day?",
                    "are you feeling rested?"
                ],
                ConversationPhase.GENTLE_EXPLORATION: [
                    "have you been feeling more tired than usual?",
                    "how's your energy compared to normal?",
                    "do you find yourself feeling drained?",
                    "is fatigue something you're experiencing?"
                ],
                ConversationPhase.DEEPER_INQUIRY: [
                    "how often would you say you feel tired or low energy?",
                    "is the fatigue there most days?",
                    "when during the day do you feel most tired?"
                ]
            },

            PHQ8Topic.APPETITE: {
                ConversationPhase.RAPPORT_BUILDING: [
                    "how's your appetite been?",
                    "are you eating well?",
                    "how's your relationship with food?",
                    "do you enjoy meals?"
                ],
                ConversationPhase.GENTLE_EXPLORATION: [
                    "have you noticed any changes in your eating habits?",
                    "is your appetite different than usual?",
                    "are you eating more or less?",
                    "how do you feel about food lately?"
                ],
                ConversationPhase.DEEPER_INQUIRY: [
                    "how many days a week would you say your appetite is off?",
                    "is this happening regularly or just sometimes?",
                    "have you noticed any weight changes?"
                ]
            },

            PHQ8Topic.SELF_WORTH: {
                ConversationPhase.RAPPORT_BUILDING: [
                    "how do you feel about yourself these days?",
                    "how's your confidence?",
                    "what's your self-perception like?",
                    "how do you see yourself?"
                ],
                ConversationPhase.GENTLE_EXPLORATION: [
                    "have you been feeling good about yourself?",
                    "do you ever feel like you've let yourself down?",
                    "how's your self-esteem lately?",
                    "are you being hard on yourself?"
                ],
                ConversationPhase.DEEPER_INQUIRY: [
                    "how often do these negative thoughts about yourself come up?",
                    "is this something you're experiencing daily?",
                    "when did these feelings start?"
                ]
            },

            PHQ8Topic.CONCENTRATION: {
                ConversationPhase.RAPPORT_BUILDING: [
                    "how's your focus these days?",
                    "can you concentrate well?",
                    "how's your attention span?",
                    "do you find it easy to focus?"
                ],
                ConversationPhase.GENTLE_EXPLORATION: [
                    "have you had trouble concentrating?",
                    "is it hard to focus on things like reading or TV?",
                    "does your mind wander a lot?",
                    "how's your ability to stay focused?"
                ],
                ConversationPhase.DEEPER_INQUIRY: [
                    "how many days a week do you struggle with concentration?",
                    "is this affecting your work or daily activities?",
                    "when is the concentration difficulty worst?"
                ]
            },

            PHQ8Topic.PSYCHOMOTOR: {
                ConversationPhase.RAPPORT_BUILDING: [
                    "how do you feel physically?",
                    "do you feel restless or slowed down?",
                    "how's your physical energy?",
                    "do you feel fidgety or sluggish?"
                ],
                ConversationPhase.GENTLE_EXPLORATION: [
                    "have you noticed feeling slowed down or restless?",
                    "are you moving differently than usual?",
                    "do you feel agitated or sluggish?",
                    "has anyone mentioned you seem different physically?"
                ],
                ConversationPhase.DEEPER_INQUIRY: [
                    "how often would you say you feel this way?",
                    "is this noticeable to others?",
                    "when did you first notice these changes?"
                ]
            }
        }

    def should_inject_question(
        self,
        session: ProactiveSession,
        user_message: str
    ) -> bool:
        """
        Determine if we should proactively inject a question

        Strategy:
        - Don't inject too frequently (feels interrogative)
        - Inject when user gives short responses (re-engage)
        - Inject when topic coverage is low
        - Inject based on phase requirements
        """

        # Don't inject if user just shared a lot
        if len(user_message.split()) > 50:
            return False

        # Inject more in early rapport phase
        if session.phase == ConversationPhase.RAPPORT_BUILDING:
            return session.turn_count <= 2 or random.random() < 0.6

        # Inject strategically in exploration phase
        if session.phase == ConversationPhase.GENTLE_EXPLORATION:
            # Inject if not making progress
            if session.get_coverage_percentage() < 30:
                return random.random() < 0.7
            return random.random() < 0.5

        # Inject frequently in deeper inquiry
        if session.phase == ConversationPhase.DEEPER_INQUIRY:
            return random.random() < 0.8

        return False

    def generate_proactive_question(
        self,
        session: ProactiveSession,
        base_response: str,
        context: Dict = None
    ) -> str:
        """
        Generate a proactive question to inject into conversation

        Args:
            session: Current session
            base_response: The AI's base response
            context: Additional context (user quotes, topics mentioned, etc.)

        Returns:
            Enhanced response with natural question
        """

        next_topic = session.get_next_topic_to_explore()

        if not next_topic:
            # All topics covered - just return base response
            return base_response

        # Get phase-appropriate questions
        phase_questions = self.topic_questions[next_topic].get(
            session.phase,
            self.topic_questions[next_topic][ConversationPhase.GENTLE_EXPLORATION]
        )

        # Select a question
        question = random.choice(phase_questions)

        # Build natural transition
        transition = self._build_transition(session, context, question)

        # Combine base response with proactive question
        enhanced_response = f"{base_response}\n\n{transition}"

        return enhanced_response

    def _build_transition(
        self,
        session: ProactiveSession,
        context: Optional[Dict],
        question: str
    ) -> str:
        """Build natural transition to question"""

        phase = session.phase
        templates = self.transition_templates.get(phase, [])

        if not templates:
            return question

        template = random.choice(templates)

        # Fill in context if available
        if context and "{context}" in template:
            user_context = context.get("topic_mentioned", "that")
            template = template.replace("{context}", user_context)

        if context and "{observation}" in template:
            observation = context.get("observation", "something interesting")
            template = template.replace("{observation}", observation)

        if context and "{quote}" in template:
            quote = context.get("user_quote", "that")
            template = template.replace("{quote}", f'"{quote}"')

        # Insert question
        return template.replace("{question}", question)

    def extract_context_for_transition(
        self,
        user_message: str,
        detected_symptoms: Dict
    ) -> Dict:
        """Extract context elements for natural transitions"""

        context = {}

        # Extract topic mentions
        topic_keywords = {
            "sleep": ["sleep", "rest", "bed", "tired", "wake"],
            "mood": ["feel", "mood", "sad", "down", "happy"],
            "energy": ["energy", "tired", "exhausted", "drain"],
            "appetite": ["eat", "food", "appetite", "hungry"]
        }

        for topic, keywords in topic_keywords.items():
            if any(kw in user_message.lower() for kw in keywords):
                context["topic_mentioned"] = topic
                break

        # Extract interesting observation
        if detected_symptoms:
            context["observation"] = "you've mentioned some challenges"

        # Extract quote for reflection
        sentences = user_message.split('.')
        if sentences and len(sentences[0].split()) > 3:
            context["user_quote"] = sentences[0].strip()[:50]

        return context

    def get_topic_specific_followups(
        self,
        topic: PHQ8Topic,
        severity: int
    ) -> List[str]:
        """
        Get severity-appropriate follow-up questions for a topic

        Useful for deeper exploration of detected symptoms
        """

        followups = {
            PHQ8Topic.INTEREST_PLEASURE: {
                1: ["What used to bring you joy?", "Do you remember when you last felt excited about something?"],
                2: ["When did you first notice losing interest?", "Is there anything at all that still interests you?"],
                3: ["How is this affecting your daily life?", "Have others noticed this change in you?"]
            },
            PHQ8Topic.MOOD: {
                1: ["What tends to bring your mood down?", "Are there times when you feel better?"],
                2: ["How would you describe the feeling?", "Is it there when you wake up?"],
                3: ["Do you feel hopeless?", "Have you had thoughts of harming yourself?"]
            },
            PHQ8Topic.SLEEP: {
                1: ["Is it falling asleep or staying asleep that's hard?", "Do you feel rested when you wake?"],
                2: ["What time do you usually get to sleep?", "Are you sleeping too much or too little?"],
                3: ["How is the sleep problem affecting your day?", "Have you tried anything to help?"]
            },
            PHQ8Topic.ENERGY: {
                1: ["When do you feel most tired?", "Does rest help?"],
                2: ["Is the fatigue physical or mental?", "What activities feel most draining?"],
                3: ["Can you get through your daily tasks?", "Is the fatigue constant?"]
            },
            PHQ8Topic.APPETITE: {
                1: ["Are you eating less or more than usual?", "Do foods taste different?"],
                2: ["Have you noticed weight changes?", "Are you forcing yourself to eat?"],
                3: ["How much weight have you lost/gained?", "Is eating feeling impossible?"]
            },
            PHQ8Topic.SELF_WORTH: {
                1: ["What makes you feel that way about yourself?", "Are you harder on yourself than others?"],
                2: ["Do you feel like you've failed at things?", "What would you tell a friend who felt this way?"],
                3: ["Do you feel worthless?", "Are these thoughts constant?"]
            },
            PHQ8Topic.CONCENTRATION: {
                1: ["What tasks are hardest to focus on?", "Is it worse at certain times?"],
                2: ["How is this affecting work or relationships?", "Can you read or watch TV?"],
                3: ["Is making decisions difficult?", "Do thoughts feel jumbled?"]
            },
            PHQ8Topic.PSYCHOMOTOR: {
                1: ["Do you feel slowed down or sped up?", "Have others noticed?"],
                2: ["Is it physical movement or mental processing?", "When is it most noticeable?"],
                3: ["Is it affecting your ability to function?", "Does it vary throughout the day?"]
            }
        }

        return followups.get(topic, {}).get(min(severity, 3), [])
