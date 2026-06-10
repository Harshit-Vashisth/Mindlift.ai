# examples/api_client_example.py
"""
Example REST API Client for MindLift.ai

Demonstrates how to interact with the Mental Health Assessment API
"""
import httpx
import asyncio
from typing import Dict, Optional


class MindLiftClient:
    """Client for MindLift.ai API"""

    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.client = httpx.AsyncClient(base_url=base_url, timeout=30.0)

    async def start_conversation(self, user_id: str, metadata: Optional[Dict] = None) -> Dict:
        """
        Start a new conversation session

        Args:
            user_id: Unique identifier for the user
            metadata: Optional metadata dictionary

        Returns:
            Session information including session_id and opening message
        """
        response = await self.client.post(
            "/api/v1/conversation/start",
            json={
                "user_id": user_id,
                "metadata": metadata or {}
            }
        )
        response.raise_for_status()
        return response.json()

    async def send_message(self, session_id: str, message: str) -> Dict:
        """
        Send a message in the conversation

        Args:
            session_id: Session identifier
            message: User's message

        Returns:
            AI response with progress and assessment data
        """
        response = await self.client.post(
            f"/api/v1/conversation/{session_id}/message",
            json={"message": message}
        )
        response.raise_for_status()
        return response.json()

    async def get_session_status(self, session_id: str) -> Dict:
        """Get current session status"""
        response = await self.client.get(
            f"/api/v1/conversation/{session_id}/status"
        )
        response.raise_for_status()
        return response.json()

    async def end_session(self, session_id: str) -> bool:
        """End and cleanup session"""
        response = await self.client.delete(
            f"/api/v1/conversation/{session_id}"
        )
        return response.status_code == 204

    async def health_check(self) -> Dict:
        """Check API health"""
        response = await self.client.get("/health")
        response.raise_for_status()
        return response.json()

    async def close(self):
        """Close the client"""
        await self.client.aclose()


async def demo_conversation():
    """Demonstrate a complete conversation flow"""

    print("=" * 70)
    print("MINDLIFT.AI API CLIENT DEMO")
    print("=" * 70)

    client = MindLiftClient()

    try:
        # 1. Health Check
        print("\n[1] Checking API health...")
        health = await client.health_check()
        print(f"✓ API Status: {health['status']}")
        print(f"  Version: {health['version']}")

        # 2. Start Conversation
        print("\n[2] Starting conversation...")
        session = await client.start_conversation(
            user_id="demo-user-001",
            metadata={"source": "python_client", "demo": True}
        )

        session_id = session["session_id"]
        print(f"✓ Session ID: {session_id}")
        print(f"  AI: {session['message']}")

        # 3. Conversation Exchange
        messages = [
            "Hi, I'm not feeling great lately.",
            "I've been feeling really down and nothing seems fun anymore.",
            "Yeah, I used to love hiking but I haven't been in months. Just no motivation.",
            "My sleep is terrible too. I'm up until 3am most nights.",
            "I'm exhausted all day. Everything feels like too much effort.",
            "My appetite is gone. I just don't feel hungry.",
            "Honestly, I feel like I'm failing at everything.",
            "I can't focus on anything. My mind wanders constantly."
        ]

        for i, msg in enumerate(messages, 1):
            print(f"\n[{i + 2}] Conversation Turn {i}")
            print(f"  User: {msg}")

            response = await client.send_message(session_id, msg)

            print(f"  AI: {response['message'][:100]}...")
            print(f"  Phase: {response['phase']}")
            print(f"  Progress: {response['progress']['topics_covered']} "
                  f"({response['progress']['percentage']:.1f}%)")

            if response.get('detected_symptoms'):
                print(f"  Detected: {', '.join(response['detected_symptoms'])}")

            if response.get('preliminary_assessment'):
                score = response['preliminary_assessment']['score']
                conf = response['preliminary_assessment']['confidence']
                print(f"  Preliminary Score: {score}/24 (confidence: {conf:.2%})")

            # Check for crisis
            if response.get('crisis_detected'):
                print("\n  ⚠️  CRISIS DETECTED!")
                print(f"  Resources: {response['emergency_resources']}")
                break

            # Check for assessment complete
            if response.get('assessment_complete'):
                print("\n  ✓ ASSESSMENT COMPLETE!")
                results = response['results']
                print(f"  Final Score: {results['total_score']}/24")
                print(f"  Severity: {results['severity_level']}")
                print(f"  Coverage: {results['coverage_percentage']:.1f}%")
                break

            # Small delay between messages
            await asyncio.sleep(0.5)

        # 4. Get Final Status
        print("\n[Final] Getting session status...")
        status = await client.get_session_status(session_id)
        print(f"  Phase: {status['phase']}")
        print(f"  Duration: {status['duration_minutes']:.1f} minutes")
        print(f"  Engagement: {status['engagement_score']:.2f}")

        # 5. End Session
        print("\n[Cleanup] Ending session...")
        success = await client.end_session(session_id)
        if success:
            print("  ✓ Session ended successfully")

    except httpx.HTTPStatusError as e:
        print(f"\n❌ HTTP Error: {e.response.status_code}")
        print(f"   {e.response.json()}")

    except Exception as e:
        print(f"\n❌ Error: {e}")

    finally:
        await client.close()

    print("\n" + "=" * 70)
    print("Demo complete!")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(demo_conversation())
