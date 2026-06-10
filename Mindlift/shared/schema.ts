import { sql } from "drizzle-orm";
import { pgTable, text, varchar, timestamp, integer, boolean } from "drizzle-orm/pg-core";
import { createInsertSchema } from "drizzle-zod";
import { z } from "zod";

export const users = pgTable("users", {
  id: varchar("id").primaryKey().default(sql`gen_random_uuid()`),
  username: text("username").notNull().unique(),
  password: text("password").notNull(),
  email: text("email"),
  firstName: text("first_name"),
  lastName: text("last_name"),
  isLoggedIn: text("is_logged_in").default("false"),
  tokens: integer("tokens").default(20), // New users start with 20 tokens; admin tops up
  isRevoked: boolean("is_revoked").default(false), // Admin can revoke app access
  createdAt: timestamp("created_at").defaultNow(),
});

// Per-message wellness/progress points, persisted so the admin can monitor every
// user's progress (the client also keeps a localStorage copy for the user's own view).
export const moodPoints = pgTable("mood_points", {
  id: varchar("id").primaryKey().default(sql`gen_random_uuid()`),
  userId: varchar("user_id").references(() => users.id),
  wellness: integer("wellness").notNull(), // 0-100, higher = better
  severity: text("severity"),              // e.g. "Mild", or "—"
  phq8: integer("phq8"),                   // 0-24 if the model reported it
  positive: boolean("positive"),           // sentiment of the reply
  conversationId: varchar("conversation_id"),
  conversationTitle: text("conversation_title"),
  createdAt: timestamp("created_at").defaultNow(),
});

export const conversations = pgTable("conversations", {
  id: varchar("id").primaryKey().default(sql`gen_random_uuid()`),
  userId: varchar("user_id").references(() => users.id),
  title: text("title").notNull(),
  createdAt: timestamp("created_at").defaultNow(),
});

export const messages = pgTable("messages", {
  id: varchar("id").primaryKey().default(sql`gen_random_uuid()`),
  conversationId: varchar("conversation_id").references(() => conversations.id),
  role: text("role").notNull(), // 'user' or 'assistant'
  content: text("content").notNull(),
  // Which provider produced an assistant message: 'main' | 'groq' | 'local'.
  // Null for user messages. Lets us distinguish answers by provider in storage.
  source: text("source"),
  createdAt: timestamp("created_at").defaultNow(),
});

export const documents = pgTable("documents", {
  id: varchar("id").primaryKey().default(sql`gen_random_uuid()`),
  userId: varchar("user_id").references(() => users.id),
  fileName: text("file_name").notNull(),
  fileType: text("file_type").notNull(), // MIME type
  fileSize: integer("file_size").notNull(), // File size in bytes
  filePath: text("file_path").notNull(), // Path in object storage
  uploadedAt: timestamp("uploaded_at").defaultNow(),
});

export const meetings = pgTable("meetings", {
  id: varchar("id").primaryKey().default(sql`gen_random_uuid()`),
  userId: varchar("user_id").references(() => users.id),
  lawyerId: text("lawyer_id").notNull(), // Reference to lawyer by ID from data
  scheduledAt: timestamp("scheduled_at").notNull(),
  duration: integer("duration").default(60), // Duration in minutes
  tokensCost: integer("tokens_cost").notNull(), // Tokens charged for this meeting
  status: text("status").default("scheduled"), // scheduled, completed, cancelled
  meetingUrl: text("meeting_url"), // Video meeting link
  createdAt: timestamp("created_at").defaultNow(),
});

export const applications = pgTable("applications", {
  id: varchar("id").primaryKey().default(sql`gen_random_uuid()`),
  issueid: integer("issueid").notNull().unique(), // Unique issue ID for the application
  name: text("name").notNull(),
  email: text("email").notNull(),
  mobileNo: text("mobile_no"), // Optional
  github: text("github"),
  linkedin: text("linkedin"),
  resume: text("resume").notNull(), // Resume as markdown text
  bearertoken: text("bearer_token").notNull().unique(), // Token for authentication
  createdAt: timestamp("created_at").defaultNow(),
});

export const questions = pgTable("questions", {
  id: varchar("id").primaryKey().default(sql`gen_random_uuid()`),
  issueid: integer("issueid").notNull(), // Reference to application issueid
  questionid: integer("questionid").notNull(), // Unique question ID within the issue
  question: text("question").notNull(),
  createdAt: timestamp("created_at").defaultNow(),
});

export const answers = pgTable("answers", {
  id: varchar("id").primaryKey().default(sql`gen_random_uuid()`),
  issueid: integer("issueid").notNull(), // Reference to application issueid
  questionid: integer("questionid").notNull(), // Reference to question
  answer: text("answer").notNull(),
  createdAt: timestamp("created_at").defaultNow(),
});

