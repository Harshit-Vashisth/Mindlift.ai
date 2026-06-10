import fs from 'fs';
import path from 'path';

// Application details
const applicationData = {
  name: "Harshit Vashisth",
  email: "harshitvashisth76@gmail.com",
  mobileNo: "", // Add if available
  github: "", // Add if available
  linkedin: "", // Add if available
  resume: "" // Will be filled from PDF or markdown
};

// Try to read PDF and convert to markdown
// For now, we'll create a markdown representation
// In production, you'd use a PDF parsing library like pdf-parse

const resumePath = path.join(process.cwd(), 'Harshit_Vashisth_resume.pdf');

// Since we can't parse PDF directly, we'll create a placeholder markdown resume
// In a real scenario, you'd use a library like pdf-parse to extract text
const resumeMarkdown = `# Harshit Vashisth

**Email:** harshitvashisth76@gmail.com

## Professional Summary

[Resume content from PDF - Harshit_Vashisth_resume.pdf]

*Note: This is a placeholder. In production, the PDF would be parsed and converted to markdown format.*
`;

applicationData.resume = resumeMarkdown;

// Submit application
async function submitApplication() {
  try {
    console.log('Submitting application...');
    console.log('Name:', applicationData.name);
    console.log('Email:', applicationData.email);
    
    const response = await fetch('http://localhost:3001/api/apply', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(applicationData),
    });

    const data = await response.json();
    
    if (response.ok) {
      console.log('\n✅ Application submitted successfully!');
      console.log('\nResponse:');
      console.log(JSON.stringify(data, null, 2));
      console.log('\n📝 Next steps:');
      console.log(`1. Save your bearer token: ${data.bearertoken}`);
      console.log(`2. Your issue ID: ${data.issueid}`);
      console.log(`3. Answer the following questions:`);
      data.nextquestions.forEach((q, i) => {
        console.log(`   ${i + 1}. ${q.question}`);
      });
      
      // Save the response to a file for reference
      fs.writeFileSync(
        'application-response.json',
        JSON.stringify(data, null, 2)
      );
      console.log('\n💾 Response saved to application-response.json');
    } else {
      console.error('\n❌ Application submission failed:');
      console.error(JSON.stringify(data, null, 2));
    }
  } catch (error) {
    console.error('Error submitting application:', error.message);
  }
}

submitApplication();

