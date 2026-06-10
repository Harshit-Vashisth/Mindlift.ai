# examples/websocket_client_example.py
"""
Example WebSocket Client for MindLift.ai

Demonstrates real-time bidirectional communication
"""
import asyncio
import websockets
import json
from datetime import datetime


async def websocket_chat_demo():
    """Demonstrate WebSocket chat"""

    print("=" * 70)
    print("MINDLIFT.AI WEBSOCKET CLIENT DEMO")
    print("=" * 70)

    uri = "ws://localhost:8000/api/v1/ws/chat/demo-user-ws-001"

    try:
        async with websockets.connect(uri) as websocket:
            print(f"\n✓ Connected to {uri}")

            # Receive welcome message
            welcome = await websocket.recv()
            welcome_data = json.loads(welcome)

            if welcome_data['type'] == 'ai_response':
                print(f"\n🤖 AI: {welcome_data['content']}")
                print(f"   Session ID: {welcome_data['session_id']}")

            # Receive initial status
            status = await websocket.recv()
            status_data = json.loads(status)
            print(f"\n📊 Status: Phase={status_data.get('phase')}, "
                  f"Progress={status_data.get('progress', {}).get('percentage', 0)}%")

            # Conversation messages
            messages = [
                "Hi, I've been struggling lately.",
                "I've been feeling really down and lost interest in everything.",
                "I can't sleep at all. I'm up most of the night.",
                "I have no energy and everything feels overwhelming.",
                "I'm not eating much. Just not hungry.",
                "I feel like a complete failure.",
                "I can't concentrate on anything at work.",
                "Everything just feels slow and heavy."
            ]

            for i, msg in enumerate(messages, 1):
                print(f"\n--- Message {i} ---")
                print(f"👤 You: {msg}")

                # Send message
                await websocket.send(json.dumps({
                    "type": "user_message",
                    "content": msg
                }))

                # Receive responses (may be multiple)
                while True:
                    try:
                        response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                        data = json.loads(response)

                        if data['type'] == 'typing':
                            print("   [AI is typing...]")

                        elif data['type'] == 'ai_response':
                            print(f"\n🤖 AI: {data['content'][:150]}...")

                            if data.get('detected_symptoms'):
                                print(f"   Detected: {', '.join(data['detected_symptoms'])}")

                            # Break to next user message
                            break

                        elif data['type'] == 'status':
                            progress = data.get('progress', {})
                            print(f"\n📊 Progress: {progress.get('topics_covered')} "
                                  f"({progress.get('percentage', 0):.1f}%) | "
                                  f"Phase: {data.get('phase')}")

                            if data.get('preliminary_score'):
                                print(f"   Preliminary Score: {data['preliminary_score']}/24")

                        elif data['type'] == 'crisis':
                            print(f"\n⚠️  CRISIS DETECTED!")
                            print(f"   {data['content'][:100]}...")
                            print(f"   Emergency Resources: {data['emergency_resources']}")
                            return  # Exit on crisis

                        elif data['type'] == 'assessment_complete':
                            print(f"\n✅ ASSESSMENT COMPLETE!")
                            print(f"   {data['content'][:100]}...")

                            results = data.get('results', {})
                            print(f"\n📋 Final Results:")
                            print(f"   Score: {results.get('total_score')}/24")
                            print(f"   Severity: {results.get('severity_level')}")
                            print(f"   Coverage: {results.get('coverage_percentage')}%")
                            return  # Exit on completion

                        elif data['type'] == 'error':
                            print(f"\n❌ Error: {data['content']}")
                            break

                    except asyncio.TimeoutError:
                        print("\n⏱️  Timeout waiting for response")
                        break

                    except json.JSONDecodeError as e:
                        print(f"\n❌ JSON decode error: {e}")
                        break

                # Small delay between messages
                await asyncio.sleep(1)

            print("\n" + "=" * 70)

    except websockets.exceptions.WebSocketException as e:
        print(f"\n❌ WebSocket error: {e}")

    except ConnectionRefusedError:
        print("\n❌ Could not connect to server. Is it running?")
        print("   Start server with: python -m app.main")

    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")

    print("\nDemo complete!")
    print("=" * 70)


async def websocket_with_user_input():
    """Interactive WebSocket chat with user input"""

    print("=" * 70)
    print("MINDLIFT.AI INTERACTIVE WEBSOCKET CHAT")
    print("Type 'quit' to exit")
    print("=" * 70)

    uri = "ws://localhost:8000/api/v1/ws/chat/interactive-user-001"

    try:
        async with websockets.connect(uri) as websocket:
            print(f"\n✓ Connected!")

            # Receive welcome
            welcome = await websocket.recv()
            data = json.loads(welcome)
            if data['type'] == 'ai_response':
                print(f"\n🤖 AI: {data['content']}\n")

            # Skip initial status
            await websocket.recv()

            # Interactive loop
            while True:
                # Get user input (in real app, use threading or async input)
                user_msg = input("👤 You: ").strip()

                if user_msg.lower() in ['quit', 'exit', 'q']:
                    print("Ending session...")
                    break

                if not user_msg:
                    continue

                # Send message
                await websocket.send(json.dumps({
                    "type": "user_message",
                    "content": user_msg
                }))

                # Receive AI response
                while True:
                    response = await asyncio.wait_for(websocket.recv(), timeout=15.0)
                    data = json.loads(response)

                    if data['type'] == 'ai_response':
                        print(f"\n🤖 AI: {data['content']}\n")
                        break
                    elif data['type'] == 'status':
                        progress = data.get('progress', {})
                        print(f"[Progress: {progress.get('percentage', 0):.0f}%]")
                    elif data['type'] == 'crisis':
                        print(f"\n⚠️  CRISIS: {data['content']}\n")
                        break
                    elif data['type'] == 'assessment_complete':
                        print(f"\n✅ {data['content']}\n")
                        return

    except Exception as e:
        print(f"\n❌ Error: {e}")

    print("\nChat ended.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "interactive":
        # Interactive mode
        asyncio.run(websocket_with_user_input())
    else:
        # Demo mode
        asyncio.run(websocket_chat_demo())
