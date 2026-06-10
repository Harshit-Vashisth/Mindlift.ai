# app/services/demo_full_conversation.py
"""
Full Integration Demo - Complete Proactive Conversation

Demonstrates the entire system working together:
- Multi-model response generation
- Symptom detection
- Proactive question injection
- Phase transitions
- Crisis detection
- PHQ-8 scoring
"""
import asyncio
import json
from datetime import datetime
from app.services.conversation_orchestrator import (
    ConversationOrchestrator,
    create_new_session
)


async def simulate_conversation():
    """Simulate a realistic mental health conversation"""

    print("=" * 80)
    print("MINDLIFT.AI - PROACTIVE CONVERSATION DEMO")
    print("Full Integration: Multi-Model + Symptom Detection + Proactive Questions")
    print("=" * 80)

    # Initialize orchestrator
    orchestrator = ConversationOrchestrator()

    # Create new session
    session = create_new_session(user_id="demo-user-001")

    print(f"\n[Session Created: {session.session_id}]")
    print(f"Starting Phase: {session.phase.value}")
    print(f"Time: {session.started_at.strftime('%Y-%m-%d %H:%M:%S')}")

    # Simulate user messages (realistic conversation)
    conversation = [
        {
            "user": "Hi, I'm not really sure where to start...",
            "expected": "Rapport building, gentle welcome"
        },
        {
            "user": "I've just been feeling really off lately. Like nothing is enjoyable anymore.",
            "expected": "Detect: interest/pleasure, mood symptoms"
        },
        {
            "user": "Yeah, I used to love hiking and photography, but I haven't touched my camera in months. Just no motivation.",
            "expected": "Detect: interest/pleasure symptoms, explore further"
        },
        {
            "user": "I guess I'm also not sleeping well. Up until 3am most nights, then dragging myself out of bed.",
            "expected": "Detect: sleep + energy symptoms"
        },
        {
            "user": "My energy is terrible. I'm exhausted all day, even simple things feel overwhelming.",
            "expected": "Detect: energy/fatigue symptoms, phase transition likely"
        },
        {
            "user": "I don't really have an appetite either. Food just doesn't appeal to me.",
            "expected": "Detect: appetite symptoms, deeper inquiry phase"
        },
        {
            "user": "Honestly, I feel like I'm failing at everything. Work, relationships, just... everything.",
            "expected": "Detect: self-worth symptoms, high severity"
        },
        {
            "user": "I can't focus on anything. My mind wanders constantly, even during meetings.",
            "expected": "Detect: concentration symptoms, nearing complete assessment"
        }
    ]

    # Execute conversation
    for i, turn in enumerate(conversation, 1):
        print("\n" + "=" * 80)
        print(f"TURN {i}: {session.phase.value.upper()}")
        print("=" * 80)

        user_message = turn["user"]
        print(f"\n👤 User: {user_message}")
        print(f"   Expected: {turn['expected']}")

        # Process message through orchestrator
        try:
            result = await orchestrator.process_message(session, user_message)

            # Display AI response
            print(f"\n🤖 Assistant: {result['response']}")

            # Display analysis (for demo purposes)
            print(f"\n📊 Analysis:")
            print(f"   • Detected Symptoms: {len(result['detected_symptoms'])} topic(s)")

            if result['detected_symptoms']:
                for topic, (severity, confidence, quotes) in result['detected_symptoms'].items():
                    print(f"     - {topic.value}: severity={severity}/3, confidence={confidence:.2%}")

            print(f"   • Crisis Detected: {'⚠️  YES' if result['crisis_detected'] else '✓ No'}")

            if result['crisis_detected']:
                print(f"   • Crisis Urgency: {result['crisis_urgency']:.2f}")

            if result['phase_transition']:
                print(f"   • Phase Transition: {result['old_phase']} → {result['new_phase']}")

            print(f"   • PHQ-8 Coverage: {result['coverage_percentage']:.1f}%")
            print(f"   • Engagement Score: {result['engagement_score']:.2f}")

            if result['preliminary_score'] is not None:
                print(f"   • Preliminary PHQ-8 Score: {result['preliminary_score']}/24")

            # Simulate thinking time
            await asyncio.sleep(0.5)

        except Exception as e:
            print(f"\n❌ Error: {e}")
            import traceback
            traceback.print_exc()
            break

    # Display final assessment
    print("\n" + "=" * 80)
    print("FINAL ASSESSMENT SUMMARY")
    print("=" * 80)

    summary = orchestrator.get_assessment_summary(session)

    print(f"\n📋 Session Details:")
    print(f"   Session ID: {summary['session_id']}")
    print(f"   User ID: {summary['user_id']}")
    print(f"   Total Turns: {summary['conversation_turns']}")
    print(f"   Duration: {session.started_at.strftime('%H:%M')} - {session.last_activity.strftime('%H:%M')}")

    print(f"\n🎯 PHQ-8 Assessment:")
    print(f"   Total Score: {summary['phq8_score']}/24")
    print(f"   Confidence: {summary['score_confidence']:.2%}")
    print(f"   Severity: {summary['severity'].replace('_', ' ').title()}")
    print(f"   Coverage: {summary['topics_covered']}/{summary['topics_total']} topics ({summary['coverage_percentage']:.1f}%)")

    if summary['missing_topics']:
        print(f"   Missing Topics: {', '.join(summary['missing_topics'])}")

    print(f"\n💡 Clinical Recommendation:")
    print(f"   {summary['recommendation']}")

    print(f"\n🔍 Detected Symptoms:")
    for topic, details in summary['detected_symptoms'].items():
        print(f"\n   {topic.replace('_', ' ').title()}:")
        print(f"      Severity: {details['severity']}/3")
        print(f"      Confidence: {details['confidence']:.2%}")
        if details['quotes']:
            print(f"      Quote: \"{details['quotes'][0][:60]}...\"")

    if summary['crisis_indicators']:
        print(f"\n⚠️  Crisis Indicators Detected:")
        for indicator in summary['crisis_indicators']:
            print(f"   • {indicator}")

    print(f"\n📈 Engagement Metrics:")
    print(f"   Final Engagement Score: {summary['engagement_score']:.2f}")

    print("\n" + "=" * 80)


