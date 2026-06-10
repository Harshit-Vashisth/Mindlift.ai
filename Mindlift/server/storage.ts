import { type User, type InsertUser, type Document, type InsertDocument, type Meeting, type InsertMeeting, type Conversation, type InsertConversation, type Message, type InsertMessage, type Application, type InsertApplication, type Question, type InsertQuestion, type Answer, type InsertAnswer, type MoodPoint, type InsertMoodPoint } from "@shared/schema";
import { users, conversations, messages, documents, meetings, applications, questions, answers, moodPoints } from "@shared/schema";
import { db } from "./db";
import { eq, desc } from "drizzle-orm";
import { randomUUID } from "crypto";

// modify the interface with any CRUD methods
// you might need

export interface IStorage {
  getUser(id: string): Promise<User | undefined>;
  getUserByUsername(username: string): Promise<User | undefined>;
  getAllUsers(): Promise<User[]>;
  createUser(user: InsertUser): Promise<User>;
  updateUserLoginStatus(id: string, isLoggedIn: boolean): Promise<User | undefined>;
  updateUserTokens(id: string, tokens: number): Promise<User | undefined>;
  addTokens(id: string, tokens: number): Promise<User | undefined>;
  setUserRevoked(id: string, revoked: boolean): Promise<User | undefined>;
  updateUserPassword(username: string, newPassword: string): Promise<User | undefined>;

  // Mood / progress operations
  createMoodPoint(point: InsertMoodPoint): Promise<MoodPoint>;
  getMoodPointsByUserId(userId: string): Promise<MoodPoint[]>;
  getAllMoodPoints(): Promise<MoodPoint[]>;
  getAllConversations(): Promise<Conversation[]>;
  
  // Document operations
  createDocument(document: InsertDocument): Promise<Document>;
  getDocumentsByUserId(userId: string): Promise<Document[]>;
  getDocument(id: string): Promise<Document | undefined>;
  deleteDocument(id: string): Promise<boolean>;
  
  // Meeting operations
  createMeeting(meeting: InsertMeeting): Promise<Meeting>;
  getMeetingsByUserId(userId: string): Promise<Meeting[]>;
  getMeeting(id: string): Promise<Meeting | undefined>;
  updateMeetingStatus(id: string, status: string): Promise<Meeting | undefined>;
  deleteMeeting(id: string): Promise<boolean>;
  
  // Conversation operations
  createConversation(insertConversation: InsertConversation & { userId: string }): Promise<Conversation>;
  getConversationsByUserId(userId: string): Promise<Conversation[]>;
  getConversation(id: string): Promise<Conversation | undefined>;
  deleteConversation(id: string): Promise<boolean>;
  
  // Message operations
  createMessage(insertMessage: InsertMessage): Promise<Message>;
  getMessagesByConversationId(conversationId: string): Promise<Message[]>;
  getMessage(id: string): Promise<Message | undefined>;
  deleteMessage(id: string): Promise<boolean>;
  
  // Application operations
  createApplication(application: InsertApplication): Promise<Application>;
  getApplicationByIssueId(issueid: number): Promise<Application | undefined>;
  getApplicationByBearerToken(bearertoken: string): Promise<Application | undefined>;
  getApplicationByEmail(email: string): Promise<Application | undefined>;
  
  // Question operations
  createQuestion(question: InsertQuestion): Promise<Question>;
  getQuestionsByIssueId(issueid: number): Promise<Question[]>;
  
  // Answer operations
  createAnswer(answer: InsertAnswer): Promise<Answer>;
  getAnswersByIssueId(issueid: number): Promise<Answer[]>;
  
  // Helper method to get next issue ID
  getNextIssueId(): number;
}

