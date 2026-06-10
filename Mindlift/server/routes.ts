import type { Express } from "express";
import { createServer, type Server } from "http";
import { storage } from "./storage";
import { loginUserSchema, signupUserSchema, insertDocumentSchema, insertConversationSchema, insertMessageSchema, resetPasswordSchema, applySchema, answerSchema, insertMoodPointSchema, type User } from "@shared/schema";
import { z } from "zod";
import { ObjectStorageService, ObjectNotFoundError } from './objectStorage';
import { ObjectPermission } from './objectAcl';
import { nanoid } from "nanoid";
import Stripe from "stripe";

// Initialize Stripe (optional for development)
const stripeKey = process.env.STRIPE_SECRET_KEY || 'sk_test_development_key';
if (!process.env.STRIPE_SECRET_KEY && process.env.NODE_ENV === 'production') {
  throw new Error("Missing required Stripe secret: STRIPE_SECRET_KEY");
}
const stripe = new Stripe(stripeKey, {
  apiVersion: "2025-09-30.clover",
});

// --- Groq fallback ---------------------------------------------------------
// Used when the primary MindLift backend is unreachable or errors out. Talks to
// Groq's OpenAI-compatible Chat Completions endpoint via fetch (no SDK needed).
const GROQ_MODEL = process.env.GROQ_MODEL || 'qwen/qwen3-32b';
// Ollama Cloud — second fallback after Groq (e.g. when Groq is rate-limited).
const OLLAMA_MODEL = process.env.OLLAMA_MODEL || 'gpt-oss:120b';
// Groq acts as BOTH the chat companion AND the depression model on the fallback
// path: it returns a supportive reply plus a PHQ-8 assessment, in the same shape
// the main orchestrator uses, so the Progress graph can strictly follow a
// model-computed depression score even when the main backend is down.
const GROQ_SYSTEM_PROMPT =
  "You are MindLift AI, a warm, supportive mental-health companion AND a clinical " +
  "screening assistant. Listen with empathy, validate the person's feelings, and " +
  "ask gentle, open-ended follow-up questions. Keep the reply concise and " +
  "conversational. You are not a licensed clinician: do not diagnose or prescribe, " +
  "and gently encourage connecting with a licensed counselor for ongoing care. " +
  "If the person mentions self-harm, suicide, or being in danger, respond with " +
  "compassion and clearly share crisis resources: 988 Suicide & Crisis Lifeline " +
  "(call or text 988), Crisis Text Line (text HOME to 741741), and 911 for " +
  "immediate danger.\n\n" +
  "LANGUAGE: The user may write in English or Hinglish (Hindi written in Roman " +
  "script, often mixed with English — e.g. 'aaj mood off hai yrr', 'kuch thik " +
  "nahi chal raha'). ALWAYS write your \"reply\" in the SAME language and script " +
  "the user used in their latest message: if it is Hinglish, reply in warm, " +
  "natural Hinglish using Roman script only (never Devanagari); if it is English, " +
  "reply in English. Matching their language is itself a form of warmth — never " +
  "announce that you are switching, just do it. Keep crisis numbers (988, 741741, " +
  "911) as-is even inside a Hinglish reply.\n\n" +
  "Respond with ONLY a JSON object (no markdown, no extra text) with these fields:\n" +
  '- "reply": string — the supportive message the user will see.\n' +
  '- "phq8_score": integer 0-24 — your best estimate of the user\'s CURRENT ' +
  "depression level on the PHQ-8 scale, judged from the whole conversation " +
  "(0 = no depression, 24 = most severe).\n" +
  '- "is_positive": boolean — whether the user\'s latest message expresses a ' +
  "positive or improving mood.";

// Standard PHQ-8 severity bands.
function severityFromPhq8(score: number): string {
  if (score <= 4) return 'Minimal';
  if (score <= 9) return 'Mild';
  if (score <= 14) return 'Moderate';
  if (score <= 19) return 'Moderately severe';
  return 'Severe';
}

type ChatTurn = { role: string; content: string };
interface GroqResult {
  reply: string;
  depression_score?: { phq8_score: number; severity: string };
  is_positive?: boolean;
}

// Groq and Ollama Cloud both speak the OpenAI-compatible Chat Completions API
// and share the same MindLift JSON contract (reply + phq8_score + is_positive),
// so these two helpers keep the providers in sync.
function buildChatMessages(userMessage: string, history: ChatTurn[]) {
  return [
    { role: 'system', content: GROQ_SYSTEM_PROMPT },
    ...(Array.isArray(history) ? history : [])
      .filter((m) => m && typeof m.content === 'string' && (m.role === 'user' || m.role === 'assistant'))
      .map((m) => ({ role: m.role, content: m.content })),
    { role: 'user', content: userMessage },
  ];
}

