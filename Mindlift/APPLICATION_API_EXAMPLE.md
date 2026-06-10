# Application API Usage Guide

This guide demonstrates how to use the application endpoints.

## Base URL

The base URL for your application is:
- **Development**: `http://localhost:5000` (or your configured PORT)
- **Production**: `https://recruiter-sandy.vercel.app` (or your deployed URL)

## Step 1: Submit Your Application

Make a POST request to `/api/apply` with your application details.

### Request

```bash
curl -X POST https://recruiter-sandy.vercel.app/api/apply \
  -H "Content-Type: application/json" \
  -d '{
    "name": "John Doe",
    "email": "john.doe@example.com",
    "mobileNo": "+1234567890",
    "github": "https://github.com/johndoe",
    "linkedin": "https://linkedin.com/in/johndoe",
    "resume": "# John Doe\n\n## Experience\n\nSoftware Engineer at Company X..."
  }'
```

### JavaScript/TypeScript Example

```typescript
const response = await fetch('https://recruiter-sandy.vercel.app/api/apply', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    name: 'John Doe',
    email: 'john.doe@example.com',
    mobileNo: '+1234567890',
    github: 'https://github.com/johndoe',
    linkedin: 'https://linkedin.com/in/johndoe',
    resume: '# John Doe\n\n## Experience\n\nSoftware Engineer at Company X...',
  }),
});

const data = await response.json();
console.log(data);
// {
//   success: true,
//   issueid: 1,
//   bearertoken: "abc123...",
//   nextquestions: [
//     { questionid: 1, question: "Why are you interested in this position?" },
//     { questionid: 2, question: "What relevant experience do you have?" },
//     { questionid: 3, question: "What are your career goals for the next 2-3 years?" }
//   ],
//   instructions: "Please answer the following screening questions..."
// }

// Save these values for Step 2
const { issueid, bearertoken, nextquestions } = data;
```

### Response

**Success (200 OK):**
```json
{
  "success": true,
  "issueid": 1,
  "bearertoken": "abc123xyz...",
  "nextquestions": [
    {
      "questionid": 1,
      "question": "Why are you interested in this position?"
    },
    {
      "questionid": 2,
      "question": "What relevant experience do you have?"
    },
    {
      "questionid": 3,
      "question": "What are your career goals for the next 2-3 years?"
    }
  ],
  "instructions": "Please answer the following screening questions..."
}
```

**Error (400/409/500):**
```json
{
  "success": false,
  "error": "Error message here"
}
```

## Step 2: Answer Screening Questions

Make a POST request to `/api/answer` with your answers. You must include the bearer token from Step 1 in the Authorization header.

### Request

```bash
curl -X POST https://recruiter-sandy.vercel.app/api/answer \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_BEARER_TOKEN_FROM_STEP_1" \
  -d '{
    "issueid": 1,
    "answers": [
      {
        "questionid": 1,
        "answer": "I am interested in this position because..."
      },
      {
        "questionid": 2,
        "answer": "I have 5 years of experience in..."
      },
      {
        "questionid": 3,
        "answer": "My career goals include..."
      }
    ]
  }'
```

### JavaScript/TypeScript Example

```typescript
const response = await fetch('https://recruiter-sandy.vercel.app/api/answer', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${bearertoken}`, // From Step 1
  },
  body: JSON.stringify({
    issueid: issueid, // From Step 1
    answers: [
      {
        questionid: 1,
        answer: 'I am interested in this position because...',
      },
      {
        questionid: 2,
        answer: 'I have 5 years of experience in...',
      },
      {
        questionid: 3,
        answer: 'My career goals include...',
      },
    ],
  }),
});

const data = await response.json();
console.log(data);
// {
//   success: true,
//   message: "Our team will be notified and review your submission and get back to you."
// }
```

### Response

**Success (200 OK):**
```json
{
  "success": true,
  "message": "Our team will be notified and review your submission and get back to you."
}
```

**Error (400/401/500):**
```json
{
  "success": false,
  "error": "Error message here"
}
```

## Field Requirements

### Application Fields (`/api/apply`)

- **name** (string, required): Your full name
- **email** (string, required): Valid email address (must be unique)
- **mobileNo** (string, optional): Your mobile number
- **github** (string, optional): Link to your GitHub profile (must be valid URL if provided)
- **linkedin** (string, optional): Link to your LinkedIn profile (must be valid URL if provided)
- **resume** (string, required): Your resume formatted as markdown text

### Answer Fields (`/api/answer`)

- **issueid** (number, required): The issue ID from Step 1
- **answers** (array, required): Array of answer objects
  - **questionid** (number, required): The question ID from Step 1
  - **answer** (string, required): Your answer to the question

## Error Handling

### Common Error Codes

- **400 Bad Request**: Invalid request data (missing fields, invalid format)
- **401 Unauthorized**: Missing or invalid bearer token
- **409 Conflict**: Email already exists (for `/api/apply`)
- **500 Internal Server Error**: Server error

### Example Error Response

```json
{
  "success": false,
  "error": "An application with this email already exists"
}
```

## Complete Example Flow

```typescript
// Step 1: Submit Application
async function submitApplication() {
  const applyResponse = await fetch('https://recruiter-sandy.vercel.app/api/apply', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      name: 'Jane Smith',
      email: 'jane.smith@example.com',
      mobileNo: '+1234567890',
      github: 'https://github.com/janesmith',
      linkedin: 'https://linkedin.com/in/janesmith',
      resume: '# Jane Smith\n\n## Summary\n\nExperienced developer...',
    }),
  });

  if (!applyResponse.ok) {
    const error = await applyResponse.json();
    throw new Error(error.error);
  }

  const applyData = await applyResponse.json();
  return applyData;
}

// Step 2: Answer Questions
async function submitAnswers(issueid: number, bearertoken: string, questions: any[]) {
  const answers = questions.map((q, index) => ({
    questionid: q.questionid,
    answer: `My answer to question ${index + 1}...`, // Replace with actual answers
  }));

  const answerResponse = await fetch('https://recruiter-sandy.vercel.app/api/answer', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${bearertoken}`,
    },
    body: JSON.stringify({
      issueid,
      answers,
    }),
  });

  if (!answerResponse.ok) {
    const error = await answerResponse.json();
    throw new Error(error.error);
  }

  return await answerResponse.json();
}

// Complete flow
async function completeApplication() {
  try {
    // Step 1
    const application = await submitApplication();
    console.log('Application submitted:', application);

    // Step 2
    const result = await submitAnswers(
      application.issueid,
      application.bearertoken,
      application.nextquestions
    );
    console.log('Answers submitted:', result);
  } catch (error) {
    console.error('Error:', error);
  }
}
```


