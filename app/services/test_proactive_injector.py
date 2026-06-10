# app/services/test_proactive_injector.py
"""
Test script for ProactiveQuestionInjector
Demonstrates how questions are naturally injected into conversation
"""
from datetime import datetime
from app.models.proactive_session import (
    ProactiveSession,
    ConversationPhase,
    PHQ8Topic
)
from app.services.proactive_injector import ProactiveQuestionInjector


def test_question_generation():
    """Test question generation across different phases"""

    injector = ProactiveQuestionInjector()

    # Create test session
    session = ProactiveSession(
        session_id="test-001",
        user_id="user-123",
        phase=ConversationPhase.RAPPORT_BUILDING,
        started_at=datetime.now(),
        last_activity=datetime.now()
    )

    print("=" * 70)
    print("PROACTIVE QUESTION INJECTION TEST")
    print("=" * 70)

    # Test 1: Rapport Building Phase
    print("\n[Phase 1: RAPPORT BUILDING]")
    print("-" * 70)

    base_response = "I'm here to listen and support you."
    context = {"topic_mentioned": "sleep"}

    enhanced = injector.generate_proactive_question(session, base_response, context)
    print(f"Base Response: {base_response}")
    print(f"\nEnhanced Response:\n{enhanced}")

    # Test 2: Gentle Exploration Phase
    print("\n" + "=" * 70)
    print("[Phase 2: GENTLE EXPLORATION]")
    print("-" * 70)

    session.phase = ConversationPhase.GENTLE_EXPLORATION
    session.turn_count = 3
    session.topics_covered[PHQ8Topic.INTEREST_PLEASURE] = None  # Mark as mentioned

    base_response = "It sounds like things have been challenging lately."
    context = {
        "topic_mentioned": "hobbies",
        "observation": "you've mentioned some challenges",
        "user_quote": "I used to love hiking"
    }

    enhanced = injector.generate_proactive_question(session, base_response, context)
    print(f"Base Response: {base_response}")
    print(f"Context: {context}")
    print(f"\nEnhanced Response:\n{enhanced}")

    # Test 3: Deeper Inquiry Phase
    print("\n" + "=" * 70)
    print("[Phase 3: DEEPER INQUIRY]")
    print("-" * 70)

    session.phase = ConversationPhase.DEEPER_INQUIRY
    session.turn_count = 5

    base_response = "I hear that sleep has been difficult for you."
    context = {
        "user_quote": "I can't fall asleep at night"
    }

    enhanced = injector.generate_proactive_question(session, base_response, context)
    print(f"Base Response: {base_response}")
    print(f"Context: {context}")
    print(f"\nEnhanced Response:\n{enhanced}")


def test_context_extraction():
    """Test context extraction from user messages"""

    print("\n" + "=" * 70)
    print("CONTEXT EXTRACTION TEST")
    print("=" * 70)

    injector = ProactiveQuestionInjector()

    test_messages = [
        ("I've been having trouble sleeping lately", {}),
        ("I feel so down and nothing makes me happy anymore", {}),
        ("I'm just exhausted all the time. I have no energy to do anything.", {}),
        ("My appetite is gone and I can't focus on work", {})
    ]

    for message, detected_symptoms in test_messages:
        context = injector.extract_context_for_transition(message, detected_symptoms)
        print(f"\nMessage: \"{message}\"")
        print(f"Extracted Context: {context}")


def test_should_inject():
    """Test injection decision logic"""

    print("\n" + "=" * 70)
    print("INJECTION DECISION TEST")
    print("=" * 70)

    injector = ProactiveQuestionInjector()

    # Create session
    session = ProactiveSession(
        session_id="test-002",
        user_id="user-456",
        phase=ConversationPhase.RAPPORT_BUILDING,
        started_at=datetime.now(),
        last_activity=datetime.now()
    )

    test_cases = [
        ("Hi, I'm not feeling great.", ConversationPhase.RAPPORT_BUILDING, 1),
        ("Yeah.", ConversationPhase.GENTLE_EXPLORATION, 3),
        ("I've been experiencing a lot of different symptoms lately and it's been really challenging to manage everything. I'm not sure where to start or how to explain it all.", ConversationPhase.GENTLE_EXPLORATION, 5),
        ("Sometimes.", ConversationPhase.DEEPER_INQUIRY, 8),
    ]

    for message, phase, turn_count in test_cases:
        session.phase = phase
        session.turn_count = turn_count

        should_inject = injector.should_inject_question(session, message)

        print(f"\nPhase: {phase.value}")
        print(f"Turn: {turn_count}")
        print(f"Message: \"{message}\" ({len(message.split())} words)")
        print(f"Should Inject: {'✓ YES' if should_inject else '✗ NO'}")


def test_severity_followups():
    """Test severity-specific follow-up questions"""

    print("\n" + "=" * 70)
    print("SEVERITY-BASED FOLLOW-UPS TEST")
    print("=" * 70)

    injector = ProactiveQuestionInjector()

    topics_to_test = [
        (PHQ8Topic.MOOD, 1, "Mild mood issues"),
        (PHQ8Topic.MOOD, 3, "Severe mood issues"),
        (PHQ8Topic.SLEEP, 2, "Moderate sleep issues"),
        (PHQ8Topic.SELF_WORTH, 3, "Severe self-worth issues"),
    ]

    for topic, severity, description in topics_to_test:
        followups = injector.get_topic_specific_followups(topic, severity)

        print(f"\n{topic.value.replace('_', ' ').title()} (Severity: {severity})")
        print(f"Context: {description}")
        print("Follow-up questions:")
        for i, q in enumerate(followups, 1):
            print(f"  {i}. {q}")


def test_all_topics():
    """Show questions for all PHQ-8 topics"""

    print("\n" + "=" * 70)
    print("ALL PHQ-8 TOPIC QUESTIONS")
    print("=" * 70)

    injector = ProactiveQuestionInjector()

    for topic in PHQ8Topic:
        print(f"\n{topic.value.replace('_', ' ').upper()}")
        print("-" * 70)

        for phase in [ConversationPhase.RAPPORT_BUILDING,
                      ConversationPhase.GENTLE_EXPLORATION,
                      ConversationPhase.DEEPER_INQUIRY]:

            questions = injector.topic_questions[topic].get(phase, [])

            print(f"\n  {phase.value.replace('_', ' ').title()}:")
            for q in questions[:2]:  # Show first 2 examples
                print(f"    • {q}")


def main():
    """Run all tests"""
    test_question_generation()
    test_context_extraction()
    test_should_inject()
    test_severity_followups()
    test_all_topics()

    print("\n" + "=" * 70)
    print("Testing complete!")
    print("=" * 70)


if __name__ == "__main__":
    main()
