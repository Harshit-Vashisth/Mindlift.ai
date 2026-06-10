import { recordMood } from "@/lib/mood";
import { consolidate, continuityPrefix } from "@/lib/memory";

export interface MentalHealthQA {
  id: string;
  question: string;
  response: string;
  category: string;
}

export const mentalHealthQAData: MentalHealthQA[] = [
  {
    id: "depression-symptoms",
    question: "I've been feeling sad and hopeless lately",
    response: "I understand you're going through a difficult time. Feeling sad and hopeless can be symptoms of depression. It's important to recognize these feelings and know that help is available. Let's explore what you've been experiencing - have these feelings been persistent for more than two weeks? Are there specific triggers or situations that make you feel worse?\n\nFor comprehensive support, I recommend connecting with a licensed mental health counselor who can provide personalized therapy and treatment options.",
    category: "Depression"
  },
  {
    id: "sleep-problems",
    question: "I've been having trouble sleeping",
    response: "Sleep disturbances are very common with depression and can significantly impact your wellbeing. This might include difficulty falling asleep, staying asleep, or sleeping too much. Sleep problems can worsen depression symptoms, creating a cycle that's hard to break.\n\nConsider connecting with a mental health counselor who specializes in sleep disorders and depression. They can help you develop healthy sleep habits and address underlying emotional concerns.",
    category: "Sleep Issues"
  },
  {
    id: "loss-of-interest",
    question: "I've lost interest in things I used to enjoy",
    response: "Losing interest in activities you once enjoyed (anhedonia) is a core symptom of depression. This can make it feel like nothing matters anymore, which is incredibly distressing. It's important to remember that this is a symptom of depression, not a personal failing.\n\nA depression counselor can help you gradually re-engage with activities and find new sources of meaning and pleasure. Cognitive behavioral therapy and other evidence-based treatments can be very effective for this.",
    category: "Depression"
  },
  {
    id: "anxiety-depression",
    question: "I've been feeling anxious and worried",
    response: "Anxiety and depression often occur together, creating a complex experience. You might feel worried about things that didn't bother you before, have racing thoughts, or feel tense and on edge. This combination can be particularly challenging to manage alone.\n\nA mental health counselor can help you understand the relationship between your anxiety and depression, and develop coping strategies for both. Treatment approaches like CBT and mindfulness can address both conditions effectively.",
    category: "Anxiety"
  },
  {
    id: "energy-fatigue",
    question: "I feel tired all the time, even after sleeping",
    response: "Persistent fatigue and low energy are hallmark symptoms of depression. This isn't just regular tiredness - it's a deep exhaustion that can make even simple tasks feel overwhelming. It can affect your ability to work, socialize, and take care of yourself.\n\nA depression counselor can help you understand the physical and emotional aspects of fatigue in depression, and work with you to gradually increase your energy levels through targeted interventions.",
    category: "Depression"
  },
  {
    id: "concentration-issues",
    question: "I can't focus or concentrate on anything",
    response: "Difficulty concentrating and making decisions is very common with depression. Your mind might feel foggy or blank, making it hard to complete tasks, remember things, or think clearly. This cognitive symptom can significantly impact your daily functioning.\n\nA mental health counselor can help you understand and address these cognitive symptoms of depression. Strategies like cognitive exercises, stress management, and therapy can improve your concentration over time.",
    category: "Depression"
  },
  {
    id: "appetite-changes",
    question: "My appetite has changed - I'm eating too much or too little",
    response: "Changes in appetite are common with depression. Some people lose their appetite and struggle to eat, while others eat more than usual, especially comfort foods. These changes can affect your energy, mood, and overall health.\n\nA depression counselor can help you understand the relationship between your mood and eating patterns, and develop healthy strategies to manage both your emotional and physical wellbeing.",
    category: "Depression"
  },
  {
    id: "self-worth",
    question: "I feel worthless and like I'm a burden to others",
    response: "These feelings of worthlessness and self-blame are painful symptoms of depression, not reflections of reality. Depression can distort your thinking and make you feel like you're a burden, even when people care about you. These thoughts are part of the depression, not who you are.\n\nA depression counselor can help you challenge these negative thought patterns and rebuild your self-esteem. Therapy can help you develop a more compassionate and realistic view of yourself.",
    category: "Depression"
  },
  {
    id: "suicidal-thoughts",
    question: "I've been having thoughts of hurting myself",
    response: "If you're having thoughts of self-harm or suicide, please reach out for immediate help:\n\n- **988 Suicide & Crisis Lifeline**: Call or text 988\n- **Crisis Text Line**: Text HOME to 741741\n- **911**: If you're in immediate danger\n\nThese thoughts are serious symptoms of depression that require professional intervention. A mental health counselor or crisis service can provide immediate support and help you develop a safety plan. You don't have to face this alone.",
    category: "Crisis Support"
  },
  {
    id: "social-withdrawal",
    question: "I've been isolating myself from friends and family",
    response: "Social withdrawal is a common response to depression. You might feel like you don't have the energy to socialize, or worry that others won't understand. However, isolation can worsen depression symptoms, creating a cycle that's hard to break.\n\nA depression counselor can help you understand why you're withdrawing and gradually help you reconnect with supportive relationships. They can also help you communicate your needs to loved ones who want to help.",
    category: "Depression"
  },
  {
    id: "getting-help",
    question: "How do I know if I need professional help for depression?",
    response: "Consider seeking professional help if you've been experiencing multiple symptoms of depression (like persistent sadness, loss of interest, sleep problems, fatigue, difficulty concentrating) for more than two weeks, and these symptoms are interfering with your daily life, work, or relationships.\n\nIf you're having thoughts of self-harm or suicide, seek immediate professional help. A licensed mental health counselor can assess your symptoms and develop a treatment plan tailored to your needs.",
    category: "Getting Help"
  },
  {
    id: "therapy-options",
    question: "What kind of therapy helps with depression?",
    response: "Several evidence-based therapies are effective for depression:\n\n- **Cognitive Behavioral Therapy (CBT)**: Helps identify and change negative thought patterns\n- **Interpersonal Therapy**: Focuses on relationships and social functioning\n- **Mindfulness-Based Therapy**: Teaches present-moment awareness and acceptance\n- **Dialectical Behavior Therapy (DBT)**: Helps with emotional regulation\n\nA depression counselor can help determine which approach might work best for you based on your specific symptoms and needs.",
    category: "Treatment Options"
  }
];