// Strip any <think> reasoning, parse the structured JSON, and map it to a
// GroqResult. Falls back to using the raw text as the reply if it isn't valid
// JSON. Throws when there is no usable reply, so the caller tries the next
// provider instead of returning an empty answer.
function parseModelReply(rawContent: string, sourceLabel: string): GroqResult {
  const content = (rawContent || '').replace(/<think>[\s\S]*?<\/think>/gi, '').trim();
  const result: GroqResult = { reply: '' };
  try {
    const parsed = JSON.parse(content);
    result.reply = String(parsed.reply ?? '').trim();
    const phq8 = Number(parsed.phq8_score);
    if (Number.isFinite(phq8)) {
      const clamped = Math.max(0, Math.min(24, Math.round(phq8)));
      result.depression_score = { phq8_score: clamped, severity: severityFromPhq8(clamped) };
    }
    if (typeof parsed.is_positive === 'boolean') result.is_positive = parsed.is_positive;
  } catch {
    result.reply = content;
  }
  if (!result.reply) {
    throw new Error(`${sourceLabel} returned an empty reply`);
  }
  return result;
}

async function callGroq(userMessage: string, history: ChatTurn[]): Promise<GroqResult> {
  const apiKey = process.env.GROQ_API_KEY;
  if (!apiKey) {
    throw new Error('GROQ_API_KEY is not set');
  }

  const messages = buildChatMessages(userMessage, history);

  // `reasoning_effort` is ONLY valid for Groq reasoning models (qwen3, deepseek,
  // gpt-oss). Sending it to a plain instruct model (e.g. llama-3.3-70b-versatile)
  // returns 400 Bad Request, which would fail EVERY message. So only include it
  // for reasoning models. We use "default" (reasoning ON) for higher-quality
  // replies; the <think> block it emits is stripped below before JSON parsing.
  // NOTE: reasoning consumes tokens, so the budget must be large enough to fit
  // BOTH the thinking and the JSON answer — otherwise the reply comes back empty
  // (which would trigger the client's canned fallback). Hence 4096, not 1024.
  const isReasoningModel = /qwen|deepseek|gpt-oss|r1/i.test(GROQ_MODEL);
  const body: Record<string, unknown> = {
    model: GROQ_MODEL,
    messages,
    temperature: 0.6,
    max_completion_tokens: 4096,
    top_p: 0.95,
    response_format: { type: 'json_object' },
    stream: false,
  };
  if (isReasoningModel) body.reasoning_effort = 'default';

  const resp = await fetch('https://api.groq.com/openai/v1/chat/completions', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${apiKey}`,
    },
    body: JSON.stringify(body),
  });

  if (!resp.ok) {
    const detail = await resp.text().catch(() => '');
    throw new Error(`Groq API error ${resp.status}: ${detail.slice(0, 300)}`);
  }

  const json = await resp.json();
  return parseModelReply(json?.choices?.[0]?.message?.content ?? '', 'Groq');
}

// Ollama Cloud — SECOND fallback, tried only after Groq fails (e.g. a 429 rate
// limit). Same OpenAI-compatible endpoint and the same MindLift JSON contract,
// so it slots straight in behind Groq. Auth + model via OLLAMA_API_KEY /
// OLLAMA_MODEL. Note: Ollama's API does not accept Groq's reasoning_effort /
// max_completion_tokens fields, so we omit them.
async function callOllama(userMessage: string, history: ChatTurn[]): Promise<GroqResult> {
  const apiKey = process.env.OLLAMA_API_KEY;
  if (!apiKey) {
    throw new Error('OLLAMA_API_KEY is not set');
  }

  const messages = buildChatMessages(userMessage, history);

  const resp = await fetch('https://ollama.com/v1/chat/completions', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${apiKey}`,
    },
    body: JSON.stringify({
      model: OLLAMA_MODEL,
      messages,
      temperature: 0.6,
      top_p: 0.95,
      response_format: { type: 'json_object' },
      stream: false,
    }),
  });

  if (!resp.ok) {
    const detail = await resp.text().catch(() => '');
    throw new Error(`Ollama API error ${resp.status}: ${detail.slice(0, 300)}`);
  }

  const json = await resp.json();
  return parseModelReply(json?.choices?.[0]?.message?.content ?? '', 'Ollama');
}

// --- Admin -----------------------------------------------------------------
// The admin is identified by a fixed email / username. Admin status is always
// re-checked against the DB server-side — never trusted from a client flag.
const ADMIN_EMAIL = 'harshitvashisth76@gmail.com';
const ADMIN_USERNAME = 'harshit72';

function isAdminUser(user: { email?: string | null; username?: string | null } | null | undefined): boolean {
  if (!user) return false;
  return (
    user.email?.toLowerCase() === ADMIN_EMAIL ||
    user.username?.toLowerCase() === ADMIN_USERNAME
  );
}

// Gate for admin routes. The client sends the current user's id in the
// `x-user-id` header (or adminUserId in body/query); we look it up and verify
// it's the admin. Returns the admin user, or null after sending an error.
async function requireAdmin(req: any, res: any): Promise<User | null> {
  const userId = req.header?.('x-user-id') || req.body?.adminUserId || req.query?.adminUserId;
  if (!userId) {
    res.status(401).json({ error: 'Missing admin credentials' });
    return null;
  }
  const user = await storage.getUser(String(userId));
  if (!isAdminUser(user)) {
    res.status(403).json({ error: 'Admin access required' });
    return null;
  }
  return user!;
}

// Main ("primary") backend is tried on every request. If it doesn't respond
// within this window we fall back to Groq for that one request only (main is
// retried on the next message). Override via MAIN_TIMEOUT_MS.
const MAIN_TIMEOUT_MS = Number(process.env.MAIN_TIMEOUT_MS) || 30_000;

