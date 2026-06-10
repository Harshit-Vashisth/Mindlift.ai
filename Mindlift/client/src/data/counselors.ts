export interface Counselor {
  id: string;
  fullName: string;
  specialties: string[];
  chatTokensPerMinute: number; // Tokens required per minute of chat
  meetingTokensPerHour: number; // Tokens required per hour of meeting
  currencyCode: string;
  bio: string;
  avatarUrl?: string;
  rating?: number; // 1-5 stars
  location?: string;
  status: 'online' | 'offline' | 'busy';
  availableSlots?: string[]; // Available meeting time slots
}

export const sampleCounselors: Counselor[] = [
  {
    id: "1",
    fullName: "Dr. Sarah Chen",
    specialties: ["Depression", "Anxiety", "Cognitive Behavioral Therapy"],
    chatTokensPerMinute: 5, // 5 tokens per minute of chat
    meetingTokensPerHour: 450, // 450 tokens per hour meeting
    currencyCode: "USD",
    bio: "Licensed clinical psychologist with 15+ years experience helping individuals navigate depression, anxiety, and mood disorders using evidence-based therapies.",
    rating: 5,
    location: "New York, NY",
    status: "online",
    availableSlots: ["2024-01-15T10:00:00", "2024-01-15T14:00:00", "2024-01-16T09:00:00", "2024-01-16T15:00:00"]
  },
  {
    id: "2", 
    fullName: "Dr. Marcus Rodriguez",
    specialties: ["Depression", "Trauma", "Mindfulness-Based Therapy"],
    chatTokensPerMinute: 4, // 4 tokens per minute of chat
    meetingTokensPerHour: 350, // 350 tokens per hour meeting
    currencyCode: "USD",
    bio: "Specializes in depression treatment, trauma recovery, and mindfulness-based interventions. Certified in EMDR and trauma-informed care.",
    rating: 4,
    location: "San Francisco, CA",
    status: "online",
    availableSlots: ["2024-01-15T11:00:00", "2024-01-15T16:00:00", "2024-01-17T10:00:00", "2024-01-17T14:00:00"]
  },
  {
    id: "3",
    fullName: "Dr. Emily Thompson",
    specialties: ["Depression", "Bipolar Disorder", "Dialectical Behavior Therapy"],
    chatTokensPerMinute: 6, // 6 tokens per minute of chat
    meetingTokensPerHour: 550, // 550 tokens per hour meeting
    currencyCode: "USD",
    bio: "Expert in mood disorders, depression, and bipolar disorder treatment. Certified in DBT and specializes in crisis intervention.",
    rating: 5,
    location: "Austin, TX", 
    status: "busy",
    availableSlots: ["2024-01-16T13:00:00", "2024-01-17T11:00:00", "2024-01-18T09:00:00"]
  },
  {
    id: "4",
    fullName: "Dr. James Wilson",
    specialties: ["Depression", "Grief Counseling", "Support Groups"],
    chatTokensPerMinute: 3, // 3 tokens per minute of chat
    meetingTokensPerHour: 300, // 300 tokens per hour meeting
    currencyCode: "USD",
    bio: "Compassionate therapist specializing in depression, grief, and loss. Facilitates support groups and provides individual counseling.",
    rating: 4,
    location: "Chicago, IL",
    status: "online",
    availableSlots: ["2024-01-15T13:00:00", "2024-01-16T10:00:00", "2024-01-16T16:00:00", "2024-01-17T09:00:00"]
  },
  {
    id: "5",
    fullName: "Dr. Lisa Park",
    specialties: ["Depression", "Postpartum Depression", "Women's Mental Health"],
    chatTokensPerMinute: 3, // 3 tokens per minute of chat
    meetingTokensPerHour: 280, // 280 tokens per hour meeting
    currencyCode: "USD",
    bio: "Specializes in depression, particularly postpartum depression and women's mental health. Warm, empathetic approach to therapy.",
    rating: 5,
    location: "Los Angeles, CA",
    status: "offline",
    availableSlots: ["2024-01-16T11:00:00", "2024-01-17T15:00:00", "2024-01-18T10:00:00"]
  }
];

export function formatTokenRate(tokens: number, type: 'chat' | 'meeting'): string {
  const unit = type === 'chat' ? 'min' : 'hr';
  return `${tokens} tokens/${unit}`;
}

export function formatMeetingRate(tokensPerHour: number): string {
  return `${tokensPerHour} tokens/hr`;
}

export function formatChatRate(tokensPerMinute: number): string {
  return `${tokensPerMinute} tokens/min`;
}

export function getCounselorById(id: string): Counselor | undefined {
  return sampleCounselors.find(counselor => counselor.id === id);
}

export function getAvailableCounselors(): Counselor[] {
  return sampleCounselors.filter(counselor => counselor.status === 'online');
}

