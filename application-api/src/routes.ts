import type { Express } from "express";
import { storage } from "./storage";
import { applySchema, answerSchema } from "./schema";
import { nanoid } from "nanoid";

export function registerRoutes(app: Express) {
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
      const application = req.application;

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

  // Health check endpoint
  app.get('/health', (req, res) => {
    res.json({ status: 'ok', service: 'application-api' });
  });
}