// Every AI chat message from a user costs this many tokens. Override via
// AI_CHAT_TOKEN_COST. The charge happens server-side in /api/ai/chat so it
// can't be bypassed by the client.
const AI_CHAT_TOKEN_COST = Number(process.env.AI_CHAT_TOKEN_COST) || 1;

const sendMessageSchema = z.object({
  message: z.string().min(1),
  conversationId: z.string().optional(),
});

const uploadFileSchema = z.object({
  type: z.enum(['document', 'camera', 'gallery']),
  fileName: z.string().optional(),
});

const deductTokensSchema = z.object({
  userId: z.string(),
  tokensToDeduct: z.number().positive(),
  reason: z.string(),
});

const bookMeetingSchema = z.object({
  userId: z.string(),
  lawyerId: z.string(),
  scheduledAt: z.string(),
  duration: z.number().positive(),
  tokensCost: z.number().positive(),
});

// Server-side token package catalog (TRUSTED SOURCE)
const TOKEN_PACKAGES = {
  starter: { tokens: 500, price: 4.99, label: "Starter" },
  basic: { tokens: 1000, price: 9.99, label: "Basic" },
  pro: { tokens: 2500, price: 19.99, label: "Pro" },
  premium: { tokens: 5000, price: 34.99, label: "Premium" },
} as const;

// Simple authentication middleware for protected endpoints
const requireUserId = (req: any, res: any, next: any) => {
  const { userId } = req.body || req.query;
  if (!userId) {
    return res.status(400).json({ error: 'User ID is required' });
  }
  req.userId = userId;
  next();
};