export class MemStorage implements IStorage {
  private users: Map<string, User>;
  private documents: Map<string, Document>;
  private meetings: Map<string, Meeting>;
  private conversations: Map<string, Conversation>;
  private messages: Map<string, Message>;
  private applications: Map<string, Application>;
  private questions: Map<string, Question>;
  private answers: Map<string, Answer>;
  private moodPoints: Map<string, MoodPoint>;
  private nextIssueId: number;

  constructor() {
    this.users = new Map();
    this.documents = new Map();
    this.meetings = new Map();
    this.conversations = new Map();
    this.messages = new Map();
    this.applications = new Map();
    this.questions = new Map();
    this.answers = new Map();
    this.moodPoints = new Map();
    this.nextIssueId = 1;
    
    // Add sample users
    const sampleUserId = randomUUID();
    const sampleUser: User = {
      id: sampleUserId,
      username: "demo",
      password: "demo123", // In production, this should be hashed
      email: "demo@mindlift.ai",
      firstName: "Demo",
      lastName: "User",
      isLoggedIn: "false",
      tokens: 1000, // Give test users sufficient tokens
      isRevoked: false,
      createdAt: new Date(),
    };
    this.users.set(sampleUserId, sampleUser);

    // Add harshit user
    const harshitUserId = randomUUID();
    const harshitUser: User = {
      id: harshitUserId,
      username: "harshit",
      password: "12345678", // In production, this should be hashed
      email: "harshit@mindlift.ai",
      firstName: "Harshit",
      lastName: "User",
      isLoggedIn: "false",
      tokens: 1000, // Give test users sufficient tokens
      isRevoked: false,
      createdAt: new Date(),
    };
    this.users.set(harshitUserId, harshitUser);
  }

  async getUser(id: string): Promise<User | undefined> {
    return this.users.get(id);
  }

  async getUserByUsername(username: string): Promise<User | undefined> {
    return Array.from(this.users.values()).find(
      (user) => user.username === username,
    );
  }

  async getAllUsers(): Promise<User[]> {
    return Array.from(this.users.values());
  }

  async createUser(insertUser: InsertUser): Promise<User> {
    const id = randomUUID();
    const user: User = {
      ...insertUser,
      id,
      email: insertUser.email ?? null,
      firstName: insertUser.firstName ?? null,
      lastName: insertUser.lastName ?? null,
      isLoggedIn: "false",
      tokens: insertUser.tokens ?? 20, // Default tokens for new users
      isRevoked: false,
      createdAt: new Date(),
    };
    this.users.set(id, user);
    return user;
  }

  async updateUserLoginStatus(id: string, isLoggedIn: boolean): Promise<User | undefined> {
    const user = this.users.get(id);
    if (user) {
      user.isLoggedIn = isLoggedIn ? "true" : "false";
      this.users.set(id, user);
      return user;
    }
    return undefined;
  }

  async updateUserTokens(id: string, tokens: number): Promise<User | undefined> {
    const user = this.users.get(id);
    if (user) {
      user.tokens = tokens;
      this.users.set(id, user);
      return user;
    }
    return undefined;
  }

  async addTokens(id: string, tokens: number): Promise<User | undefined> {
    const user = this.users.get(id);
    if (user) {
      user.tokens = (user.tokens || 0) + tokens;
      this.users.set(id, user);
      return user;
    }
    return undefined;
  }

  async setUserRevoked(id: string, revoked: boolean): Promise<User | undefined> {
    const user = this.users.get(id);
    if (user) {
      user.isRevoked = revoked;
      this.users.set(id, user);
      return user;
    }
    return undefined;
  }

  async createMoodPoint(point: InsertMoodPoint): Promise<MoodPoint> {
    const id = randomUUID();
    const mp: MoodPoint = {
      id,
      userId: point.userId ?? null,
      wellness: point.wellness,
      severity: point.severity ?? null,
      phq8: point.phq8 ?? null,
      positive: point.positive ?? null,
      conversationId: point.conversationId ?? null,
      conversationTitle: point.conversationTitle ?? null,
      createdAt: new Date(),
    };
    this.moodPoints.set(id, mp);
    return mp;
  }