export interface ConversationContext {
  role: 'user' | 'assistant';
  content: string;
}

// Interface for API response with quick summary
interface APIResponse {
  answer: string;
  source?: string; // 'main' | 'groq' — which provider produced the answer
  quick_summary?: {
    overview: string;
    action_points: string[];
  };
}

// To keep token usage bounded, only the most recent turns are sent verbatim;
// everything older is collapsed into one short summary line. This is what
// actually shrinks the per-request payload as a conversation grows.
const RECENT_TURNS = 4; // keep the last 2 Q&A pairs in full; summarize older ones

function summarizeOlderTurns(older: ConversationContext[]): string {
  const userLines = older
    .filter((m) => m.role === 'user')
    .map((m) => m.content.replace(/\s+/g, ' ').trim())
    .filter(Boolean);
  const joined = userLines.slice(-8).join('; ');
  return joined.length > 400 ? joined.slice(0, 400) + '…' : joined;
}

export function compressHistory(history: ConversationContext[]): ConversationContext[] {
  if (history.length <= RECENT_TURNS) return history;
  const older = history.slice(0, history.length - RECENT_TURNS);
  const recent = history.slice(-RECENT_TURNS);
  const summary = summarizeOlderTurns(older);
  if (!summary) return recent;
  // One compact user/assistant pair stands in for all the older turns, keeping
  // role alternation intact for the backend.
  return [
    { role: 'user', content: `[Summary of earlier in this conversation — the user shared: ${summary}]` },
    { role: 'assistant', content: "Thanks for sharing all that earlier — I remember, and I'm still here with you." },
    ...recent,
  ];
}