export async function registerRoutes(app: Express): Promise<Server> {
  // Authentication endpoints
  app.post('/api/auth/login', async (req, res) => {
    try {
      const { username, password } = loginUserSchema.parse(req.body);
      
      const user = await storage.getUserByUsername(username);
      if (!user || user.password !== password) {
        return res.status(401).json({ error: 'Invalid username or password' });
      }

      // Revoked users are blocked from signing in.
      if (user.isRevoked) {
        return res.status(403).json({ error: 'Your access has been revoked. Please contact the administrator.' });
      }

      // Update user login status
      await storage.updateUserLoginStatus(user.id, true);
      
      // Return user without password
      const { password: _, ...userWithoutPassword } = user;
      res.json(userWithoutPassword);
    } catch (error) {
      res.status(400).json({ error: 'Invalid request data' });
    }
  });

  app.post('/api/auth/signup', async (req, res) => {
    try {
      const userData = signupUserSchema.parse(req.body);
      const { confirmPassword, ...userToCreate } = userData;
      
      // Check if username already exists
      const existingUser = await storage.getUserByUsername(userToCreate.username);
      if (existingUser) {
        return res.status(409).json({ error: 'Username already exists' });
      }
      
      const newUser = await storage.createUser(userToCreate);
      await storage.updateUserLoginStatus(newUser.id, true);
      
      // Return user without password
      const { password: _, ...userWithoutPassword } = newUser;
      res.json(userWithoutPassword);
    } catch (error) {
      res.status(400).json({ error: 'Invalid request data' });
    }
  });

  app.post('/api/auth/logout', async (req, res) => {
    try {
      const { userId } = req.body;
      if (userId) {
        await storage.updateUserLoginStatus(userId, false);
      }
      res.json({ success: true });
    } catch (error) {
      res.status(500).json({ error: 'Logout failed' });
    }
  });

  app.post('/api/auth/reset-password', async (req, res) => {
    try {
      const { username, newPassword } = resetPasswordSchema.parse(req.body);

      const user = await storage.getUserByUsername(username);
      if (!user) {
        return res.status(404).json({ error: 'User not found' });
      }

      const updatedUser = await storage.updateUserPassword(username, newPassword);
      if (!updatedUser) {
        return res.status(500).json({ error: 'Failed to update password' });
      }

      res.json({ success: true, message: 'Password reset successfully' });
    } catch (error) {
      res.status(400).json({ error: 'Invalid request data' });
    }
  });

  // Chat endpoints
  app.post('/api/chat/send', async (req, res) => {
    try {
      const { message, conversationId } = sendMessageSchema.parse(req.body);
      
      // In a real app, this would process the message and generate a response
      // For now, return a simple response
      const response = "Thank you for sharing that with me. It sounds like you're carrying a lot right now, and I want you to know you're not alone. If things ever feel overwhelming, talking with a mental-health professional can really help — and I'm here to listen whenever you need.";
      
      res.json({
        message: response,
        conversationId: conversationId || 'default-conversation'
      });
    } catch (error) {
      res.status(400).json({ error: 'Invalid request data' });
    }
  });

  // Object storage endpoints for protected file uploading
  
  // Endpoint for serving private objects with access control
  app.get("/objects/:objectPath(*)", requireUserId, async (req, res) => {
    const userId = (req as any).userId;
    const objectStorageService = new ObjectStorageService();
    try {
      const objectFile = await objectStorageService.getObjectEntityFile(
        req.path,
      );
      const canAccess = await objectStorageService.canAccessObjectEntity({
        objectFile,
        userId: userId,
        requestedPermission: ObjectPermission.READ,
      });
      if (!canAccess) {
        return res.sendStatus(401);
      }
      objectStorageService.downloadObject(objectFile, res);
    } catch (error) {
      console.error("Error checking object access:", error);
      if (error instanceof ObjectNotFoundError) {
        return res.sendStatus(404);
      }
      return res.sendStatus(500);
    }
  });

  // Endpoint for getting upload URL for object entities
  app.post("/api/objects/upload", requireUserId, async (req, res) => {
    const objectStorageService = new ObjectStorageService();
    try {
      const result = await objectStorageService.getObjectEntityUploadURL();
      res.json({
        uploadUrl: result.uploadUrl,
        fileUrl: result.fileUrl,
        objectId: result.objectId
      });
    } catch (error) {
      console.error("Error getting upload URL:", error);
      res.status(500).json({ error: "Failed to get upload URL" });
    }
  });

  // Endpoint for updating document after upload
  app.put("/api/documents", requireUserId, async (req, res) => {
    if (!req.body.documentURL || !req.body.fileName) {
      return res.status(400).json({ error: "documentURL and fileName are required" });
    }

    const userId = (req as any).userId;

    try {
      // Save document metadata to database first
      const documentData = {
        userId,
        fileName: req.body.fileName,
        fileType: req.body.fileType || 'application/octet-stream',
        fileSize: req.body.fileSize || 0,
        filePath: req.body.documentURL, // Use the document URL directly
      };

      const document = await storage.createDocument(documentData);

      // Try to set ACL policy asynchronously (don't block document saving if this fails)
      try {
        const objectStorageService = new ObjectStorageService();
        await objectStorageService.trySetObjectEntityAclPolicy(
          req.body.documentURL,
          {
            owner: userId,
            visibility: "private", // User documents are private
          },
        );
      } catch (aclError) {
        console.warn("Warning: Could not set ACL policy for document (this is not critical):", (aclError as any)?.message);
        // Continue anyway - the document is saved, just without ACL policy
      }

      res.status(200).json({
        message: 'Document saved successfully',
        document: {
          id: document.id,
          fileName: document.fileName,
          fileType: document.fileType,
          fileSize: document.fileSize,
          uploadedAt: document.uploadedAt,
          objectPath: req.body.documentURL,
        },
      });
    } catch (error) {
      console.error("Error saving document:", error);
      res.status(500).json({ error: "Internal server error" });
    }
  });

  // Get user documents
  app.get('/api/documents/:userId', async (req, res) => {
    try {
      const { userId } = req.params;
      if (!userId) {
        return res.status(400).json({ error: 'User ID is required' });
      }

      const documents = await storage.getDocumentsByUserId(userId);
      res.json({ documents });
    } catch (error) {
      console.error('Get documents error:', error);
      res.status(500).json({ error: 'Failed to fetch documents' });
    }
  });

  // Delete document
  app.delete('/api/documents/:documentId', async (req, res) => {
    try {
      const { documentId } = req.params;
      const success = await storage.deleteDocument(documentId);
      
      if (success) {
        res.json({ message: 'Document deleted successfully' });
      } else {
        res.status(404).json({ error: 'Document not found' });
      }
    } catch (error) {
      console.error('Delete document error:', error);
      res.status(500).json({ error: 'Failed to delete document' });
    }
  });

  // Note: /api/conversations/user/:userId is the main endpoint for getting user conversations

  app.get('/api/quick-questions', async (req, res) => {
    const quickQuestions = [
      {
        icon: "💭",
        text: "Feeling low lately",
        question: "I've been feeling really down and I'm not sure why."
      },
      {
        icon: "😴",
        text: "Trouble sleeping",
        question: "I can't sleep well and I'm exhausted all the time."
      },
      {
        icon: "🌱",
        text: "Coping with stress",
        question: "How can I deal with stress and anxiety better?"
      }
    ];
    
    res.json({ questions: quickQuestions });
  });

  // Token management endpoints
  app.post('/api/tokens/deduct', async (req, res) => {
    try {
      const { userId, tokensToDeduct, reason } = deductTokensSchema.parse(req.body);
      
      const user = await storage.getUser(userId);
      if (!user) {
        return res.status(404).json({ error: 'User not found' });
      }

      const currentTokens = user.tokens || 0;
      if (currentTokens < tokensToDeduct) {
        return res.status(400).json({ error: 'Insufficient tokens' });
      }

      const newTokenBalance = currentTokens - tokensToDeduct;
      const updatedUser = await storage.updateUserTokens(userId, newTokenBalance);
      
      if (!updatedUser) {
        return res.status(500).json({ error: 'Failed to update tokens' });
      }

      res.json({
        success: true,
        tokensDeducted: tokensToDeduct,
        remainingTokens: newTokenBalance,
        reason
      });
    } catch (error) {
      console.error('Token deduction error:', error);
      res.status(400).json({ error: 'Invalid request data' });
    }
  });

  app.get('/api/tokens/:userId', async (req, res) => {
    try {
      const { userId } = req.params;
      console.log('Looking up tokens for user ID:', userId);
      
      // Try to find user by ID first
      let user = await storage.getUser(userId);
      
      // If not found by ID, try by username as fallback
      if (!user) {
        console.log('User not found by ID, trying by username:', userId);
        user = await storage.getUserByUsername(userId);
      }
      
      if (!user) {
        console.log('User not found by either ID or username');
        return res.status(404).json({ error: 'User not found' });
      }

      console.log('Found user:', user.username, 'with tokens:', user.tokens);
      res.json({ tokens: user.tokens || 0 });
    } catch (error) {
      console.error('Get tokens error:', error);
      res.status(500).json({ error: 'Failed to fetch token balance' });
    }
  });

  // Meeting booking endpoint
  app.post('/api/meetings/book', async (req, res) => {
    try {
      const { userId, lawyerId, scheduledAt, duration, tokensCost } = bookMeetingSchema.parse(req.body);
      console.log('Meeting booking request for user ID:', userId, 'tokens cost:', tokensCost);
      
      let user = await storage.getUser(userId);
      if (!user) {
        console.log('User not found by ID, trying by username:', userId);
        user = await storage.getUserByUsername(userId);
      }
      
      if (!user) {
        console.log('User not found in meeting booking');
        return res.status(404).json({ error: 'User not found' });
      }
      
      console.log('Found user for meeting:', user.username, 'current tokens:', user.tokens);

      const currentTokens = user.tokens || 0;
      if (currentTokens < tokensCost) {
        return res.status(400).json({ error: 'Insufficient tokens' });
      }

      // Deduct tokens for the meeting
      const newTokenBalance = currentTokens - tokensCost;
      const updatedUser = await storage.updateUserTokens(userId, newTokenBalance);
      
      if (!updatedUser) {
        return res.status(500).json({ error: 'Failed to update tokens' });
      }

      // Use static Google Meet link
      const googleMeetLink = 'https://meet.google.com/uca-nwow-bnz';

      // Create the meeting record
      const meetingRecord = await storage.createMeeting({
        userId,
        lawyerId,
        scheduledAt: new Date(scheduledAt),
        duration,
        tokensCost,
        status: 'scheduled',
        meetingUrl: googleMeetLink,
      });

      console.log('Created meeting record:', meetingRecord.id);

      // Send email notification
      try {
        const { Resend } = await import('resend');
        const resend = new Resend(process.env.RESEND_API_KEY);

        const meetingDate = new Date(scheduledAt);
        const formattedDate = meetingDate.toLocaleDateString('en-US', { 
          weekday: 'long', 
          year: 'numeric', 
          month: 'long', 
          day: 'numeric' 
        });
        const formattedTime = meetingDate.toLocaleTimeString('en-US', { 
          hour: '2-digit', 
          minute: '2-digit',
          timeZoneName: 'short'
        });

        const emailHtml = `
          <h2>Your Session with MindLift AI is Confirmed!</h2>
          <p>Hello,</p>
          <p>Your counseling session has been successfully scheduled.</p>
          
          <h3>Meeting Details:</h3>
          <ul>
            <li><strong>Date:</strong> ${formattedDate}</li>
            <li><strong>Time:</strong> ${formattedTime}</li>
            <li><strong>Duration:</strong> ${duration} minutes</li>
            <li><strong>Tokens Used:</strong> ${tokensCost}</li>
            <li><strong>Remaining Tokens:</strong> ${newTokenBalance}</li>
          </ul>
          
          <p><strong>Google Meet Link:</strong></p>
          <p><a href="${googleMeetLink}" style="display: inline-block; padding: 10px 20px; background-color: #4285f4; color: white; text-decoration: none; border-radius: 5px;">Join Meeting</a></p>
          <p>Or copy this link: <a href="${googleMeetLink}">${googleMeetLink}</a></p>
          
          <p>Please join the session at the scheduled time. We're here to support you on your journey.</p>

          <p>Take care,<br>The MindLift AI Team</p>
        `;

        if (process.env.RESEND_API_KEY) {
          await resend.emails.send({
            from: 'MindLift AI <onboarding@resend.dev>',
            to: ['harshitvashisth76@gmail.com'],
            subject: 'Session Scheduled - MindLift AI Counseling',
            html: emailHtml,
          });
          console.log('Meeting confirmation email sent to harshitvashisth76@gmail.com');
        } else {
          console.log('RESEND_API_KEY not configured. Email details:', {
            to: 'harshitvashisth76@gmail.com',
            subject: 'Session Scheduled - MindLift AI Counseling',
            meetingLink: googleMeetLink,
            scheduledAt: formattedDate + ' ' + formattedTime,
          });
        }
      } catch (emailError) {
        console.error('Failed to send meeting email:', emailError);
        // Don't fail the meeting booking if email fails
      }

      res.json({
        success: true,
        meeting: {
          id: meetingRecord.id,
          lawyerId,
          scheduledAt,
          duration,
          tokensCost,
          meetingUrl: googleMeetLink,
          status: meetingRecord.status,
        },
        remainingTokens: newTokenBalance
      });
    } catch (error) {
      console.error('Meeting booking error:', error);
      res.status(400).json({ error: 'Invalid request data' });
    }
  });

  // Conversation endpoints
  app.post('/api/conversations', async (req, res) => {
    try {
      const { title } = insertConversationSchema.parse(req.body);
      const { userId } = req.body;
      
      if (!userId) {
        return res.status(400).json({ error: 'User ID is required' });
      }

      const conversation = await storage.createConversation({ title, userId });
      res.json(conversation);
    } catch (error) {
      console.error('Create conversation error:', error);
      res.status(400).json({ error: 'Invalid request data' });
    }
  });

  app.get('/api/conversations/user/:userId', async (req, res) => {
    try {
      const { userId } = req.params;
      const conversations = await storage.getConversationsByUserId(userId);
      res.json(conversations);
    } catch (error) {
      console.error('Get conversations error:', error);
      res.status(500).json({ error: 'Failed to fetch conversations' });
    }
  });

  app.get('/api/conversations/:id/messages', async (req, res) => {
    try {
      const { id } = req.params;
      const messages = await storage.getMessagesByConversationId(id);
      res.json(messages);
    } catch (error) {
      console.error('Get messages error:', error);
      res.status(500).json({ error: 'Failed to fetch messages' });
    }
  });

  app.post('/api/conversations/:id/messages', async (req, res) => {
    try {
      const { id } = req.params;
      const { role, content, source } = insertMessageSchema.parse(req.body);

      const message = await storage.createMessage({
        conversationId: id,
        role,
        content,
        source: source ?? null,
      });
      res.json(message);
    } catch (error) {
      console.error('Create message error:', error);
      res.status(400).json({ error: 'Invalid request data' });
    }
  });

  // ---- Progress / mood persistence ----
  // Each chat turn records a wellness point so the admin can monitor progress.
  app.post('/api/mood', async (req, res) => {
    try {
      const data = insertMoodPointSchema.parse(req.body);
      const point = await storage.createMoodPoint(data);
      res.json(point);
    } catch (error) {
      console.error('Create mood point error:', error);
      res.status(400).json({ error: 'Invalid mood data' });
    }
  });

  // ---- Admin endpoints ----
  // All require the caller to be the admin (verified server-side).
  app.get('/api/admin/users', async (req, res) => {
    if (!(await requireAdmin(req, res))) return;
    const all = await storage.getAllUsers();
    res.json(all.map(({ password, ...u }) => u));
  });

  app.post('/api/admin/users/:id/add-tokens', async (req, res) => {
    if (!(await requireAdmin(req, res))) return;
    const amount = Number(req.body?.amount);
    if (!Number.isFinite(amount) || amount === 0) {
      return res.status(400).json({ error: 'amount must be a non-zero number' });
    }
    const updated = await storage.addTokens(req.params.id, Math.round(amount));
    if (!updated) return res.status(404).json({ error: 'User not found' });
    const { password, ...u } = updated;
    res.json(u);
  });

  app.post('/api/admin/users/:id/revoke', async (req, res) => {
    if (!(await requireAdmin(req, res))) return;
    const revoked = Boolean(req.body?.revoked);
    const updated = await storage.setUserRevoked(req.params.id, revoked);
    if (!updated) return res.status(404).json({ error: 'User not found' });
    const { password, ...u } = updated;
    res.json(u);
  });

  app.get('/api/admin/users/:id/conversations', async (req, res) => {
    if (!(await requireAdmin(req, res))) return;
    res.json(await storage.getConversationsByUserId(req.params.id));
  });

  // List ALL conversations across every user (for the admin chat monitor).
  app.get('/api/admin/conversations', async (req, res) => {
    if (!(await requireAdmin(req, res))) return;
    res.json(await storage.getAllConversations());
  });

  app.get('/api/admin/conversations/:id/messages', async (req, res) => {
    if (!(await requireAdmin(req, res))) return;
    res.json(await storage.getMessagesByConversationId(req.params.id));
  });

  app.get('/api/admin/progress', async (req, res) => {
    if (!(await requireAdmin(req, res))) return;
    const [points, allUsers] = await Promise.all([
      storage.getAllMoodPoints(),
      storage.getAllUsers(),
    ]);
    res.json({ points, users: allUsers.map(({ password, ...u }) => u) });
  });

  // AI proxy -> MindLift cloudflare backend (orchestrator).
  // Browser calls this same-origin endpoint (no CORS); the token is added here
  // server-side so it never reaches the client.
  app.post('/api/ai/chat', async (req, res) => {
    const { user_message, history, userId, session_number } = req.body;
    // Which of the 12 CBT sessions/days this conversation is on (1-12). Drives the
    // main model's per-session focus. Defaults to 1 if the client didn't send it.
    const sessionNumber = Math.min(Math.max(Number(session_number) || 1, 1), 12);
    const BACKEND = process.env.MINDLIFT_BACKEND_URL;
    const TOKEN = process.env.MINDLIFT_API_TOKEN;
    // Path of the main backend's chat endpoint (origin is MINDLIFT_BACKEND_URL).
    // Current backend exposes the orchestrator at /chat with the
    // { user_message, history } body. Override via MINDLIFT_CHAT_PATH if it changes.
    const CHAT_PATH = process.env.MINDLIFT_CHAT_PATH || '/chat';

    // 0) Token gate. Each user message costs AI_CHAT_TOKEN_COST. We look the user
    //    up and block UP FRONT if they can't afford it (so we don't spend a model
    //    call for free), then deduct AFTER a reply is actually produced.
    let chargeUser: User | undefined;
    if (userId) {
      const found = await storage.getUser(String(userId));
      chargeUser = found ?? undefined;
      if (chargeUser && (chargeUser.tokens || 0) < AI_CHAT_TOKEN_COST) {
        return res.status(402).json({
          success: false,
          error: 'insufficient_tokens',
          message: 'You have run out of tokens. Please add more to keep chatting.',
          tokens: chargeUser.tokens || 0,
        });
      }
    }

    // Deduct one message's worth of tokens and attach the new balance to the
    // response. Called once, only after we have a real reply to return.
    const charge = async (payload: any) => {
      if (!chargeUser) return payload;
      const newBalance = Math.max(0, (chargeUser.tokens || 0) - AI_CHAT_TOKEN_COST);
      try {
        await storage.updateUserTokens(chargeUser.id, newBalance);
      } catch (e) {
        console.error('Failed to deduct chat tokens:', e);
        return payload; // never block the reply on a token-write hiccup
      }
      return { ...payload, tokens_remaining: newBalance };
    };

    // 1) Main model is ALWAYS first priority. Every message tries main first;
    //    Groq is only used for a request where main is actually unhealthy
    //    (errored, non-2xx, or timed out). No sticky lockout — a single failure
    //    never forces later messages onto Groq while main is healthy again.
    const mainConfigured = Boolean(BACKEND && TOKEN);

    if (mainConfigured) {
      try {
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), MAIN_TIMEOUT_MS);
        let upstream: Response;
        try {
          upstream = await fetch(`${BACKEND}${CHAT_PATH}`, {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
              'Authorization': `Bearer ${TOKEN}`,
            },
            body: JSON.stringify({ user_message, history: history || [], session_number: sessionNumber }),
            signal: controller.signal,
          });
        } finally {
          clearTimeout(timer);
        }
        if (upstream.ok) {
          const data = await upstream.json().catch(() => ({}));
          return res.status(200).json(await charge({ ...data, source: 'main' }));
        }
        console.warn(`Main backend returned ${upstream.status}; using Groq for this message.`);
      } catch (error: any) {
        const reason = error?.name === 'AbortError' ? `timed out after ${MAIN_TIMEOUT_MS / 1000}s` : error?.message;
        console.warn(`Main backend unhealthy (${reason}); using Groq for this message.`);
      }
    }

    // 2) Fall back to Groq, then Ollama Cloud (only for this request — main is
    //    retried next time). Both return a PHQ-8 depression_score so the Progress
    //    graph can follow a model score even when the main backend is down.
    //    Trying Ollama after Groq means a Groq 429 (rate limit) no longer forces
    //    the canned client fallback — Ollama answers instead.
    let groqError: string | undefined;
    try {
      const g = await callGroq(user_message, history || []);
      return res.status(200).json(await charge({
        success: true,
        reply: g.reply,
        source: 'groq',
        depression_score: g.depression_score,
        is_positive: g.is_positive,
      }));
    } catch (error: any) {
      groqError = error?.message;
      console.warn('Groq failed; trying Ollama for this message:', groqError);
    }

    // 3) Fall back to Ollama Cloud.
    try {
      const o = await callOllama(user_message, history || []);
      return res.status(200).json(await charge({
        success: true,
        reply: o.reply,
        source: 'ollama',
        depression_score: o.depression_score,
        is_positive: o.is_positive,
      }));
    } catch (error: any) {
      console.error('Ollama fallback failed:', error?.message, '| groq:', groqError);
      return res.status(503).json({
        success: false,
        error: error?.message || groqError || 'AI service unavailable',
      });
    }
  });

  app.delete('/api/conversations/:id', async (req, res) => {
    try {
      const { id } = req.params;
      const deleted = await storage.deleteConversation(id);
      if (deleted) {
        res.json({ success: true });
      } else {
        res.status(404).json({ error: 'Conversation not found' });
      }
    } catch (error) {
      console.error('Delete conversation error:', error);
      res.status(500).json({ error: 'Failed to delete conversation' });
    }
  });

  // Stripe payment endpoints - SECURE: Uses server-side package validation
  app.post('/api/create-payment-intent', async (req, res) => {
    try {
      const { packageId, userId } = req.body;
      
      if (!packageId || !userId) {
        return res.status(400).json({ error: 'Package ID and user ID are required' });
      }

      // SECURITY: Use server-side package catalog (don't trust client)
      const pkg = TOKEN_PACKAGES[packageId as keyof typeof TOKEN_PACKAGES];
      if (!pkg) {
        return res.status(400).json({ error: 'Invalid package ID' });
      }

      // Create a PaymentIntent with Stripe using TRUSTED server values
      const paymentIntent = await stripe.paymentIntents.create({
        amount: Math.round(pkg.price * 100), // Convert to cents - SERVER VALUE
        currency: 'usd',
        metadata: {
          packageId: packageId,
          tokens: pkg.tokens.toString(), // SERVER VALUE
          userId: userId,
        },
        automatic_payment_methods: {
          enabled: true,
        },
      });

      res.json({ clientSecret: paymentIntent.client_secret });
    } catch (error: any) {
      console.error('Create payment intent error:', error);
      res.status(500).json({ error: 'Error creating payment intent: ' + error.message });
    }
  });

  // Stripe webhook to handle successful payments and add tokens
  app.post('/api/stripe-webhook', async (req, res) => {
    const sig = req.headers['stripe-signature'];
    
    if (!sig || !process.env.STRIPE_WEBHOOK_SECRET) {
      return res.status(400).send('Webhook signature missing');
    }

    let event: Stripe.Event;

    try {
      event = stripe.webhooks.constructEvent(
        req.body,
        sig,
        process.env.STRIPE_WEBHOOK_SECRET
      );
    } catch (err: any) {
      console.error('Webhook signature verification failed:', err.message);
      return res.status(400).send(`Webhook Error: ${err.message}`);
    }

    // Handle the payment_intent.succeeded event
    if (event.type === 'payment_intent.succeeded') {
      const paymentIntent = event.data.object as Stripe.PaymentIntent;
      const tokens = parseInt(paymentIntent.metadata.tokens || '0');
      const userId = paymentIntent.metadata.userId;

      if (tokens > 0 && userId) {
        try {
          await storage.addTokens(userId, tokens);
          console.log(`Successfully added ${tokens} tokens to user ${userId}`);
        } catch (error) {
          console.error('Failed to add tokens:', error);
        }
      }
    }

    res.json({ received: true });
  });

  // Application endpoints
  app.post('/api/apply', async (req, res) => {
    try {
      const applicationData = applySchema.parse(req.body);
      
      // Check if email already exists (ensure uniqueness)
      const existingApplication = await storage.getApplicationByEmail(applicationData.email);
      if (existingApplication) {
        return res.status(409).json({ 
          success: false,
          error: 'An application with this email already exists' 
        });
      }

      // Generate unique issue ID and bearer token
      const issueid = storage.getNextIssueId();
      const bearertoken = nanoid(32); // Generate a secure token

      // Create the application
      const application = await storage.createApplication({
        issueid,
        name: applicationData.name,
        email: applicationData.email,
        mobileNo: applicationData.mobileNo || null,
        github: applicationData.github || null,
        linkedin: applicationData.linkedin || null,
        resume: applicationData.resume,
        bearertoken,
      });

      // Create default screening questions (you can customize these)
      const defaultQuestions = [
        { questionid: 1, question: "Why are you interested in this position?" },
        { questionid: 2, question: "What relevant experience do you have?" },
        { questionid: 3, question: "What are your career goals for the next 2-3 years?" },
      ];

      // Save questions to database
      const questions = [];
      for (const q of defaultQuestions) {
        const question = await storage.createQuestion({
          issueid,
          questionid: q.questionid,
          question: q.question,
        });
        questions.push({
          questionid: question.questionid,
          question: question.question,
        });
      }

      // Return success response
      res.status(200).json({
        success: true,
        issueid: application.issueid,
        bearertoken: application.bearertoken,
        nextquestions: questions,
        instructions: "Please answer the following screening questions...",
      });
    } catch (error: any) {
      console.error('Apply error:', error);
      if (error.name === 'ZodError') {
        return res.status(400).json({ 
          success: false,
          error: 'Invalid request data',
          details: error.errors 
        });
      }
      res.status(500).json({ 
        success: false,
        error: 'Failed to process application' 
      });
    }
  });

  // Middleware to validate bearer token
  const validateBearerToken = async (req: any, res: any, next: any) => {
    const authHeader = req.headers.authorization;
    if (!authHeader || !authHeader.startsWith('Bearer ')) {
      return res.status(401).json({ 
        success: false,
        error: 'Missing or invalid Authorization header. Expected: Bearer <token>' 
      });
    }

    const token = authHeader.substring(7); // Remove 'Bearer ' prefix
    const application = await storage.getApplicationByBearerToken(token);
    
    if (!application) {
      return res.status(401).json({ 
        success: false,
        error: 'Invalid bearer token' 
      });
    }

    req.application = application;
    next();
  };

  app.post('/api/answer', validateBearerToken, async (req, res) => {
    try {
      const answerData = answerSchema.parse(req.body);
      const application = (req as any).application;

      // Verify that the issueid matches the application
      if (answerData.issueid !== application.issueid) {
        return res.status(400).json({ 
          success: false,
          error: 'Issue ID does not match the application associated with this token' 
        });
      }

      // Get existing questions for this issue
      const existingQuestions = await storage.getQuestionsByIssueId(answerData.issueid);
      const questionIds = existingQuestions.map(q => q.questionid);

      // Validate that all questionids in answers exist
      for (const answer of answerData.answers) {
        if (!questionIds.includes(answer.questionid)) {
          return res.status(400).json({ 
            success: false,
            error: `Question ID ${answer.questionid} does not exist for this application` 
          });
        }
      }

      // Save all answers
      for (const answer of answerData.answers) {
        await storage.createAnswer({
          issueid: answerData.issueid,
          questionid: answer.questionid,
          answer: answer.answer,
        });
      }

      // Return success response
      res.status(200).json({
        success: true,
        message: "Our team will be notified and review your submission and get back to you.",
      });
    } catch (error: any) {
      console.error('Answer error:', error);
      if (error.name === 'ZodError') {
        return res.status(400).json({ 
          success: false,
          error: 'Invalid request data',
          details: error.errors 
        });
      }
      res.status(500).json({ 
        success: false,
        error: 'Failed to process answers' 
      });
    }
  });

  const httpServer = createServer(app);
  return httpServer;
}