  async getMoodPointsByUserId(userId: string): Promise<MoodPoint[]> {
    return Array.from(this.moodPoints.values())
      .filter((p) => p.userId === userId)
      .sort((a, b) => (a.createdAt?.getTime() || 0) - (b.createdAt?.getTime() || 0));
  }

  async getAllMoodPoints(): Promise<MoodPoint[]> {
    return Array.from(this.moodPoints.values())
      .sort((a, b) => (a.createdAt?.getTime() || 0) - (b.createdAt?.getTime() || 0));
  }

  async getAllConversations(): Promise<Conversation[]> {
    return Array.from(this.conversations.values());
  }

  async updateUserPassword(username: string, newPassword: string): Promise<User | undefined> {
    const user = Array.from(this.users.values()).find(
      (u) => u.username === username,
    );
    if (user) {
      user.password = newPassword;
      this.users.set(user.id, user);
      return user;
    }
    return undefined;
  }

  async createDocument(insertDocument: InsertDocument): Promise<Document> {
    const id = randomUUID();
    const document: Document = { 
      ...insertDocument,
      id,
      userId: insertDocument.userId ?? null,
      uploadedAt: new Date(),
    };
    this.documents.set(id, document);
    return document;
  }

  async getDocumentsByUserId(userId: string): Promise<Document[]> {
    return Array.from(this.documents.values()).filter(
      (document) => document.userId === userId,
    );
  }

  async getDocument(id: string): Promise<Document | undefined> {
    return this.documents.get(id);
  }

  async deleteDocument(id: string): Promise<boolean> {
    return this.documents.delete(id);
  }

  // Meeting operations
  async createMeeting(insertMeeting: InsertMeeting): Promise<Meeting> {
    const id = randomUUID();
    const meeting: Meeting = { 
      ...insertMeeting,
      id,
      userId: insertMeeting.userId ?? null,
      lawyerId: insertMeeting.lawyerId,
      scheduledAt: insertMeeting.scheduledAt,
      duration: insertMeeting.duration ?? null,
      tokensCost: insertMeeting.tokensCost,
      status: insertMeeting.status ?? null,
      meetingUrl: insertMeeting.meetingUrl ?? null,
      createdAt: new Date(),
    };
    this.meetings.set(id, meeting);
    return meeting;
  }

  async getMeetingsByUserId(userId: string): Promise<Meeting[]> {
    return Array.from(this.meetings.values()).filter(
      (meeting) => meeting.userId === userId,
    );
  }

  async getMeeting(id: string): Promise<Meeting | undefined> {
    return this.meetings.get(id);
  }

  async updateMeetingStatus(id: string, status: string): Promise<Meeting | undefined> {
    const meeting = this.meetings.get(id);
    if (meeting) {
      meeting.status = status;
      this.meetings.set(id, meeting);
      return meeting;
    }
    return undefined;
  }

  async deleteMeeting(id: string): Promise<boolean> {
    return this.meetings.delete(id);
  }

  // Conversation operations
  async createConversation(insertConversation: InsertConversation & { userId: string }): Promise<Conversation> {
    const id = randomUUID();
    const conversation: Conversation = { 
      id,
      userId: insertConversation.userId,
      title: insertConversation.title,
      createdAt: new Date(),
    };
    this.conversations.set(id, conversation);
    return conversation;
  }

  async getConversationsByUserId(userId: string): Promise<Conversation[]> {
    return Array.from(this.conversations.values()).filter(
      (conversation) => conversation.userId === userId,
    ).sort((a, b) => (b.createdAt?.getTime() || 0) - (a.createdAt?.getTime() || 0));
  }

  async getConversation(id: string): Promise<Conversation | undefined> {
    return this.conversations.get(id);
  }

