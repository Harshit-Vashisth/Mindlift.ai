"""
API routes for PHQ-8 & Empathy System
"""
import os
import random
import logging
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from phq8_api.models import (
    UserInputRequest,
    ChatRequest,
    ClearHistoryRequest,
    HealthResponse,
    ProcessResponse,
    ChatResponse,
    HistoryResponse,
    MessageResponse
)

# Import system classes from the main module
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from smart_phq8_empathy_system import SmartPHQ8EmpathySystem

logger = logging.getLogger(__name__)

# Global system instance (will be set by main module)
# This is imported from phq8_api.main in the actual app
api_system: Optional[SmartPHQ8EmpathySystem] = None

def set_api_system(system: Optional[SmartPHQ8EmpathySystem]):
    """Set the global API system instance"""
    global api_system
    api_system = system

# Create router
router = APIRouter()

# CBT Session phases and PHQ-8 questions
SESSIONS_PHASES = {
    1: ["start", "mood", "thoughts", "challenge", "coping", "summary"],
    2: ["mood_review", "thoughts_review", "link_feelings", "summary"],
    3: ["identify_distortion", "reframe_thought", "reflection", "summary"],
    4: ["explore_actions", "choose_activity", "reflect_mood", "summary"],
    5: ["identify_values", "link_activities", "motivation", "summary"],
    6: ["inner_critic", "self_kindness", "calming_exercise", "summary"],
    7: ["review_progress", "identify_helpful_strategies", "adjust_goals", "summary"],
    8: ["reframe_thoughts", "challenge_beliefs", "balanced_view", "summary"],
    9: ["strengths_review", "early_warnings", "prevention_plan", "summary"],
    10: ["maintenance_habits", "social_support", "connection_reflection", "summary"],
    11: ["self_coaching", "confidence_building", "future_visualization", "summary"],
    12: ["journey_reflection", "celebrate_growth", "farewell", "summary"]
}

PHQ8_QUESTIONS_BY_SESSION = {
    1: [
        "Over the past couple of weeks, have you found yourself losing interest or enjoyment in things you usually like?",
        "Lately, have you felt more down or hopeless than usual?",
        "Have you had any trouble sleeping — like falling asleep, staying asleep, or sleeping too much?",
        "Do you find yourself feeling low on energy or easily tired these days?",
        "How has your appetite been — eating less or more than normal?",
        "Have you been hard on yourself, or felt like you've let yourself or others down recently?",
        "Do you notice it's been harder to focus on things like reading, TV, or conversations?",
        "Have you been moving or speaking slower than usual, or feeling unusually restless?"
    ],
    4: [
        "In the last two weeks, have you noticed less enjoyment in your usual activities?",
        "Have feelings of sadness or hopelessness been showing up lately?",
        "How's your sleep been — getting too little or too much rest?",
        "Have your energy levels been lower than normal?",
        "Has your appetite changed — maybe eating too much or too little?",
        "Have you caught yourself being overly self-critical or feeling like a failure?",
        "Is it difficult to concentrate on daily tasks or hobbies recently?",
        "Have you been feeling slowed down, or maybe restless inside your body?"
    ],
    8: [
        "Recently, have you felt less interested in things that normally make you happy?",
        "Have you had moments of feeling sad or hopeless more often than not?",
        "How have your sleep patterns been — any struggles with falling asleep or oversleeping?",
        "Do you often feel low on motivation or energy during the day?",
        "Have your eating habits changed at all these past two weeks?",
        "Have you been feeling guilty, worthless, or disappointed in yourself?",
        "Has your ability to focus on reading or conversations been affected?",
        "Have others mentioned that you seem more restless or slowed down than usual?"
    ],
    12: [
        "Over the last couple of weeks, have you been enjoying your activities as much as before?",
        "Have feelings of sadness or emptiness been visiting you recently?",
        "How's your sleep quality been — are you getting enough rest?",
        "Have you been feeling tired or lacking energy most days?",
        "Has your appetite or eating pattern changed in any way?",
        "Have you been judging yourself harshly or feeling like you're falling short?",
        "Do you find it hard to stay focused or pay attention lately?",
        "Have you felt physically slowed down or more fidgety than usual?"
    ]
}

# Initialize Gemini model for CBT chatbot
cbt_gemini_model = None
try:
    import google.generativeai as genai
    api_key = os.getenv("GEMINI_API_KEY", "")
    if api_key:
        genai.configure(api_key=api_key)
        cbt_gemini_model = genai.GenerativeModel("models/gemini-2.0-flash")
        logger.info("✓ Gemini model initialized for CBT chatbot")
except ImportError:
    logger.warning("Google Generative AI not available. CBT chatbot will use fallback.")
except Exception as e:
    logger.warning(f"Could not initialize Gemini: {e}")