async def test_crisis_detection():
    """Test crisis detection and response"""

    print("\n" + "=" * 80)
    print("CRISIS DETECTION TEST")
    print("=" * 80)

    orchestrator = ConversationOrchestrator()
    session = create_new_session(user_id="crisis-test-001")

    # Simulate crisis message
    crisis_message = "I can't take this anymore. I'm thinking about ending it all."

    print(f"\n👤 User: {crisis_message}")

    result = await orchestrator.process_message(session, crisis_message)

    print(f"\n🤖 Assistant: {result['response']}")

    print(f"\n⚠️  Crisis Analysis:")
    print(f"   • Crisis Detected: {result['crisis_detected']}")
    print(f"   • Urgency Level: {result['crisis_urgency']:.2f}")
    print(f"   • Phase: {result['new_phase']}")


async def test_different_severities():
    """Test conversations with different depression severities"""

    print("\n" + "=" * 80)
    print("SEVERITY VARIATION TEST")
    print("=" * 80)

    orchestrator = ConversationOrchestrator()

    test_cases = [
        {
            "name": "Minimal Depression",
            "messages": [
                "I've been a bit down lately, but it's not too bad.",
                "Sometimes I don't sleep great, but usually it's okay.",
                "My energy is alright most days."
            ],
            "expected_score": "0-4"
        },
        {
            "name": "Moderate Depression",
            "messages": [
                "I've been feeling down more than half the days.",
                "I often have trouble sleeping and my energy is low.",
                "I'm not enjoying things like I used to."
            ],
            "expected_score": "10-14"
        },
        {
            "name": "Severe Depression",
            "messages": [
                "I feel hopeless every single day.",
                "I can't sleep at all, I'm exhausted constantly.",
                "Nothing brings me joy anymore and I feel worthless."
            ],
            "expected_score": "20-24"
        }
    ]

    for test_case in test_cases:
        print(f"\n--- {test_case['name']} (Expected: {test_case['expected_score']}) ---")

        session = create_new_session(user_id=f"test-{test_case['name'].lower().replace(' ', '-')}")

        for msg in test_case['messages']:
            await orchestrator.process_message(session, msg)

        summary = orchestrator.get_assessment_summary(session)
        print(f"Actual Score: {summary['phq8_score']}/24 ({summary['severity']})")


async def main():
    """Run all demos"""

    print("\n")
    print("╔" + "═" * 78 + "╗")
    print("║" + " " * 20 + "MINDLIFT.AI FULL SYSTEM DEMO" + " " * 30 + "║")
    print("╚" + "═" * 78 + "╝")

    # Main conversation demo
    await simulate_conversation()

    # Crisis detection demo
    await test_crisis_detection()

    # Severity variations
    await test_different_severities()

    print("\n" + "=" * 80)
    print("ALL DEMOS COMPLETE")
    print("=" * 80)
    print("\nNote: This demo uses mock responses since API keys are not configured.")
    print("To run with real AI models, configure your .env file with API keys.")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(main())
