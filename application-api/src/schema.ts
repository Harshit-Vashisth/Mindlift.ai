import { z } from "zod";

// Application types
export interface Application {
  id: string;
  issueid: number;
  name: string;
  email: string;
  mobileNo: string | null;
  github: string | null;
  linkedin: string | null;
  resume: string;
  bearertoken: string;
  createdAt: Date;
}

export interface Question {
  id: string;
  issueid: number;
  questionid: number;
  question: string;
  createdAt: Date;
}

export interface Answer {
  id: string;
  issueid: number;
  questionid: number;
  answer: string;
  createdAt: Date;
}

export interface InsertApplication {
  issueid: number;
  name: string;
  email: string;
  mobileNo: string | null;
  github: string | null;
  linkedin: string | null;
  resume: string;
  bearertoken: string;
}

export interface InsertQuestion {
  issueid: number;
  questionid: number;
  question: string;
}

export interface InsertAnswer {
  issueid: number;
  questionid: number;
  answer: string;
}

// Validation schemas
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

export type ApplyRequest = z.infer<typeof applySchema>;
export type AnswerRequest = z.infer<typeof answerSchema>;

