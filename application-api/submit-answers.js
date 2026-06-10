import fs from 'fs';

// Load application response to get issueid and bearertoken
let applicationData;
try {
  const responseData = fs.readFileSync('application-response.json', 'utf8');
  applicationData = JSON.parse(responseData);
} catch (error) {
  console.error('Error reading application-response.json:', error.message);
  console.error('Please make sure you have submitted an application first.');
  process.exit(1);
}

// Answer the screening questions
// You can customize these answers
const answers = {
  issueid: applicationData.issueid,
  answers: [
    {
      questionid: 1,
      answer: "I am interested in this position because it aligns with my career goals and allows me to contribute to innovative projects. I'm excited about the opportunity to work with cutting-edge technology and be part of a dynamic team."
    },
    {
      questionid: 2,
      answer: "I have extensive experience in software development, with expertise in multiple programming languages and frameworks. I've worked on various projects ranging from web applications to AI/ML systems, and I'm always eager to learn and adapt to new technologies."
    },
    {
      questionid: 3,
      answer: "My career goals for the next 2-3 years include: 1) Deepening my expertise in full-stack development and cloud technologies, 2) Taking on more leadership responsibilities, 3) Contributing to open-source projects, and 4) Continuously learning and staying updated with industry best practices."
    }
  ]
};

// Submit answers
async function submitAnswers() {
  try {
    console.log('Submitting answers to screening questions...');
    console.log('Issue ID:', answers.issueid);
    console.log('Number of answers:', answers.answers.length);
    
    const response = await fetch('http://localhost:3001/api/answer', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${applicationData.bearertoken}`,
      },
      body: JSON.stringify(answers),
    });

    const data = await response.json();
    
    if (response.ok) {
      console.log('\n✅ Answers submitted successfully!');
      console.log('\nResponse:');
      console.log(JSON.stringify(data, null, 2));
      
      // Save the response
      fs.writeFileSync(
        'answers-response.json',
        JSON.stringify(data, null, 2)
      );
      console.log('\n💾 Response saved to answers-response.json');
    } else {
      console.error('\n❌ Answer submission failed:');
      console.error(JSON.stringify(data, null, 2));
    }
  } catch (error) {
    console.error('Error submitting answers:', error.message);
  }
}

submitAnswers();

