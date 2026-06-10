# app/services/example_usage.py
"""
Example usage of MultiModelAgent for proactive conversation
"""
import asyncio
from datetime import datetime
from app.models.proactive_session import (
    ProactiveSession,
    ConversationPhase,
    PHQ8Topic
)
from app.services.multi_model_agent import MultiModelAgent


async def demo_conversation():
    """Demonstrate proactive conversational assessment"""

    # Initialize agent
    agent = MultiModelAgent()

    # Create new session
    session = ProactiveSession(
        session_id="demo-001",
        user_id="user-123",
        phase=ConversationPhase.RAPPORT_BUILDING,
        started_at=datetime.now(),
        last_activity=datetime.now()
    )

    # Simulate conversation
    user_messages = [
        "Hi, I'm not sure where to start...",
        "I've been feeling really tired lately and just don't enjoy things like I used to.",
        "Yeah, I used to love hiking but haven't gone in months. Just no energy for it.",
        "Sleep? It's terrible. I'm up until 3am most nights, then drag myself out of bed for work."
    ]

    print("=" * 60)
    print("PROACTIVE CONVERSATION DEMO")
    print("=" * 60)

    for i, user_message in enumerate(user_messages, 1):
        print(f"\n[Turn {i}]")
        print(f"User: {user_message}")

        # Add user message to session
        session.add_message("user", user_message)

        # Generate response
        try:
            response = await agent.generate_proactive_response(session, user_message)

            # Display response
            print(f"\nAgent: {response['response']}")

            # Display analysis
            if response.get('detected_symptoms'):
                print(f"\n[Detected Symptoms: {response['detected_symptoms']}]")

            if response.get('next_topic_to_probe'):
                print(f"[Next Topic: {response['next_topic_to_probe']}]")

            # Update session
            session.add_message("assistant", response['response'])

            # Update engagement score
            session.user_engagement_score = response.get('engagement_level', 0.5)

            # Check phase transition
            if session.should_transition_phase():
                old_phase = session.phase
                if session.phase == ConversationPhase.RAPPORT_BUILDING:
                    session.phase = ConversationPhase.GENTLE_EXPLORATION
                elif session.phase == ConversationPhase.GENTLE_EXPLORATION:
                    session.phase = ConversationPhase.DEEPER_INQUIRY
                print(f"\n[Phase Transition: {old_phase} -> {session.phase}]")

        except Exception as e:
            print(f"\nError: {e}")
            break

        print("-" * 60)

    # Final summary
    print("\n" + "=" * 60)
    print("SESSION SUMMARY")
    print("=" * 60)
    print(f"Total turns: {session.turn_count}")
    print(f"Final phase: {session.phase}")
    print(f"Topics covered: {session.get_coverage_percentage():.1f}%")
    print(f"Engagement score: {session.user_engagement_score:.2f}")
    print(f"Detected symptoms: {session.detected_symptoms}")


if __name__ == "__main__":
    asyncio.run(demo_conversation())