export const insertUserSchema = createInsertSchema(users).pick({
  username: true,
  password: true,
  email: true,
  firstName: true,
  lastName: true,
  tokens: true,
});

export const loginUserSchema = createInsertSchema(users).pick({
  username: true,
  password: true,
});

export const signupUserSchema = insertUserSchema.extend({
  confirmPassword: z.string(),
  // All fields required.
  email: z.string().min(1, "Email is required").email("Please enter a valid email"),
  firstName: z.string().min(1, "First name is required"),
  lastName: z.string().min(1, "Last name is required"),
  username: z.string().min(1, "Username is required"),
  password: z.string().min(1, "Password is required"),
}).refine((data) => data.password === data.confirmPassword, {
  message: "Passwords don't match",
  path: ["confirmPassword"],
});

export const forgotPasswordSchema = z.object({
  username: z.string().min(1, "Username is required"),
});

export const resetPasswordSchema = z.object({
  username: z.string().min(1, "Username is required"),
  newPassword: z.string().min(6, "Password must be at least 6 characters"),
  confirmPassword: z.string(),
}).refine((data) => data.newPassword === data.confirmPassword, {
  message: "Passwords don't match",
  path: ["confirmPassword"],
});

export const insertConversationSchema = createInsertSchema(conversations).pick({
  title: true,
});

export const insertMessageSchema = createInsertSchema(messages).pick({
  conversationId: true,
  role: true,
  content: true,
  source: true,
});

export const insertMoodPointSchema = createInsertSchema(moodPoints).pick({
  userId: true,
  wellness: true,
  severity: true,
  phq8: true,
  positive: true,
  conversationId: true,
  conversationTitle: true,
});

export const insertDocumentSchema = createInsertSchema(documents).pick({
  userId: true,
  fileName: true,
  fileType: true,
  fileSize: true,
  filePath: true,
});

export const insertMeetingSchema = createInsertSchema(meetings).pick({
  userId: true,
  lawyerId: true,
  scheduledAt: true,
  duration: true,
  tokensCost: true,
  status: true,
  meetingUrl: true,
});

export const insertApplicationSchema = createInsertSchema(applications).pick({
  issueid: true,
  name: true,
  email: true,
  mobileNo: true,
  github: true,
  linkedin: true,
  resume: true,
  bearertoken: true,
});

export const insertQuestionSchema = createInsertSchema(questions).pick({
  issueid: true,
  questionid: true,
  question: true,
});

export const insertAnswerSchema = createInsertSchema(answers).pick({
  issueid: true,
  questionid: true,
  answer: true,
});

export const applySchema = z.object({
  name: z.string().min(1, "Name is required"),
  email: z.string().email("Invalid email address"),
  mobileNo: z.string().optional(),
  github: z.union([z.string().url("Invalid GitHub URL"), z.literal("")]).optional(),
  linkedin: z.union([z.string().url("Invalid LinkedIn URL"), z.literal("")]).optional(),
  resume: z.string().min(1, "Resume is required"),
});

export const answerSchema = z.object({
  issueid: z.number().int().positive(),
  answers: z.array(z.object({
    questionid: z.number().int().positive(),
    answer: z.string().min(1, "Answer is required"),
  })),
});

export type InsertUser = z.infer<typeof insertUserSchema>;
export type LoginUser = z.infer<typeof loginUserSchema>;
export type SignupUser = z.infer<typeof signupUserSchema>;
export type ForgotPassword = z.infer<typeof forgotPasswordSchema>;
export type ResetPassword = z.infer<typeof resetPasswordSchema>;
export type User = typeof users.$inferSelect;
export type InsertConversation = z.infer<typeof insertConversationSchema>;
export type Conversation = typeof conversations.$inferSelect;
export type InsertMessage = z.infer<typeof insertMessageSchema>;
export type Message = typeof messages.$inferSelect;
export type InsertMoodPoint = z.infer<typeof insertMoodPointSchema>;
export type MoodPoint = typeof moodPoints.$inferSelect;
export type InsertDocument = z.infer<typeof insertDocumentSchema>;
export type Document = typeof documents.$inferSelect;
export type InsertMeeting = z.infer<typeof insertMeetingSchema>;
export type Meeting = typeof meetings.$inferSelect;
export type InsertApplication = z.infer<typeof insertApplicationSchema>;
export type Application = typeof applications.$inferSelect;
export type InsertQuestion = z.infer<typeof insertQuestionSchema>;
export type Question = typeof questions.$inferSelect;
export type InsertAnswer = z.infer<typeof insertAnswerSchema>;
export type Answer = typeof answers.$inferSelect;
export type ApplyRequest = z.infer<typeof applySchema>;
export type AnswerRequest = z.infer<typeof answerSchema>;
