# app/api/routes/websocket.py
"""
WebSocket Routes for Real-Time Chat

Provides real-time bidirectional communication for mental health conversations
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from typing import Dict
import json
import asyncio
from datetime import datetime

from app.services.orchestrator import ProactiveOrchestrator
from app.api.models import WebSocketMessage, WebSocketStatusUpdate, ProgressInfo

# Create router
router = APIRouter(
    prefix="/api/v1/ws",
    tags=["websocket"]
)

# Store active WebSocket connections
active_connections: Dict[str, WebSocket] = {}

# Shared orchestrator
_orchestrator: ProactiveOrchestrator = None


def get_orchestrator() -> ProactiveOrchestrator:
    """Get orchestrator instance"""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = ProactiveOrchestrator()
    return _orchestrator


class ConnectionManager:
    """Manages WebSocket connections"""

    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, session_id: str, websocket: WebSocket):
        """Accept and store connection"""
        await websocket.accept()
        self.active_connections[session_id] = websocket
        print(f"✓ WebSocket connected: {session_id}")

    def disconnect(self, session_id: str):
        """Remove connection"""
        if session_id in self.active_connections:
            del self.active_connections[session_id]
            print(f"✗ WebSocket disconnected: {session_id}")

    async def send_message(self, session_id: str, message: dict):
        """Send message to specific connection"""
        if session_id in self.active_connections:
            try:
                await self.active_connections[session_id].send_json(message)
            except Exception as e:
                print(f"Error sending message to {session_id}: {e}")
                self.disconnect(session_id)

    async def send_text(self, session_id: str, text: str):
        """Send text message to specific connection"""
        if session_id in self.active_connections:
            try:
                await self.active_connections[session_id].send_text(text)
            except Exception as e:
                print(f"Error sending text to {session_id}: {e}")
                self.disconnect(session_id)


# Global connection manager
manager = ConnectionManager()


@router.websocket("/chat/{user_id}")
async def websocket_chat(
    websocket: WebSocket,
    user_id: str,
    session_id: str = Query(None, description="Optional existing session ID")
):
    """
    WebSocket endpoint for real-time mental health conversations

    **Connection Flow:**
    1. Client connects with user_id
    2. Server creates/resumes session
    3. Server sends welcome message
    4. Bidirectional message exchange begins
    5. Server sends status updates after each exchange

    **Message Format:**
    ```json
    {
        "type": "user_message",
        "content": "I've been feeling down",
        "timestamp": "2024-01-15T10:30:00"
    }
    ```

    **Response Types:**
    - `ai_response`: AI's reply message
    - `status`: Progress and assessment updates
    - `crisis`: Crisis detected with resources
    - `assessment_complete`: Final assessment results
    - `error`: Error occurred

    **Example Client (JavaScript):**
    ```javascript
    const ws = new WebSocket('ws://localhost:8000/api/v1/ws/chat/user-123');

    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.type === 'ai_response') {
            console.log('AI:', data.content);
        }
    };

    // Send message
    ws.send(JSON.stringify({
        type: 'user_message',
        content: 'I need help'
    }));
    ```
    """
    orchestrator = get_orchestrator()

    # Initialize or resume session
    if session_id is None:
        # Create new session
        result = await orchestrator.start_conversation(user_id)
        session_id = result["session_id"]
        is_new_session = True
    else:
        # Verify existing session
        status = orchestrator.get_session_status(session_id)
        if status is None:
            await websocket.close(code=1008, reason="Session not found")
            return
        is_new_session = False

    # Accept connection
    await manager.connect(session_id, websocket)

    try:
        # Send welcome message for new sessions
        if is_new_session:
            welcome_msg = {
                "type": "ai_response",
                "content": result["message"],
                "session_id": session_id,
                "phase": result["phase"],
                "timestamp": datetime.now().isoformat()
            }
            await manager.send_message(session_id, welcome_msg)

        # Send initial status
        await send_status_update(orchestrator, session_id)

        # Message loop
        while True:
            # Receive message from client
            try:
                data = await websocket.receive_text()
                message_data = json.loads(data)
            except json.JSONDecodeError:
                await manager.send_message(session_id, {
                    "type": "error",
                    "content": "Invalid JSON format",
                    "timestamp": datetime.now().isoformat()
                })
                continue

            # Extract user message
            message_type = message_data.get("type", "user_message")
            user_message = message_data.get("content", "").strip()

            if not user_message:
                await manager.send_message(session_id, {
                    "type": "error",
                    "content": "Message content is required",
                    "timestamp": datetime.now().isoformat()
                })
                continue

            # Send typing indicator
            await manager.send_message(session_id, {
                "type": "typing",
                "timestamp": datetime.now().isoformat()
            })

            # Process message through orchestrator
            try:
                result = await orchestrator.process_message(session_id, user_message)

                # Handle different response types
                if "error" in result:
                    await manager.send_message(session_id, {
                        "type": "error",
                        "content": result["error"],
                        "timestamp": datetime.now().isoformat()
                    })
                    continue

                # Crisis detected
                if result.get("crisis_detected"):
                    await manager.send_message(session_id, {
                        "type": "crisis",
                        "content": result["message"],
                        "emergency_resources": result["emergency_resources"],
                        "timestamp": datetime.now().isoformat()
                    })
                    # Send status update
                    await send_status_update(orchestrator, session_id)
                    continue

                # Assessment complete
                if result.get("assessment_complete"):
                    await manager.send_message(session_id, {
                        "type": "assessment_complete",
                        "content": result["message"],
                        "results": result["results"],
                        "timestamp": datetime.now().isoformat()
                    })
                    # Send final status
                    await send_status_update(orchestrator, session_id)
                    # Close connection gracefully after assessment
                    await asyncio.sleep(1)
                    await websocket.close(code=1000, reason="Assessment complete")
                    break

                # Normal AI response
                await manager.send_message(session_id, {
                    "type": "ai_response",
                    "content": result["message"],
                    "phase": result["phase"],
                    "detected_symptoms": result.get("detected_symptoms", []),
                    "timestamp": datetime.now().isoformat()
                })

                # Send status update
                await send_status_update(orchestrator, session_id)

            except Exception as e:
                print(f"Error processing message: {e}")
                await manager.send_message(session_id, {
                    "type": "error",
                    "content": f"Failed to process message: {str(e)}",
                    "timestamp": datetime.now().isoformat()
                })

    except WebSocketDisconnect:
        print(f"Client disconnected: {session_id}")
        manager.disconnect(session_id)

    except Exception as e:
        print(f"WebSocket error for {session_id}: {e}")
        manager.disconnect(session_id)
        try:
            await websocket.close(code=1011, reason="Internal error")
        except:
            pass


async def send_status_update(orchestrator: ProactiveOrchestrator, session_id: str):
    """Send status update to client"""
    try:
        status = orchestrator.get_session_status(session_id)
        if status:
            # Extract progress info
            progress = status.get("progress", {})

            # Create progress object
            topics_list = progress.get("topics_covered", [])
            topics_count = len(topics_list) if isinstance(topics_list, list) else 0

            await manager.send_message(session_id, {
                "type": "status",
                "phase": status.get("phase"),
                "progress": {
                    "topics_covered": f"{topics_count}/8",
                    "percentage": progress.get("percentage", 0),
                    "turn_count": progress.get("turn_count", 0)
                },
                "engagement_score": status.get("engagement_score", 0),
                "preliminary_score": status.get("preliminary_score"),
                "crisis_detected": status.get("crisis_detected", False),
                "timestamp": datetime.now().isoformat()
            })
    except Exception as e:
        print(f"Error sending status update: {e}")


@router.websocket("/monitor")
async def websocket_monitor(websocket: WebSocket):
    """
    Admin monitoring WebSocket

    Broadcasts updates about all active sessions
    **Note:** Add authentication in production
    """
    await websocket.accept()

    try:
        orchestrator = get_orchestrator()

        while True:
            # Send status of all active sessions every 5 seconds
            await asyncio.sleep(5)

            sessions = orchestrator.get_all_sessions()

            await websocket.send_json({
                "type": "monitor",
                "active_sessions": len(sessions),
                "sessions": sessions,
                "timestamp": datetime.now().isoformat()
            })

    except WebSocketDisconnect:
        print("Monitor disconnected")
    except Exception as e:
        print(f"Monitor error: {e}")
        try:
            await websocket.close()
        except:
            pass
