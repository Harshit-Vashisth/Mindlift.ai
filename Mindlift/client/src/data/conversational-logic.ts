// MindLift AI - Conversational Logic & User Flow

// Scenario types for mental health and depression
export enum ScenarioType {
  DEPRESSION_SYMPTOMS = 'depression_symptoms',
  ANXIETY_PANIC = 'anxiety_panic',
  SUICIDAL_THOUGHTS = 'suicidal_thoughts',
  SLEEP_DISTURBANCES = 'sleep_disturbances',
  RELATIONSHIP_STRESS = 'relationship_stress',
  WORK_STRESS = 'work_stress',
  GRIEF_LOSS = 'grief_loss',
  GENERAL_INTAKE = 'general_intake'
}

// Detect scenario type from user input
export function detectScenario(input: string): ScenarioType {
  const lowerInput = input.toLowerCase();
  
  // Suicidal thoughts - highest priority for safety
  if (lowerInput.includes('suicide') || lowerInput.includes('kill myself') || 
      lowerInput.includes('end it all') || lowerInput.includes('not worth living') ||
      lowerInput.includes('hurt myself') || lowerInput.includes('want to die')) {
    return ScenarioType.SUICIDAL_THOUGHTS;
  }
  
  // Depression symptoms
  if (lowerInput.includes('sad') || lowerInput.includes('hopeless') || 
      lowerInput.includes('depressed') || lowerInput.includes('down') ||
      lowerInput.includes('worthless') || lowerInput.includes('empty') ||
      lowerInput.includes('nothing matters') || lowerInput.includes('no point')) {
    return ScenarioType.DEPRESSION_SYMPTOMS;
  }
  
  // Anxiety and panic
  if (lowerInput.includes('anxious') || lowerInput.includes('anxiety') ||
      lowerInput.includes('worried') || lowerInput.includes('panic') ||
      lowerInput.includes('overwhelmed') || lowerInput.includes('stressed') ||
      lowerInput.includes('racing thoughts') || lowerInput.includes('can\'t breathe')) {
    return ScenarioType.ANXIETY_PANIC;
  }
  
  // Sleep disturbances
  if (lowerInput.includes('sleep') || lowerInput.includes('insomnia') ||
      lowerInput.includes('tired') || lowerInput.includes('exhausted') ||
      lowerInput.includes('can\'t sleep') || lowerInput.includes('wake up') ||
      lowerInput.includes('fatigue') || lowerInput.includes('energy')) {
    return ScenarioType.SLEEP_DISTURBANCES;
  }
  
  // Relationship stress
  if (lowerInput.includes('relationship') || lowerInput.includes('partner') ||
      lowerInput.includes('spouse') || lowerInput.includes('family') ||
      lowerInput.includes('friend') || lowerInput.includes('lonely') ||
      lowerInput.includes('isolated') || lowerInput.includes('withdraw')) {
    return ScenarioType.RELATIONSHIP_STRESS;
  }
  
  // Work stress
  if (lowerInput.includes('work') || lowerInput.includes('job') ||
      lowerInput.includes('boss') || lowerInput.includes('colleague') ||
      lowerInput.includes('career') || lowerInput.includes('pressure') ||
      lowerInput.includes('deadline') || lowerInput.includes('burnout')) {
    return ScenarioType.WORK_STRESS;
  }
  
  // Grief and loss
  if (lowerInput.includes('grief') || lowerInput.includes('loss') ||
      lowerInput.includes('death') || lowerInput.includes('died') ||
      lowerInput.includes('passed away') || lowerInput.includes('mourning') ||
      lowerInput.includes('bereavement') || lowerInput.includes('missing')) {
    return ScenarioType.GRIEF_LOSS;
  }
  
  return ScenarioType.GENERAL_INTAKE;
}

// Detect location (state) - keeping this for potential future use, but not critical for mental health
export function detectState(input: string): string | null {
  // For mental health, location is less critical than for legal matters
  // But we can keep this function for potential future use
  return null;
}

