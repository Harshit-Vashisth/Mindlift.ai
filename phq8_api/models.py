"""
Pydantic models for API requests and responses
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class UserInputRequest(BaseModel):
    """Request model for user input processing"""
    user_input: str = Field(..., description="User's message/input")
    session_id: Optional[str] = Field(None, description="Optional session ID for conversation tracking")
    show_detection: bool = Field(False, description="Whether to include detailed detection analysis")


class ChatRequest(BaseModel):
    """Request model for CBT chatbot"""
    user_message: str = Field(..., description="User's message")
    session_number: int = Field(1, ge=1, le=12, description="CBT session number (1-12)")
    session_phase: str = Field("start", description="Current session phase")
    chat_history: str = Field("", description="Previous chat history")


class ClearHistoryRequest(BaseModel):
    """Request model for clearing conversation history"""
    session_id: Optional[str] = Field(None, description="Optional session ID")


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    models_loaded: bool
    detection_model: Optional[str] = None
    empathy_model: Optional[str] = None
    roberta_model: Optional[str] = None
    version: str = "1.0.0"


class ProcessResponse(BaseModel):
    """Response model for user input processing"""
    success: bool
    data: Dict[str, Any]


class ChatResponse(BaseModel):
    """Response model for CBT chat"""
    success: bool
    reply: str
    is_phq8_question: bool = False
    session_number: int
    session_phase: str


class HistoryResponse(BaseModel):
    """Response model for conversation history"""
    success: bool
    data: Dict[str, Any]


class MessageResponse(BaseModel):
    """Response model for simple messages"""
    success: bool
    message: str





