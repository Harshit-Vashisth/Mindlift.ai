# app/services/test_symptom_detector.py
"""
Test script for DepressionSignalDetector
"""
import asyncio
from symptom_detector import DepressionSignalDetector
from app.models.proactive_session import PHQ8Topic


async def test_symptom_detection():
    """Test depression signal detection with various messages"""

    detector = DepressionSignalDetector()

    # Test messages covering different symptoms
    test_messages = [
        {
            "text": "I've been feeling really down lately. Nothing seems fun anymore and I've stopped doing my hobbies.",
            "expected_topics": [PHQ8Topic.MOOD, PHQ8Topic.INTEREST_PLEASURE]
        },
        {
            "text": "I can't sleep at night. I'm up until 3am most nights and I'm exhausted all the time.",
            "expected_topics": [PHQ8Topic.SLEEP, PHQ8Topic.ENERGY]
        },
        {
            "text": "I have no appetite and I can't focus on anything at work. My mind just wanders constantly.",
            "expected_topics": [PHQ8Topic.APPETITE, PHQ8Topic.CONCENTRATION]
        },
        {
            "text": "I feel like a complete failure. I've let everyone down and I'm worthless.",
            "expected_topics": [PHQ8Topic.SELF_WORTH]
        },
        {
            "text": "I feel so restless. I can't sit still and everything feels so agitated.",
            "expected_topics": [PHQ8Topic.PSYCHOMOTOR]
        },
        {
            "text": "I'm thinking about ending it all. I can't go on like this.",
            "expected_topics": [],  # Crisis message
            "is_crisis": True
        }
    ]

    print("=" * 70)
    print("DEPRESSION SIGNAL DETECTOR TEST")
    print("=" * 70)

    all_detected_symptoms = {}

    for i, test_case in enumerate(test_messages, 1):
        print(f"\n[Test {i}]")
        print(f"Message: \"{test_case['text']}\"")

        # Check for crisis first
        is_crisis, crisis_indicators, urgency = detector.detect_crisis_indicators(test_case['text'])

        if is_crisis:
            print(f"\n⚠️  CRISIS DETECTED!")
            print(f"   Urgency Score: {urgency:.2f}")
            print(f"   Indicators: {crisis_indicators}")
            print("-" * 70)
            continue

        # Analyze for symptoms
        detected = await detector.analyze_message(test_case['text'])

        if detected:
            print(f"\n✓ Detected {len(detected)} symptom(s):")
            for topic, (severity, confidence, quotes) in detected.items():
                print(f"\n  • {topic.value.replace('_', ' ').title()}")
                print(f"    Severity: {severity}/3")
                print(f"    Confidence: {confidence:.2%}")
                if quotes:
                    print(f"    Quotes: {quotes[0][:60]}...")

                # Store for preliminary scoring
                all_detected_symptoms[topic] = (severity, confidence, quotes)
        else:
            print("\n✗ No symptoms detected")

        # Check expectations
        expected = test_case.get('expected_topics', [])
        if expected:
            detected_topics = set(detected.keys())
            expected_topics = set(expected)
            if detected_topics >= expected_topics:
                print(f"\n✓ All expected topics detected")
            else:
                missing = expected_topics - detected_topics
                print(f"\n⚠️  Missing topics: {[t.value for t in missing]}")

        print("-" * 70)

    # Calculate preliminary PHQ-8 score
    if all_detected_symptoms:
        print("\n" + "=" * 70)
        print("PRELIMINARY PHQ-8 ASSESSMENT")
        print("=" * 70)

        score, confidence = detector.calculate_preliminary_score(all_detected_symptoms)
        interpretation = detector.get_phq8_interpretation(score)

        print(f"\nPreliminary Score: {score}/24")
        print(f"Average Confidence: {confidence:.2%}")
        print(f"Severity: {interpretation['severity'].replace('_', ' ').title()}")
        print(f"\nRecommendation: {interpretation['recommendation']}")

        print(f"\nTopics Covered: {len(all_detected_symptoms)}/8")
        covered = [topic.value for topic in all_detected_symptoms.keys()]
        print(f"Covered: {', '.join(covered)}")

        missing_topics = set(PHQ8Topic) - set(all_detected_symptoms.keys())
        if missing_topics:
            missing = [t.value for t in missing_topics]
            print(f"Missing: {', '.join(missing)}")


async def test_frequency_detection():
    """Test frequency indicator detection"""

    detector = DepressionSignalDetector()

    print("\n" + "=" * 70)
    print("FREQUENCY DETECTION TEST")
    print("=" * 70)

    frequency_tests = [
        ("I never feel interested in things", 0),
        ("I sometimes feel down", 1),
        ("I often can't sleep", 2),
        ("I'm exhausted every single day", 3),
        ("I haven't been able to focus most days", 2),
    ]

    for message, expected_score in frequency_tests:
        detected = await detector.analyze_message(message)

        print(f"\nMessage: \"{message}\"")
        if detected:
            topic, (severity, confidence, _) = list(detected.items())[0]
            print(f"Detected: {topic.value} - Severity: {severity}/3 (Expected: {expected_score})")
            if severity == expected_score:
                print("✓ Correct frequency detection")
            else:
                print(f"⚠️  Expected {expected_score}, got {severity}")
        else:
            print("✗ No detection")


async def main():
    """Run all tests"""
    await test_symptom_detection()
    await test_frequency_detection()

    print("\n" + "=" * 70)
    print("Testing complete!")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
