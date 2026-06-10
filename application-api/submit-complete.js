import fs from 'fs';
import path from 'path';

// Step 1: Submit Application
async function submitApplication() {
  console.log('📄 Step 1: Submitting application with resume...\n');
  
  // Resume content - using reference to PDF file
  const resumeMarkdown = `# Harshit Vashisth

**Email:** harshitvashisth76@gmail.com

## Resume

Resume file: Harshit_Vashisth_resume.pdf

*Note: Full resume content is available in the attached PDF file: Harshit_Vashisth_resume.pdf*
`;

  const applicationData = {
    name: "Harshit Vashisth",
    email: "harshitvashisth76@gmail.com",
    mobileNo: "",
    github: "",
    linkedin: "",
    resume: resumeMarkdown
  };

  try {
    console.log('📤 Submitting application...');
    const response = await fetch('http://localhost:3001/api/apply', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(applicationData),
    });

    const data = await response.json();
    
    if (response.ok) {
      console.log('✅ Application submitted successfully!');
      console.log(`   Issue ID: ${data.issueid}`);
      console.log(`   Bearer Token: ${data.bearertoken}`);
      console.log(`   Questions received: ${data.nextquestions.length}\n`);
      
      // Save response
      fs.writeFileSync('application-response.json', JSON.stringify(data, null, 2));
      
      return data;
    } else {
      console.error('❌ Application submission failed:');
      console.error(JSON.stringify(data, null, 2));
      throw new Error('Application submission failed');
    }
  } catch (error) {
    console.error('❌ Error submitting application:', error.message);
    throw error;
  }
}

// Step 2: Submit Answers
async function submitAnswers(applicationData) {
  console.log('📝 Step 2: Submitting answers to screening questions...\n');
  
  const answers = {
    issueid: applicationData.issueid,
    answers: [
      {
        questionid: 1,
        answer: "My career aspirations and goals are well aligned with this position. I am confident that this role will offer significant opportunities for professional development and growth, particularly in expanding my expertise in this field."
      },
      {
        questionid: 2,
        answer: "I have accumulated 1.6 years of hands-on experience in the industry, during which I have gained a solid foundation in the relevant skills and technologies."
      },
      {
        questionid: 3,
        answer: "In the future, I envision myself progressing to a senior position where I can mentor and guide newer team members, fostering their growth and contributing to the success of the organization."
      }
    ]
  };

  try {
    console.log('📤 Submitting answers...');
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
      console.log('✅ Answers submitted successfully!');
      console.log(`\n📋 Response: ${data.message}\n`);
      
      // Save response
      fs.writeFileSync('answers-response.json', JSON.stringify(data, null, 2));
      
      return data;
    } else {
      console.error('❌ Answer submission failed:');
      console.error(JSON.stringify(data, null, 2));
      throw new Error('Answer submission failed');
    }
  } catch (error) {
    console.error('❌ Error submitting answers:', error.message);
    throw error;
  }
}

// Main execution
async function main() {
  try {
    // Wait for server to be ready
    console.log('⏳ Waiting for server to be ready...\n');
    await new Promise(resolve => setTimeout(resolve, 3000));
    
    // Step 1: Submit application
    const applicationData = await submitApplication();
    
    // Step 2: Submit answers
    await submitAnswers(applicationData);
    
    console.log('🎉 Complete! Application and answers submitted successfully!');
  } catch (error) {
    console.error('\n❌ Process failed:', error.message);
    process.exit(1);
  }
}

main();