  async deleteConversation(id: string): Promise<boolean> {
    // Also delete all messages in this conversation
    const messages = Array.from(this.messages.values()).filter(
      (message) => message.conversationId === id
    );
    messages.forEach(message => this.messages.delete(message.id));
    return this.conversations.delete(id);
  }

  // Message operations
  async createMessage(insertMessage: InsertMessage): Promise<Message> {
    const id = randomUUID();
    const message: Message = {
      id,
      conversationId: insertMessage.conversationId ?? null,
      role: insertMessage.role,
      content: insertMessage.content,
      source: insertMessage.source ?? null,
      createdAt: new Date(),
    };
    this.messages.set(id, message);
    return message;
  }

  async getMessagesByConversationId(conversationId: string): Promise<Message[]> {
    return Array.from(this.messages.values()).filter(
      (message) => message.conversationId === conversationId,
    ).sort((a, b) => (a.createdAt?.getTime() || 0) - (b.createdAt?.getTime() || 0));
  }

  async getMessage(id: string): Promise<Message | undefined> {
    return this.messages.get(id);
  }

  async deleteMessage(id: string): Promise<boolean> {
    return this.messages.delete(id);
  }

  // Application operations
  async createApplication(insertApplication: InsertApplication): Promise<Application> {
    const id = randomUUID();
    const application: Application = {
      id,
      issueid: insertApplication.issueid,
      name: insertApplication.name,
      email: insertApplication.email,
      mobileNo: insertApplication.mobileNo ?? null,
      github: insertApplication.github ?? null,
      linkedin: insertApplication.linkedin ?? null,
      resume: insertApplication.resume,
      bearertoken: insertApplication.bearertoken,
      createdAt: new Date(),
    };
    this.applications.set(id, application);
    return application;
  }

  async getApplicationByIssueId(issueid: number): Promise<Application | undefined> {
    return Array.from(this.applications.values()).find(
      (app) => app.issueid === issueid,
    );
  }

  async getApplicationByBearerToken(bearertoken: string): Promise<Application | undefined> {
    return Array.from(this.applications.values()).find(
      (app) => app.bearertoken === bearertoken,
    );
  }

  async getApplicationByEmail(email: string): Promise<Application | undefined> {
    return Array.from(this.applications.values()).find(
      (app) => app.email === email,
    );
  }

  // Question operations
  async createQuestion(insertQuestion: InsertQuestion): Promise<Question> {
    const id = randomUUID();
    const question: Question = {
      id,
      issueid: insertQuestion.issueid,
      questionid: insertQuestion.questionid,
      question: insertQuestion.question,
      createdAt: new Date(),
    };
    this.questions.set(id, question);
    return question;
  }

  async getQuestionsByIssueId(issueid: number): Promise<Question[]> {
    return Array.from(this.questions.values())
      .filter((q) => q.issueid === issueid)
      .sort((a, b) => a.questionid - b.questionid);
  }

  // Answer operations
  async createAnswer(insertAnswer: InsertAnswer): Promise<Answer> {
    const id = randomUUID();
    const answer: Answer = {
      id,
      issueid: insertAnswer.issueid,
      questionid: insertAnswer.questionid,
      answer: insertAnswer.answer,
      createdAt: new Date(),
    };
    this.answers.set(id, answer);
    return answer;
  }

  async getAnswersByIssueId(issueid: number): Promise<Answer[]> {
    return Array.from(this.answers.values())
      .filter((a) => a.issueid === issueid)
      .sort((a, b) => (a.createdAt?.getTime() || 0) - (b.createdAt?.getTime() || 0));
  }

  // Helper method to get next issue ID
  getNextIssueId(): number {
    return this.nextIssueId++;
  }
}

// ============================================================================
// Postgres-backed storage (persists across restarts). Used in place of
// MemStorage so users + conversations + messages survive server restarts.
// ============================================================================
export class DbStorage implements IStorage {
  private nextIssueId = 1;