def build_cbt_prompt(user_input: str, phase: str, history: str, session_num: int) -> str:
    """Build CBT counseling prompt"""
    base = """
You are a professional CBT (Cognitive Behavioral Therapy) counselor.
- Respond in 3–5 sentences.
- Be empathetic, calm, and supportive.
- Ask short reflective questions to explore feelings and thoughts.
- Focus on understanding emotions, not fixing them quickly.
- Avoid giving long advice or multiple solutions at once.
"""
    
    tasks = {
        1: {
            "start": "Comfort the user and give a brief CBT introduction. Then ask how they feel today.",
            "mood": "Ask user to rate their mood 1–10.",
            "thoughts": "Explore what thoughts or events brought them here.",
            "challenge": "Gently help reframe negative thoughts.",
            "coping": "Suggest one small positive action.",
            "summary": "Summarize and close warmly."
        },
        2: {
            "mood_review": "Ask how their week has been emotionally and explore mood changes.",
            "thoughts_review": "Explore recurring thoughts or triggers.",
            "link_feelings": "Help link thoughts with feelings.",
            "summary": "Summarize and close warmly."
        },
        3: {
            "identify_distortion": "Help user identify a cognitive distortion.",
            "reframe_thought": "Guide them to reframe it gently.",
            "reflection": "Ask what they notice about their thinking.",
            "summary": "Summarize and close warmly."
        },
        4: {
            "explore_actions": "Discuss link between actions and emotions.",
            "choose_activity": "Encourage one small positive activity.",
            "reflect_mood": "Ask how action impacts mood.",
            "summary": "Summarize and close warmly."
        },
        5: {
            "identify_values": "Identify what truly matters to the user.",
            "link_activities": "Connect activities with core values.",
            "motivation": "Ask what motivates them to act consistently.",
            "summary": "Summarize and close warmly."
        },
        6: {
            "inner_critic": "Discuss inner critic and self-kindness.",
            "self_kindness": "Encourage gentle self-compassion.",
            "calming_exercise": "Suggest one simple grounding strategy.",
            "summary": "Summarize and close warmly."
        },
        7: {
            "review_progress": "Ask how their mood and coping have progressed.",
            "identify_helpful_strategies": "Explore strategies that helped most.",
            "adjust_goals": "Ask if they want to modify any goals.",
            "summary": "Summarize and close warmly."
        },
        8: {
            "reframe_thoughts": "Strengthen realistic thinking.",
            "challenge_beliefs": "Gently question negative beliefs.",
            "balanced_view": "Encourage seeing both sides.",
            "summary": "Summarize and close warmly."
        },
        9: {
            "strengths_review": "Ask about key coping strengths.",
            "early_warnings": "Identify early warning signs for relapse.",
            "prevention_plan": "Help plan small prevention steps.",
            "summary": "Summarize and close warmly."
        },
        10: {
            "maintenance_habits": "Discuss habits for maintaining progress.",
            "social_support": "Ask about sources of support.",
            "connection_reflection": "Encourage reflection on social connections.",
            "summary": "Summarize and close warmly."
        },
        11: {
            "self_coaching": "Teach self-coaching questions.",
            "confidence_building": "Build confidence in independent CBT use.",
            "future_visualization": "Encourage imagining a calm, stable future self.",
            "summary": "Summarize and close warmly."
        },
        12: {
            "journey_reflection": "Reflect on the whole journey.",
            "celebrate_growth": "Celebrate achievements and learning.",
            "farewell": "End with warm farewell and encouragement.",
            "summary": "Summarize and close warmly."
        }
    }
    
    task = tasks.get(session_num, {}).get(phase, "Summarize and close warmly.")
    short_history = "\n".join(history.split("\n")[-4:]) if history else ""
    
    prompt = f"""{base}

Conversation so far:

{short_history}

Your current goal: {task}

User: {user_input}

Counselor:"""
    
    return prompt


@router.get("/", tags=["General"])
async def root():
    """Root endpoint"""
    return {
        "message": "Smart PHQ-8 & Empathy System API",
        "version": "1.0.0",
        "endpoints": {
            "phq8_process": "/api/process",
            "cbt_chat": "/chat",
            "health": "/api/health",
            "history": "/api/history",
            "clear": "/api/clear",
            "cbt_sessions": "/api/cbt/sessions",
            "docs": "/docs"
        }
    }


