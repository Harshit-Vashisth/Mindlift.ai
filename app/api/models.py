# app/api/models.py
"""
API Request and Response Models

Pydantic models for API validation and documentation
"""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator
from datetime import datetime


# ============================================================================
# Request Models
# ============================================================================

class StartConversationRequest(BaseModel):
    """Request to start a new conversation"""
    user_id: str = Field(..., description="Unique identifier for the user", min_length=1)
    metadata: Optional[Dict[str, Any]] = Field(None, description="Optional user metadata")

    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "user-12345",
                "metadata": {"source": "web_app", "referral": "homepage"}
            }
        }


class SendMessageRequest(BaseModel):
    """Request to send a message in conversation"""
    message: str = Field(..., description="User's message", min_length=1, max_length=5000)

    @field_validator('message')
    @classmethod
    def message_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError('Message cannot be empty or whitespace only')
        return v.strip()

    class Config:
        json_schema_extra = {
            "example": {
                "message": "I've been feeling really down lately and can't sleep."
            }
        }


class GetSessionRequest(BaseModel):
    """Request to get session status"""
    session_id: str = Field(..., description="Session identifier")

    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "550e8400-e29b-41d4-a716-446655440000"
            }
        }


# ============================================================================
# Response Models
# ============================================================================

class ConversationStartResponse(BaseModel):
    """Response after starting a conversation"""
    session_id: str = Field(..., description="Unique session identifier")
    message: str = Field(..., description="AI's opening message")
    phase: str = Field(..., description="Current conversation phase")
    session_started: bool = Field(True, description="Confirmation that session started")
    timestamp: datetime = Field(default_factory=datetime.now, description="Response timestamp")

    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "550e8400-e29b-41d4-a716-446655440000",
                "message": "Hi there! I'm here to chat and support you. How are you doing today?",
                "phase": "rapport_building",
                "session_started": True,
                "timestamp": "2024-01-15T10:30:00"
            }
        }


class ProgressInfo(BaseModel):
    """Progress tracking information"""
    topics_covered: str = Field(..., description="Topics covered (e.g., '3/8')")
    percentage: float = Field(..., description="Percentage of assessment complete", ge=0, le=100)
    turn_count: int = Field(..., description="Number of conversation turns")


class PreliminaryAssessment(BaseModel):
    """Preliminary assessment data"""
    score: Optional[int] = Field(None, description="Preliminary PHQ-8 score", ge=0, le=24)
    confidence: float = Field(..., description="Confidence in the assessment", ge=0, le=1)


class MessageResponse(BaseModel):
    """Response after sending a message"""
    session_id: str = Field(..., description="Session identifier")
    message: str = Field(..., description="AI's response message")
    phase: str = Field(..., description="Current conversation phase")
    progress: ProgressInfo = Field(..., description="Progress information")
    preliminary_assessment: Optional[PreliminaryAssessment] = Field(None, description="Preliminary assessment if available")
    detected_symptoms: List[str] = Field(default_factory=list, description="List of detected symptoms in this message")
    engagement_level: float = Field(..., description="User engagement level", ge=0, le=1)
    timestamp: datetime = Field(default_factory=datetime.now, description="Response timestamp")

    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "550e8400-e29b-41d4-a716-446655440000",
                "message": "I hear that sleep has been difficult. That can really affect how you feel during the day. How long has this been going on?",
                "phase": "gentle_exploration",
                "progress": {
                    "topics_covered": "3/8",
                    "percentage": 37.5,
                    "turn_count": 4
                },
                "preliminary_assessment": {
                    "score": 8,
                    "confidence": 0.72
                },
                "detected_symptoms": ["sleep", "mood"],
                "engagement_level": 0.68,
                "timestamp": "2024-01-15T10:32:00"
            }
        }


