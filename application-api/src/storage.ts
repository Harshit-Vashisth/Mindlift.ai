import { randomUUID } from "crypto";
import type { Application, Question, Answer, InsertApplication, InsertQuestion, InsertAnswer } from "./schema";

export interface IStorage {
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
  private applications: Map<string, Application>;
  private questions: Map<string, Question>;
  private answers: Map<string, Answer>;
  private nextIssueId: number;

  constructor() {
    this.applications = new Map();
    this.questions = new Map();
    this.answers = new Map();
    this.nextIssueId = 1;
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

export const storage = new MemStorage();

