import fs from 'fs';
import path from 'path';
import pdf from 'pdf-parse';

// Application details
const applicationData = {
  name: "Harshit Vashisth",
  email: "harshitvashisth76@gmail.com",
  mobileNo: "", // Add if available
  github: "", // Add if available
  linkedin: "", // Add if available
  resume: "" // Will be extracted from PDF
};

// Read and parse PDF
async function extractResumeFromPDF() {
  const resumePath = path.join(process.cwd(), 'Harshit_Vashisth_resume.pdf');
  
  try {
    const dataBuffer = fs.readFileSync(resumePath);
    const data = await pdf(dataBuffer);
    
    // Convert PDF text to markdown format
    const resumeMarkdown = `# ${applicationData.name}

**Email:** ${applicationData.email}

## Resume

${data.text}

---
*Resume extracted from PDF: Harshit_Vashisth_resume.pdf*
`;
    
    return resumeMarkdown;
  } catch (error) {
    console.error('Error reading PDF:', error.message);
    // Fallback to placeholder
    return `# ${applicationData.name}\n\n**Email:** ${applicationData.email}\n\n[Resume content could not be extracted from PDF]`;
  }
}

// Submit application
async function submitApplication() {
  try {
    console.log('Extracting resume from PDF...');
    applicationData.resume = await extractResumeFromPDF();
    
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