// Get tailored questions based on scenario
export function getScenarioQuestions(scenario: ScenarioType, state: string | null, questionNumber: 1 | 2 | 3): string {
  switch (scenario) {
    case ScenarioType.SUICIDAL_THOUGHTS:
      if (questionNumber === 1) {
        return "I'm really concerned about what you're sharing. Your safety is my top priority. Are you having thoughts of ending your life right now? If you're in immediate danger, please call 911 or the 988 Suicide & Crisis Lifeline right away.";
      } else if (questionNumber === 2) {
        return "Thank you for being honest with me. Have you made any plans or taken any steps to harm yourself? I want to make sure you're safe and can get the immediate help you need.";
      } else {
        return "I understand this is incredibly difficult. Do you have someone you can reach out to right now - a friend, family member, or mental health professional? You don't have to face this alone.";
      }
      
    case ScenarioType.DEPRESSION_SYMPTOMS:
      if (questionNumber === 1) {
        return "I hear that you're struggling with feelings of sadness and hopelessness. This sounds really difficult. How long have you been feeling this way? Have these feelings been persistent for more than two weeks?";
      } else if (questionNumber === 2) {
        return "Thank you for sharing that. Depression can affect many areas of life. Are there specific things that have become harder to do, like sleeping, eating, working, or spending time with people you care about?";
      } else {
        return "I appreciate you opening up. Have you noticed any changes in your interest in activities you used to enjoy, or changes in your energy levels? These can be important signs of depression.";
      }
      
    case ScenarioType.ANXIETY_PANIC:
      if (questionNumber === 1) {
        return "It sounds like you're dealing with anxiety or worry. That can be really overwhelming. Can you tell me more about what's been making you feel anxious? Are there specific situations or thoughts that trigger these feelings?";
      } else if (questionNumber === 2) {
        return "Thank you. Anxiety can manifest in different ways. Have you experienced any physical symptoms like racing heart, difficulty breathing, or feeling like you're going to have a panic attack?";
      } else {
        return "I understand. How much is this anxiety interfering with your daily life - your work, relationships, or ability to do things you need to do?";
      }
      
    case ScenarioType.SLEEP_DISTURBANCES:
      if (questionNumber === 1) {
        return "Sleep problems are very common with depression and can really impact how you feel. Can you tell me more about your sleep - are you having trouble falling asleep, staying asleep, or sleeping too much?";
      } else if (questionNumber === 2) {
        return "Thank you. How long have you been experiencing these sleep issues? Have you noticed any connection between your sleep problems and your mood or energy levels?";
      } else {
        return "I see. Sleep and mood are closely connected. Are there any worries or thoughts that keep you up at night, or do you find it hard to quiet your mind when you try to sleep?";
      }
      
    case ScenarioType.RELATIONSHIP_STRESS:
      if (questionNumber === 1) {
        return "Relationship difficulties can contribute significantly to depression and emotional distress. Can you tell me a bit about what's been going on in your relationships? Is this with family, friends, or a romantic partner?";
      } else if (questionNumber === 2) {
        return "Thank you for sharing. How is this relationship stress affecting your daily life and your mood? Have you found yourself withdrawing from relationships or feeling isolated?";
      } else {
        return "I understand relationships can be complex. Have you been able to talk about these concerns with anyone, or do you feel like you're dealing with this alone?";
      }
      
    case ScenarioType.WORK_STRESS:
      if (questionNumber === 1) {
        return "Work stress can be a major contributor to depression and anxiety. Can you tell me more about what's been stressful at work? Is it workload, relationships with colleagues, or something else?";
      } else if (questionNumber === 2) {
        return "Thank you. How is this work stress affecting you outside of work hours? Are you able to leave work stress at work, or does it follow you home and affect your personal life?";
      } else {
        return "I see. Work stress can really take a toll. Have you noticed changes in your mood, sleep, or interest in things because of work stress?";
      }
      
    case ScenarioType.GRIEF_LOSS:
      if (questionNumber === 1) {
        return "I'm so sorry you're going through this. Grief and loss are incredibly painful experiences. Can you tell me a bit about what you've lost? It's okay if it's hard to talk about.";
      } else if (questionNumber === 2) {
        return "Thank you for sharing that with me. Grief can affect people in many different ways. How long ago was this loss, and how are you coping day to day?";
      } else {
        return "I understand grief can be overwhelming. Have you noticed symptoms of depression - like persistent sadness, loss of interest in things, or changes in sleep or appetite - alongside your grief?";
      }
      
    case ScenarioType.GENERAL_INTAKE:
    default:
        if (questionNumber === 1) {
        return "Thank you for reaching out. I'm here to support you with your mental health concerns. Can you tell me a bit about what's been on your mind lately? What brought you here today?";
        } else if (questionNumber === 2) {
        return "I appreciate you sharing that. Mental health struggles can affect many areas of life. Are there specific symptoms you've been experiencing - like changes in mood, sleep, energy, or interest in activities?";
      } else {
        return "Thank you. Before we continue, is there anything else about what you're going through that feels important for me to know? I want to make sure I understand your situation as best as I can.";
      }
  }
}

// Disclaimers
export const INITIAL_DISCLAIMER = "Welcome to MindLift AI. I'm here to support you with your mental health and depression concerns. Please note that I am an AI assistant and cannot provide professional medical diagnosis or treatment. All information is for educational and support purposes only. If you're experiencing a mental health crisis, please contact 988 Suicide & Crisis Lifeline or seek immediate professional help. For ongoing support, I recommend connecting with a licensed mental health counselor.";

export const RESPONSE_DISCLAIMER = "\n\n**Disclaimer:** This is not a substitute for professional mental health care. The information provided is for educational and support purposes only. Please consult a licensed mental health professional for diagnosis and treatment of depression or other mental health conditions.";

// Conversation state tracking
export interface ConversationState {
  scenario: ScenarioType;
  detectedState: string | null;
  currentQuestionNumber: number;
  userResponses: string[];
}

export function initializeConversationState(initialMessage: string): ConversationState {
  return {
    scenario: detectScenario(initialMessage),
    detectedState: detectState(initialMessage),
    currentQuestionNumber: 1,
    userResponses: [initialMessage]
  };
}

export function updateConversationState(
  state: ConversationState,
  userMessage: string
): ConversationState {
  // Update detected state if not already found
  const newState = state.detectedState || detectState(userMessage);
  
  return {
    ...state,
    detectedState: newState,
    currentQuestionNumber: state.currentQuestionNumber + 1,
    userResponses: [...state.userResponses, userMessage]
  };
}

export function getNextQuestion(state: ConversationState): string {
  if (state.currentQuestionNumber <= 3) {
    return getScenarioQuestions(
      state.scenario,
      state.detectedState,
      state.currentQuestionNumber as 1 | 2 | 3
    );
  }
  
  // After 3 questions, provide substantive response
  return '';
}