class CrisisResponse(BaseModel):
    """Response when crisis is detected"""
    session_id: str = Field(..., description="Session identifier")
    message: str = Field(..., description="Crisis support message")
    crisis_detected: bool = Field(True, description="Crisis detection flag")
    emergency_resources: Dict[str, str] = Field(..., description="Emergency resource contact info")
    phase: str = Field("crisis_mode", description="Current phase")
    timestamp: datetime = Field(default_factory=datetime.now, description="Response timestamp")

    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "550e8400-e29b-41d4-a716-446655440000",
                "message": "I'm really concerned about what you've shared...",
                "crisis_detected": True,
                "emergency_resources": {
                    "suicide_lifeline": "988",
                    "crisis_text": "741741",
                    "emergency": "911"
                },
                "phase": "crisis_mode",
                "timestamp": "2024-01-15T10:35:00"
            }
        }


class AssessmentResults(BaseModel):
    """Complete assessment results"""
    total_score: int = Field(..., description="Total PHQ-8 score", ge=0, le=24)
    confidence: float = Field(..., description="Assessment confidence", ge=0, le=1)
    severity_level: str = Field(..., description="Depression severity level")
    interpretation: str = Field(..., description="Clinical interpretation")
    recommendations: List[str] = Field(..., description="List of recommendations")
    topics_covered: List[str] = Field(..., description="List of covered topics")
    coverage_percentage: float = Field(..., description="Percentage coverage", ge=0, le=100)


class AssessmentCompleteResponse(BaseModel):
    """Response when assessment is complete"""
    session_id: str = Field(..., description="Session identifier")
    message: str = Field(..., description="Closing message")
    assessment_complete: bool = Field(True, description="Assessment completion flag")
    results: AssessmentResults = Field(..., description="Assessment results")
    phase: str = Field("assessment_complete", description="Current phase")
    timestamp: datetime = Field(default_factory=datetime.now, description="Response timestamp")


class SessionStatusResponse(BaseModel):
    """Current session status"""
    session_id: str = Field(..., description="Session identifier")
    user_id: str = Field(..., description="User identifier")
    phase: str = Field(..., description="Current conversation phase")
    progress: Dict[str, Any] = Field(..., description="Progress information")
    engagement_score: float = Field(..., description="Engagement score", ge=0, le=1)
    preliminary_score: Optional[int] = Field(None, description="Preliminary PHQ-8 score")
    duration_minutes: float = Field(..., description="Session duration in minutes")
    crisis_detected: bool = Field(..., description="Whether crisis was detected")
    timestamp: datetime = Field(default_factory=datetime.now, description="Response timestamp")


class HealthCheckResponse(BaseModel):
    """Health check response"""
    status: str = Field("healthy", description="Service status")
    version: str = Field(..., description="API version")
    timestamp: datetime = Field(default_factory=datetime.now, description="Check timestamp")
    services: Dict[str, str] = Field(..., description="Status of dependent services")


class ErrorResponse(BaseModel):
    """Error response"""
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Additional error details")
    timestamp: datetime = Field(default_factory=datetime.now, description="Error timestamp")

    class Config:
        json_schema_extra = {
            "example": {
                "error": "SessionNotFound",
                "message": "The specified session could not be found",
                "detail": "Session ID: 550e8400-e29b-41d4-a716-446655440000",
                "timestamp": "2024-01-15T10:40:00"
            }
        }


# ============================================================================
# WebSocket Models
# ============================================================================

class WebSocketMessage(BaseModel):
    """WebSocket message format"""
    type: str = Field(..., description="Message type: 'user_message', 'ai_response', 'status', 'error'")
    content: str = Field(..., description="Message content")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")
    timestamp: datetime = Field(default_factory=datetime.now, description="Message timestamp")

    class Config:
        json_schema_extra = {
            "example": {
                "type": "user_message",
                "content": "I've been feeling down lately",
                "metadata": {"session_id": "550e8400-e29b-41d4-a716-446655440000"},
                "timestamp": "2024-01-15T10:45:00"
            }
        }


class WebSocketStatusUpdate(BaseModel):
    """WebSocket status update"""
    type: str = Field("status", description="Message type")
    phase: str = Field(..., description="Current phase")
    progress: ProgressInfo = Field(..., description="Progress info")
    detected_symptoms: List[str] = Field(default_factory=list, description="Recently detected symptoms")
    timestamp: datetime = Field(default_factory=datetime.now, description="Update timestamp")