  // ---- Users ----
  async getUser(id: string): Promise<User | undefined> {
    const [u] = await db.select().from(users).where(eq(users.id, id));
    return u;
  }
  async getUserByUsername(username: string): Promise<User | undefined> {
    const [u] = await db.select().from(users).where(eq(users.username, username));
    return u;
  }
  async getAllUsers(): Promise<User[]> {
    return db.select().from(users).orderBy(desc(users.createdAt));
  }
  async createUser(user: InsertUser): Promise<User> {
    const [u] = await db.insert(users).values({
      username: user.username,
      password: user.password,
      email: (user as any).email ?? null,
      firstName: (user as any).firstName ?? null,
      lastName: (user as any).lastName ?? null,
      tokens: (user as any).tokens ?? 20, // New users start with 20 tokens
    }).returning();
    return u;
  }
  async updateUserLoginStatus(id: string, isLoggedIn: boolean): Promise<User | undefined> {
    const [u] = await db.update(users)
      .set({ isLoggedIn: isLoggedIn ? "true" : "false" })
      .where(eq(users.id, id)).returning();
    return u;
  }
  async updateUserTokens(id: string, tokens: number): Promise<User | undefined> {
    const [u] = await db.update(users).set({ tokens })
      .where(eq(users.id, id)).returning();
    return u;
  }
  async addTokens(id: string, tokens: number): Promise<User | undefined> {
    const current = await this.getUser(id);
    if (!current) return undefined;
    const [u] = await db.update(users)
      .set({ tokens: (current.tokens ?? 0) + tokens })
      .where(eq(users.id, id)).returning();
    return u;
  }
  async setUserRevoked(id: string, revoked: boolean): Promise<User | undefined> {
    const [u] = await db.update(users).set({ isRevoked: revoked })
      .where(eq(users.id, id)).returning();
    return u;
  }
  async updateUserPassword(username: string, newPassword: string): Promise<User | undefined> {
    const [u] = await db.update(users).set({ password: newPassword })
      .where(eq(users.username, username)).returning();
    return u;
  }

  // ---- Mood / progress ----
  async createMoodPoint(point: InsertMoodPoint): Promise<MoodPoint> {
    const [p] = await db.insert(moodPoints).values(point as any).returning();
    return p;
  }
  async getMoodPointsByUserId(userId: string): Promise<MoodPoint[]> {
    return db.select().from(moodPoints).where(eq(moodPoints.userId, userId))
      .orderBy(moodPoints.createdAt);
  }
  async getAllMoodPoints(): Promise<MoodPoint[]> {
    return db.select().from(moodPoints).orderBy(moodPoints.createdAt);
  }
  async getAllConversations(): Promise<Conversation[]> {
    return db.select().from(conversations).orderBy(desc(conversations.createdAt));
  }

  // ---- Documents ----
  async createDocument(document: InsertDocument): Promise<Document> {
    const [d] = await db.insert(documents).values(document as any).returning();
    return d;
  }
  async getDocumentsByUserId(userId: string): Promise<Document[]> {
    return db.select().from(documents).where(eq(documents.userId, userId))
      .orderBy(desc(documents.uploadedAt));
  }
  async getDocument(id: string): Promise<Document | undefined> {
    const [d] = await db.select().from(documents).where(eq(documents.id, id));
    return d;
  }
  async deleteDocument(id: string): Promise<boolean> {
    const r = await db.delete(documents).where(eq(documents.id, id)).returning();
    return r.length > 0;
  }

  // ---- Meetings ----
  async createMeeting(meeting: InsertMeeting): Promise<Meeting> {
    const [m] = await db.insert(meetings).values(meeting as any).returning();
    return m;
  }
  async getMeetingsByUserId(userId: string): Promise<Meeting[]> {
    return db.select().from(meetings).where(eq(meetings.userId, userId))
      .orderBy(desc(meetings.scheduledAt));
  }
  async getMeeting(id: string): Promise<Meeting | undefined> {
    const [m] = await db.select().from(meetings).where(eq(meetings.id, id));
    return m;
  }
  async updateMeetingStatus(id: string, status: string): Promise<Meeting | undefined> {
    const [m] = await db.update(meetings).set({ status })
      .where(eq(meetings.id, id)).returning();
    return m;
  }
  async deleteMeeting(id: string): Promise<boolean> {
    const r = await db.delete(meetings).where(eq(meetings.id, id)).returning();
    return r.length > 0;
  }