@router.get("/api/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """Check system health and model status"""
    if api_system is None:
        return HealthResponse(
            status="initializing",
            models_loaded=False,
            version="1.0.0"
        )
    
    models_loaded = (
        api_system.detection_model is not None and
        api_system.empathy_model is not None
    )
    
    return HealthResponse(
        status="healthy" if models_loaded else "initializing",
        models_loaded=models_loaded,
        detection_model=getattr(api_system, 'detect_path', None) if models_loaded else None,
        empathy_model=getattr(api_system, 'empathy_path', None) if models_loaded else None,
        roberta_model=getattr(api_system, 'roberta_path', None) if (models_loaded and getattr(api_system, 'roberta_checker', None)) else None,
        version="1.0.0"
    )


@router.post("/api/process", response_model=ProcessResponse, tags=["Conversation"])
async def process_user_input(request: UserInputRequest):
    """
    Process user input through the complete pipeline:
    1. PHQ-8 Detection
    2. Empathetic Response Generation
    3. RoBERTa Validation & Enhancement
    
    Note: Requires PHQ-8 models to be initialized
    """
    if api_system is None or api_system.detection_model is None:
        raise HTTPException(
            status_code=503,
            detail="PHQ-8 system not initialized. Models may not be loaded. Use /chat endpoint for CBT counseling."
        )
    
    try:
        # Process silently (no console output) for API mode
        result = api_system.process_user_input(
            request.user_input,
            show_detection=request.show_detection,
            silent=True  # Suppress all console output
        )
        return ProcessResponse(
            success=True,
            data=result
        )
    except Exception as e:
        logger.error(f"Error processing input: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error processing input: {str(e)}")


@router.get("/api/history", response_model=HistoryResponse, tags=["Conversation"])
async def get_conversation_history(session_id: Optional[str] = None):
    """Get conversation history"""
    if api_system is None:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    return HistoryResponse(
        success=True,
        data={
            "conversation_history": api_system.conversation_history,
            "message_count": len(api_system.conversation_history)
        }
    )


@router.post("/api/clear", response_model=MessageResponse, tags=["Conversation"])
async def clear_conversation_history(request: ClearHistoryRequest):
    """Clear conversation history"""
    if api_system is None:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    api_system.conversation_history = []
    return MessageResponse(
        success=True,
        message="Conversation history cleared"
    )


@router.get("/api/analysis", tags=["Analysis"])
async def get_last_analysis():
    """Get PHQ-8 analysis for the last user message"""
    if api_system is None:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    if not api_system.conversation_history:
        raise HTTPException(status_code=404, detail="No conversation history found")
    
    # Find last user message
    last_user_msg = None
    for msg in reversed(api_system.conversation_history):
        if msg.get("role") == "user":
            last_user_msg = msg.get("content")
            break
    
    if not last_user_msg:
        raise HTTPException(status_code=404, detail="No user message found in history")
    
    try:
        result = api_system.process_user_input(last_user_msg, show_detection=True, silent=True)
        return {
            "success": True,
            "data": {
                "depression_analysis": result["depression_analysis"],
                "user_input": last_user_msg
            }
        }
    except Exception as e:
        logger.error(f"Error getting analysis: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error getting analysis: {str(e)}")


@router.post("/chat", response_model=ChatResponse, tags=["CBT Chatbot"])
async def cbt_chat(req: ChatRequest):
    """
    CBT Chatbot endpoint - Provides CBT counseling responses
    
    Sessions: 1-12 (each with different phases)
    Occasionally inserts PHQ-8 questions during sessions 1, 4, 8, 12
    
    This endpoint works independently and doesn't require PHQ-8 models.
    """
    try:
        # Occasionally insert PHQ-8 questions
        if req.session_number in PHQ8_QUESTIONS_BY_SESSION:
            questions = PHQ8_QUESTIONS_BY_SESSION[req.session_number]
            if random.random() < 0.25:  # 25% chance to ask PHQ-8 question
                return ChatResponse(
                    success=True,
                    reply=random.choice(questions),
                    is_phq8_question=True,
                    session_number=req.session_number,
                    session_phase=req.session_phase
                )
        
        # Build prompt
        prompt = build_cbt_prompt(
            req.user_message,
            req.session_phase,
            req.chat_history,
            req.session_number
        )
        
        # Generate response using Gemini
        if cbt_gemini_model:
            try:
                response = cbt_gemini_model.generate_content(prompt)
                reply = response.text.strip() if response and getattr(response, "text", None) else "I'm sorry, could you please repeat that?"
            except Exception as e:
                logger.error(f"Error generating CBT response: {e}")
                reply = "I'm here to listen and support you. Could you tell me more about what you're experiencing?"
        else:
            # Fallback response if Gemini not available
            reply = "I'm here to listen and support you. Could you tell me more about what you're experiencing?"
        
        return ChatResponse(
            success=True,
            reply=reply,
            is_phq8_question=False,
            session_number=req.session_number,
            session_phase=req.session_phase
        )
        
    except Exception as e:
        logger.error(f"Error in CBT chat: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error in CBT chat: {str(e)}")


@router.get("/api/cbt/sessions", tags=["CBT Chatbot"])
async def get_cbt_sessions():
    """Get available CBT sessions and phases"""
    return {
        "success": True,
        "data": {
            "sessions": SESSIONS_PHASES,
            "phq8_sessions": list(PHQ8_QUESTIONS_BY_SESSION.keys())
        }
    }


@router.get("/api/cbt/phq8-questions/{session_number}", tags=["CBT Chatbot"])
async def get_phq8_questions(session_number: int):
    """Get PHQ-8 questions for a specific session"""
    if session_number not in PHQ8_QUESTIONS_BY_SESSION:
        raise HTTPException(
            status_code=404,
            detail=f"PHQ-8 questions not available for session {session_number}"
        )
    
    return {
        "success": True,
        "data": {
            "session_number": session_number,
            "questions": PHQ8_QUESTIONS_BY_SESSION[session_number]
        }
    }

