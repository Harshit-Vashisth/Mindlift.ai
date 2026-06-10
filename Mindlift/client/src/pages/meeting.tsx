import { useState, useEffect } from "react";
import { useLocation } from "wouter";
import { VideoIcon, Mic, MicOff, Video, VideoOff, Phone, Users, Clock } from "lucide-react";
import { useAuth } from "@/contexts/auth-context";

interface MeetingInfo {
  meetingId: string;
  counselorName: string;
  counselorSpecialty: string;
  scheduledTime: string;
  duration: number;
  status: 'waiting' | 'active' | 'ended';
}

export function MeetingPage() {
  const [location, navigate] = useLocation();
  const { user } = useAuth();
  const [meetingInfo, setMeetingInfo] = useState<MeetingInfo | null>(null);
  const [isMuted, setIsMuted] = useState(false);
  const [isVideoOff, setIsVideoOff] = useState(false);
  const [meetingStarted, setMeetingStarted] = useState(false);
  const [timeRemaining, setTimeRemaining] = useState(0);

  // Extract meeting ID from URL
  const meetingId = new URLSearchParams(window.location.search).get('id') || '';

  useEffect(() => {
    // Mock meeting data - in a real app, this would come from the API
    const mockMeetingData: MeetingInfo = {
      meetingId,
      counselorName: "Sarah Chen",
      counselorSpecialty: "Cognitive Behavioral Therapy, Anxiety & Depression",
      scheduledTime: "2024-01-15T10:00:00",
      duration: 60,
      status: 'waiting'
    };
    
    setMeetingInfo(mockMeetingData);
    setTimeRemaining(mockMeetingData.duration * 60); // Convert to seconds
  }, [meetingId]);

  useEffect(() => {
    if (meetingStarted && timeRemaining > 0) {
      const timer = setInterval(() => {
        setTimeRemaining(prev => {
          if (prev <= 1) {
            setMeetingStarted(false);
            setMeetingInfo(prev => prev ? { ...prev, status: 'ended' } : null);
            return 0;
          }
          return prev - 1;
        });
      }, 1000);

      return () => clearInterval(timer);
    }
  }, [meetingStarted, timeRemaining]);

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  const startMeeting = () => {
    setMeetingStarted(true);
    setMeetingInfo(prev => prev ? { ...prev, status: 'active' } : null);
  };

  const endMeeting = () => {
    setMeetingStarted(false);
    setMeetingInfo(prev => prev ? { ...prev, status: 'ended' } : null);
    navigate('/chat');
  };

  if (!meetingInfo) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-center">
          <h1 className="text-2xl font-semibold mb-4">Meeting Not Found</h1>
          <p className="text-muted-foreground mb-6">The meeting you're looking for doesn't exist.</p>
          <button 
            onClick={() => navigate('/chat')}
            className="bg-primary text-primary-foreground px-6 py-2 rounded-lg hover:bg-primary/90"
          >
            Return to Chat
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <div className="bg-card border-b border-border p-4">
        <div className="flex items-center justify-between max-w-6xl mx-auto">
          <div>
            <h1 className="text-xl font-semibold">
              Counseling Session with {meetingInfo.counselorName}
            </h1>
            <p className="text-sm text-muted-foreground">
              {meetingInfo.counselorSpecialty}
            </p>
          </div>
          <div className="flex items-center gap-4">
            {meetingStarted && (
              <div className="flex items-center gap-2 text-sm">
                <Clock className="w-4 h-4" />
                {formatTime(timeRemaining)}
              </div>
            )}
            <div className="flex items-center gap-2 text-sm">
              <Users className="w-4 h-4" />
              {meetingStarted ? 'In Session' : 'Waiting'}
            </div>
          </div>
        </div>
      </div>

      {/* Main Meeting Area */}
      <div className="max-w-6xl mx-auto p-6">
        {meetingInfo.status === 'waiting' && !meetingStarted && (
          <div className="text-center py-20">
            <VideoIcon className="w-20 h-20 mx-auto mb-6 text-muted-foreground" />
            <h2 className="text-2xl font-semibold mb-4">
              Ready to join your consultation?
            </h2>
            <p className="text-muted-foreground mb-8 max-w-md mx-auto">
              Your session with {meetingInfo.counselorName} is scheduled for {meetingInfo.duration} minutes.
              Click the button below when you're ready to start.
            </p>
            <button 
              onClick={startMeeting}
              className="bg-green-600 text-white px-8 py-3 rounded-lg hover:bg-green-700 transition-colors flex items-center gap-2 mx-auto"
              data-testid="button-start-meeting"
            >
              <VideoIcon className="w-5 h-5" />
              Start Consultation
            </button>
          </div>
        )}

        {meetingStarted && meetingInfo.status === 'active' && (
          <div>
            {/* Video Area */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
              {/* Counselor Video */}
              <div className="bg-gradient-to-br from-blue-500 to-purple-600 rounded-lg aspect-video flex items-center justify-center relative">
                <div className="text-white text-center">
                  <div className="w-20 h-20 bg-white/20 rounded-full flex items-center justify-center mx-auto mb-4">
                    <span className="text-2xl font-semibold">
                      {meetingInfo.counselorName.split(' ').map(n => n[0]).join('')}
                    </span>
                  </div>
                  <p className="font-medium">{meetingInfo.counselorName}</p>
                  <p className="text-sm opacity-90">Counselor</p>
                </div>
                <div className="absolute bottom-4 left-4 bg-black/50 text-white px-3 py-1 rounded text-sm">
                  🔴 Live
                </div>
              </div>

              {/* User Video */}
              <div className="bg-gradient-to-br from-green-500 to-blue-600 rounded-lg aspect-video flex items-center justify-center relative">
                <div className="text-white text-center">
                  <div className="w-20 h-20 bg-white/20 rounded-full flex items-center justify-center mx-auto mb-4">
                    <span className="text-2xl font-semibold">
                      {user?.username?.charAt(0).toUpperCase() || 'U'}
                    </span>
                  </div>
                  <p className="font-medium">{user?.firstName || user?.username || 'You'}</p>
                  <p className="text-sm opacity-90">Client</p>
                </div>
                {isVideoOff && (
                  <div className="absolute inset-0 bg-gray-800 rounded-lg flex items-center justify-center">
                    <VideoOff className="w-8 h-8 text-gray-400" />
                  </div>
                )}
              </div>
            </div>

            {/* Meeting Controls */}
            <div className="flex items-center justify-center gap-4">
              <button 
                onClick={() => setIsMuted(!isMuted)}
                className={`p-4 rounded-full transition-colors ${
                  isMuted ? 'bg-red-500 hover:bg-red-600' : 'bg-gray-600 hover:bg-gray-700'
                }`}
                data-testid="button-toggle-mic"
              >
                {isMuted ? <MicOff className="w-6 h-6 text-white" /> : <Mic className="w-6 h-6 text-white" />}
              </button>

              <button 
                onClick={() => setIsVideoOff(!isVideoOff)}
                className={`p-4 rounded-full transition-colors ${
                  isVideoOff ? 'bg-red-500 hover:bg-red-600' : 'bg-gray-600 hover:bg-gray-700'
                }`}
                data-testid="button-toggle-video"
              >
                {isVideoOff ? <VideoOff className="w-6 h-6 text-white" /> : <Video className="w-6 h-6 text-white" />}
              </button>

              <button 
                onClick={endMeeting}
                className="p-4 rounded-full bg-red-500 hover:bg-red-600 transition-colors"
                data-testid="button-end-meeting"
              >
                <Phone className="w-6 h-6 text-white" />
              </button>
            </div>

            {/* Meeting Info */}
            <div className="mt-8 text-center">
              <p className="text-sm text-muted-foreground">
                This is a mock video meeting interface. In a real implementation, this would connect to a video conferencing service.
              </p>
            </div>
          </div>
        )}

        {meetingInfo.status === 'ended' && (
          <div className="text-center py-20">
            <div className="w-20 h-20 bg-green-100 dark:bg-green-900/20 rounded-full flex items-center justify-center mx-auto mb-6">
              <VideoIcon className="w-10 h-10 text-green-600" />
            </div>
            <h2 className="text-2xl font-semibold mb-4">
              Session Completed
            </h2>
            <p className="text-muted-foreground mb-8 max-w-md mx-auto">
              Thank you for your session with {meetingInfo.counselorName}.
              A summary and any follow-up actions will be sent to your email.
            </p>
            <button 
              onClick={() => navigate('/chat')}
              className="bg-primary text-primary-foreground px-6 py-2 rounded-lg hover:bg-primary/90"
              data-testid="button-return-chat"
            >
              Return to Chat
            </button>
          </div>
        )}
      </div>
    </div>
  );
}