// External API integration for AI responses with conversation context
export async function callExternalQAAPI(
  userMessage: string,
  conversationHistory: ConversationContext[] = [],
  userId?: string
): Promise<APIResponse> {
  // Point at the MindLift cloudflare backend (orchestrator). Override via
  // .env: VITE_API_BASE_URL / VITE_API_TOKEN (so the tunnel URL can change
  // without editing code).
  const API_BASE_URL = (import.meta as any).env?.VITE_API_BASE_URL
    || 'https://bc16f80c619bb0.lhr.life';
  const API_TOKEN = (import.meta as any).env?.VITE_API_TOKEN
    || '';

  console.log('🚀 ATTEMPTING EXTERNAL API CALL');
  console.log('📝 Question:', userMessage);
  console.log('📚 Context (previous Q&As):', conversationHistory.length / 2, 'pairs');
  // The browser calls our same-origin server proxy, NOT the backend directly.
  // The proxy adds the token and routes to the main backend (or Groq fallback).
  console.log('🔗 API Endpoint (proxied): /api/ai/chat');

  try {
    // Build chat history string from conversation history
    const chatHistoryLines: string[] = [];
    conversationHistory.forEach((msg) => {
      if (msg.role === 'user') {
        chatHistoryLines.push(`User: ${msg.content}`);
      } else if (msg.role === 'assistant') {
        chatHistoryLines.push(`Assistant: ${msg.content}`);
      }
    });
    const chatHistory = chatHistoryLines.join('\n');

    // Determine session number based on conversation length (1-12 sessions)
    const sessionNumber = Math.min(Math.floor(conversationHistory.length / 10) + 1, 12);
    
    // Determine session phase based on conversation progress
    let sessionPhase = 'start';
    if (conversationHistory.length > 5) {
      sessionPhase = 'middle';
    }
    if (conversationHistory.length > 15) {
      sessionPhase = 'end';
    }

    // The MindLift orchestrator expects { user_message, history:[{role,content}] }.
    // conversationHistory is already in that shape (ConversationContext).
    void chatHistory; void sessionPhase; // kept for logging compat

    // On the FIRST message of a session, prepend the previous session's summary
    // so the counselor remembers the user (does not affect what's shown in the UI).
    let outgoingMessage = userMessage;
    if (conversationHistory.length === 0) {
      const prefix = continuityPrefix();
      if (prefix) {
        outgoingMessage = prefix + userMessage;
        console.log('🧠 Injected previous-session summary into first message');
      }
    }

    // Compress older turns into a summary so the payload stays small as the
    // conversation grows (only the last few pairs are sent in full).
    const compressedHistory = compressHistory(conversationHistory);
    console.log(
      `🗜️ History compressed: ${conversationHistory.length} → ${compressedHistory.length} turns`
    );

    const requestBody = {
      user_message: outgoingMessage,
      history: compressedHistory,
      userId, // server deducts 1 token per message for this user
      session_number: sessionNumber, // which of the 12 CBT sessions/days this is
    };

    console.log('📤 Request Body:', JSON.stringify(requestBody, null, 2));

    // Call our OWN Express server (same origin -> no CORS). It proxies to the
    // cloudflare backend and adds the token server-side.
    void API_BASE_URL; void API_TOKEN; // now handled by the server proxy
    const response = await fetch(`/api/ai/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
      },
      body: JSON.stringify(requestBody),
    });

    console.log('📡 Response Status:', response.status);
    console.log('📡 Response OK:', response.ok);

    // Out of tokens: surface a typed error so the caller does NOT fall back to a
    // free local answer — the user must add tokens to continue.
    if (response.status === 402) {
      const info = await response.json().catch(() => ({}));
      const err: any = new Error(info?.message || 'You have run out of tokens.');
      err.code = 'INSUFFICIENT_TOKENS';
      err.tokens = info?.tokens ?? 0;
      throw err;
    }

    if (!response.ok) {
      const errorText = await response.text();
      console.error('❌ API Error Response:', errorText);
      console.error('❌ Response Status:', response.status);
      console.error('❌ Response Headers:', Object.fromEntries(response.headers.entries()));
      throw new Error(`API response not ok: ${response.status} - ${errorText}`);
    }

    const responseText = await response.text();
    console.log('📥 Raw Response Text:', responseText.substring(0, 500));
    
    let data;
    try {
      data = JSON.parse(responseText);
    } catch (parseError) {
      console.error('❌ Failed to parse JSON response:', parseError);
      console.error('❌ Response text:', responseText);
      throw new Error(`Invalid JSON response: ${responseText.substring(0, 200)}`);
    }
    
    console.log('✅ API Response Data:', JSON.stringify(data, null, 2));

    // Extract the answer from the API response
    // The API returns: {"success":true,"reply":"...","is_phq8_question":false,"session_number":1,"session_phase":"start"}
    let answer = '';
    let quick_summary: { overview: string; action_points: string[] } | undefined = undefined;

    console.log('🔍 Parsing API response structure...');
    console.log('🔍 Response keys:', Object.keys(data));
    console.log('🔍 data.success:', data.success);
    console.log('🔍 data.reply exists:', !!data.reply);
    console.log('🔍 data.reply type:', typeof data.reply);
    console.log('🔍 data.reply value:', data.reply);

    // Check for reply field first (primary response from /chat endpoint)
    if (data.reply && typeof data.reply === 'string') {
      answer = data.reply.trim();
      console.log('✅ Found reply in data.reply:', answer.substring(0, 100));
    } else if (data.success === false) {
      console.error('❌ API returned success: false');
      throw new Error(`API returned error: ${data.message || 'Unknown error'}`);
    } else if (data.message && typeof data.message === 'string') {
      answer = data.message.trim();
      console.log('✅ Found reply in data.message');
    } else if (data.response && typeof data.response === 'string') {
      answer = data.response.trim();
      console.log('✅ Found reply in data.response');
    } else if (data.answer && typeof data.answer === 'string') {
      answer = data.answer.trim();
      console.log('✅ Found reply in data.answer');
    } else if (data.data && data.data.reply) {
      answer = data.data.reply.trim();
      console.log('✅ Found reply in data.data.reply');
    }

    if (!answer || answer.trim() === '') {
      console.error('❌ No answer found in API response');
      console.error('❌ Full response data:', JSON.stringify(data, null, 2));
      console.error('❌ Response structure:', {
        hasReply: !!data.reply,
        hasMessage: !!data.message,
        hasResponse: !!data.response,
        hasAnswer: !!data.answer,
        success: data.success,
        keys: Object.keys(data)
      });
      throw new Error('No valid reply found in API response. Response: ' + JSON.stringify(data));
    }

    // Record a wellness/mood data point for the Progress page. The backend's
    // depression assessment + sentiment live in data.data (orchestrator shape).
    try {
      const moodSource = (data && data.data) ? data.data : data;
      recordMood(moodSource, userMessage);

      // Consolidate the conversation into session memory every 3 user messages.
      const userCount = conversationHistory.filter(m => m.role === 'user').length + 1;
      if (userCount % 3 === 0) {
        const full = [
          ...conversationHistory,
          { role: 'user', content: userMessage },
          { role: 'assistant', content: answer },
        ];
        const severity = moodSource?.depression_score?.severity;
        consolidate(full as any, severity);
        console.log(`🧠 Consolidated session memory at ${userCount} messages`);
      }
    } catch (e) {
      console.warn('Mood/memory tracking skipped:', e);
    }

    console.log('✅ EXTERNAL API SUCCESS - Answer length:', answer.length);
    console.log('✅ Full answer from API:', answer);

    return { answer, quick_summary, source: data.source || 'main' };

  } catch (error: any) {
    console.error('❌ EXTERNAL API FAILED:', error);
    console.error('❌ Error details:', {
      name: error.name,
      message: error.message,
      stack: error.stack
    });
    throw error; // Re-throw to allow fallback handling
  }
}

// Fallback function using local Q&A data
export function generateLocalAIResponse(userMessage: string): string {
  const lowerMessage = userMessage.toLowerCase();
  
  // Improved keyword matching for better accuracy
  const match = mentalHealthQAData.find(qa => {
    // Direct keyword matches with better specificity
    if (lowerMessage.includes('sad') && (lowerMessage.includes('hopeless') || lowerMessage.includes('down'))) return qa.id === 'depression-symptoms';
    if (lowerMessage.includes('sleep') && (lowerMessage.includes('trouble') || lowerMessage.includes('difficulty'))) return qa.id === 'sleep-problems';
    if (lowerMessage.includes('interest') && (lowerMessage.includes('lost') || lowerMessage.includes('enjoy'))) return qa.id === 'loss-of-interest';
    if (lowerMessage.includes('anxious') || lowerMessage.includes('worried')) return qa.id === 'anxiety-depression';
    if (lowerMessage.includes('tired') || lowerMessage.includes('fatigue') || lowerMessage.includes('energy')) return qa.id === 'energy-fatigue';
    if (lowerMessage.includes('concentrate') || lowerMessage.includes('focus')) return qa.id === 'concentration-issues';
    if (lowerMessage.includes('appetite') || lowerMessage.includes('eating')) return qa.id === 'appetite-changes';
    if (lowerMessage.includes('worthless') || lowerMessage.includes('burden')) return qa.id === 'self-worth';
    if (lowerMessage.includes('hurt') || lowerMessage.includes('suicide') || lowerMessage.includes('self-harm')) return qa.id === 'suicidal-thoughts';
    if (lowerMessage.includes('isolat') || lowerMessage.includes('withdraw')) return qa.id === 'social-withdrawal';
    if (lowerMessage.includes('help') && lowerMessage.includes('professional')) return qa.id === 'getting-help';
    if (lowerMessage.includes('therapy') || lowerMessage.includes('treatment')) return qa.id === 'therapy-options';
    
    return false;
  });
  
  if (match) {
    return match.response;
  }
  
  return "I understand you're seeking support for your mental health. It sounds like you might be experiencing symptoms of depression. I'm here to listen and help you find the resources you need. Would you like to share more about what you've been going through? For comprehensive support, I recommend connecting with a licensed mental health counselor who can provide personalized care.";
}

export interface StructuredResponse {
  summary: string;
  details: string;
  format: 'original' | 'structured';
  quick_summary?: {
    overview: string;
    action_points: string[];
  };
}

// Main AI response function with external API integration and fallback
export async function generateAIResponse(
  userMessage: string,
  conversationHistory: ConversationContext[] = [],
  conversationNumber: number = 1,
  userId?: string
): Promise<{ answer: string; source: string }> {
  console.log('🔄 GENERATE AI RESPONSE CALLED');
  console.log('💬 User Message:', userMessage);
  console.log('📚 Conversation History:', conversationHistory.length, 'messages');
  console.log('🔢 Conversation Number:', conversationNumber);

  try {
    console.log('⏳ Trying external API first...');
    // First, try the external API with conversation context
    const externalResponse = await callExternalQAAPI(userMessage, conversationHistory, userId);
    console.log('✅ USING EXTERNAL API RESPONSE');
    console.log('✅ Response:', externalResponse.answer.substring(0, 100) + '...');

    return { answer: externalResponse.answer, source: externalResponse.source || 'main' };
  } catch (error: any) {
    // Out of tokens is NOT a backend failure — do not mask it with a free local
    // answer. Propagate so the UI can prompt the user to add tokens.
    if (error?.code === 'INSUFFICIENT_TOKENS') {
      console.warn('🪙 Insufficient tokens — blocking reply.');
      throw error;
    }
    console.error('❌ EXTERNAL API CALL FAILED');
    console.error('❌ Error type:', error.constructor.name);
    console.error('❌ Error message:', error.message);
    console.error('❌ Error stack:', error.stack);
    console.log('⚠️ External API failed, falling back to local responses');
    
    // Show user-friendly error message in console
    console.warn('💡 TIP: Check browser console for detailed API error information');
    console.warn('💡 TIP: Verify ngrok URL is accessible and API is running');
    console.warn('💡 TIP: API URL:', 'https://superaverage-jeanette-unintelligibly.ngrok-free.dev/chat');
    
    // Fallback to local Q&A system
    const localResponse = generateLocalAIResponse(userMessage);
    console.log('📋 USING LOCAL FALLBACK RESPONSE');

    // Still record a wellness point (derived from the user's message) so the
    // Progress graph keeps tracking even when no backend answered.
    try {
      recordMood(null, userMessage);
    } catch (e) {
      console.warn('Mood tracking skipped (local fallback):', e);
    }

    return { answer: localResponse, source: 'local' };
  }
}

// Helper function to create structured response with summary and details
function createStructuredResponse(
  fullResponse: string,
  question: string,
  quick_summary?: { overview: string; action_points: string[] }
): StructuredResponse {
  // Use OpenAI-generated overview as summary if available, otherwise extract first sentence
  let summary: string;

  if (quick_summary && quick_summary.overview) {
    // Use OpenAI-generated overview as the summary
    summary = quick_summary.overview;
  } else {
    // Fallback: Extract first sentence as summary
    const sentences = fullResponse.split('. ');
    summary = sentences[0] + (sentences.length > 1 ? '.' : '');
  }

  // Rest is details (full response for expandable section)
  const details = fullResponse;

  return {
    summary,      // This will be the OpenAI overview if available
    details,      // Full response for "Show Detailed Extracted Data"
    format: 'structured',
    quick_summary  // Include OpenAI-generated quick summary for action points
  };
}

export const quickQuestions = [
  {
    icon: "💙",
    text: "Feeling sad and hopeless",
    question: "I've been feeling sad and hopeless lately"
  },
  {
    icon: "🌙", 
    text: "Sleep problems",
    question: "I've been having trouble sleeping"
  },
  {
    icon: "😔",
    text: "Loss of interest in activities", 
    question: "I've lost interest in things I used to enjoy"
  },
  {
    icon: "😰",
    text: "Anxiety and worry",
    question: "I've been feeling anxious and worried"
  },
  {
    icon: "💭",
    text: "Thoughts of self-harm",
    question: "I've been having thoughts of hurting myself"
  },
  {
    icon: "🔍",
    text: "Getting professional help",
    question: "How do I know if I need professional help for depression?"
  }
];