  // ---- Conversations ----
  async createConversation(c: InsertConversation & { userId: string }): Promise<Conversation> {
    const [conv] = await db.insert(conversations)
      .values({ userId: c.userId, title: c.title }).returning();
    return conv;
  }
  async getConversationsByUserId(userId: string): Promise<Conversation[]> {
    return db.select().from(conversations).where(eq(conversations.userId, userId))
      .orderBy(desc(conversations.createdAt));
  }
  async getConversation(id: string): Promise<Conversation | undefined> {
    const [c] = await db.select().from(conversations).where(eq(conversations.id, id));
    return c;
  }
  async deleteConversation(id: string): Promise<boolean> {
    await db.delete(messages).where(eq(messages.conversationId, id)); // FK: messages first
    const r = await db.delete(conversations).where(eq(conversations.id, id)).returning();
    return r.length > 0;
  }

  // ---- Messages ----
  async createMessage(m: InsertMessage): Promise<Message> {
    const [msg] = await db.insert(messages).values({
      conversationId: (m as any).conversationId,
      role: m.role,
      content: m.content,
      source: (m as any).source ?? null,
    }).returning();
    return msg;
  }
  async getMessagesByConversationId(conversationId: string): Promise<Message[]> {
    return db.select().from(messages)
      .where(eq(messages.conversationId, conversationId))
      .orderBy(messages.createdAt);
  }
  async getMessage(id: string): Promise<Message | undefined> {
    const [msg] = await db.select().from(messages).where(eq(messages.id, id));
    return msg;
  }
  async deleteMessage(id: string): Promise<boolean> {
    const r = await db.delete(messages).where(eq(messages.id, id)).returning();
    return r.length > 0;
  }

  // ---- Applications / Questions / Answers (job-application feature) ----
  async createApplication(application: InsertApplication): Promise<Application> {
    const [a] = await db.insert(applications).values(application as any).returning();
    return a;
  }
  async getApplicationByIssueId(issueid: number): Promise<Application | undefined> {
    const [a] = await db.select().from(applications).where(eq(applications.issueid, issueid));
    return a;
  }
  async getApplicationByBearerToken(bearertoken: string): Promise<Application | undefined> {
    const [a] = await db.select().from(applications).where(eq(applications.bearertoken, bearertoken));
    return a;
  }
  async getApplicationByEmail(email: string): Promise<Application | undefined> {
    const [a] = await db.select().from(applications).where(eq(applications.email, email));
    return a;
  }
  async createQuestion(question: InsertQuestion): Promise<Question> {
    const [q] = await db.insert(questions).values(question as any).returning();
    return q;
  }
  async getQuestionsByIssueId(issueid: number): Promise<Question[]> {
    return db.select().from(questions).where(eq(questions.issueid, issueid));
  }
  async createAnswer(answer: InsertAnswer): Promise<Answer> {
    const [a] = await db.insert(answers).values(answer as any).returning();
    return a;
  }
  async getAnswersByIssueId(issueid: number): Promise<Answer[]> {
    return db.select().from(answers).where(eq(answers.issueid, issueid));
  }

  getNextIssueId(): number {
    return this.nextIssueId++;
  }
}

// Persist to Postgres so chats survive restarts. Set USE_MEM_STORAGE=true to
// fall back to the old in-memory store for quick local testing.
export const storage: IStorage =
  process.env.USE_MEM_STORAGE === "true" ? new MemStorage() : new DbStorage();
