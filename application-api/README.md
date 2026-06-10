# Application API

Standalone API service for handling job applications and screening questions.

## Features

- Submit job applications
- Answer screening questions
- Bearer token authentication
- Email uniqueness validation
- In-memory storage (can be extended to use a database)

## Installation

```bash
npm install
```

## Development

```bash
npm run dev
```

The server will start on port 3001 (or the PORT environment variable if set).

## Production

```bash
npm run build
npm start
```

## API Endpoints

### POST /api/apply

Submit a job application.

**Request Body:**
```json
{
  "name": "John Doe",
  "email": "john.doe@example.com",
  "mobileNo": "+1234567890",
  "github": "https://github.com/johndoe",
  "linkedin": "https://linkedin.com/in/johndoe",
  "resume": "# Resume\n\n## Experience\n..."
}
```

**Response:**
```json
{
  "success": true,
  "issueid": 1,
  "bearertoken": "abc123...",
  "nextquestions": [
    {
      "questionid": 1,
      "question": "Why are you interested in this position?"
    }
  ],
  "instructions": "Please answer the following screening questions..."
}
```

### POST /api/answer

Submit answers to screening questions.

**Headers:**
```
Authorization: Bearer <token_from_apply_response>
```

**Request Body:**
```json
{
  "issueid": 1,
  "answers": [
    {
      "questionid": 1,
      "answer": "I am interested because..."
    }
  ]
}
```

**Response:**
```json
{
  "success": true,
  "message": "Our team will be notified and review your submission and get back to you."
}
```

### GET /health

Health check endpoint.

**Response:**
```json
{
  "status": "ok",
  "service": "application-api"
}
```

## Environment Variables

- `PORT`: Server port (default: 3001)

## Customization

You can customize the default screening questions in `src/routes.ts` (lines 40-44).

