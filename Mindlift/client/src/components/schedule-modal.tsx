import { useState } from "react";
import { Calendar, Clock, X, VideoIcon } from "lucide-react";
import { type Counselor, formatMeetingRate } from "@/data/counselors";
import { format, parse } from "date-fns";

interface ScheduleModalProps {
  isOpen: boolean;
  onClose: () => void;
  counselor: Counselor;
  userTokens: number;
  onBookMeeting?: (slot: string, tokensCost: number) => void;
}

export function ScheduleModal({ isOpen, onClose, counselor, userTokens, onBookMeeting }: ScheduleModalProps) {
  const [selectedSlot, setSelectedSlot] = useState<string | null>(null);
  const [duration, setDuration] = useState(60); // Default 1 hour

  if (!isOpen) return null;

  const tokensCost = Math.floor((duration / 60) * counselor.meetingTokensPerHour);
  const canAfford = userTokens >= tokensCost;

  const handleBookMeeting = () => {
    if (selectedSlot && canAfford) {
      onBookMeeting?.(selectedSlot, tokensCost);
      onClose();
    }
  };

  const formatTimeSlot = (isoString: string) => {
    try {
      const date = new Date(isoString);
      return format(date, "MMM dd, yyyy 'at' h:mm a");
    } catch {
      return isoString;
    }
  };

  const generateMeetingUrl = () => {
    // Generate a mock meeting URL for now
    const meetingId = Math.random().toString(36).substring(2, 15);
    return `https://meet.example.com/${meetingId}`;
  };

  return (
    <div 
      className="fixed inset-0 bg-background/95 backdrop-blur-sm z-50 flex items-center justify-center p-4"
      data-testid="schedule-modal"
      onClick={onClose}
    >
      <div 
        className="bg-card rounded-xl w-full max-w-md max-h-[80vh] flex flex-col"
        onClick={e => e.stopPropagation()}
      >
        <div className="p-6 border-b border-border">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-semibold">Schedule Meeting</h3>
            <button 
              onClick={onClose}
              className="p-1 hover:bg-accent rounded-lg transition-colors"
              data-testid="button-close-schedule"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
          <div className="mt-2">
            <p className="text-sm text-muted-foreground">
              Book a meeting with {counselor.fullName}
            </p>
            <p className="text-xs text-muted-foreground mt-1">
              {counselor.specialties.join(", ")}
            </p>
          </div>
        </div>
        
        <div className="flex-1 overflow-y-auto p-6">
          {/* Duration Selection */}
          <div className="mb-6">
            <label className="text-sm font-medium mb-3 block">
              <Clock className="w-4 h-4 inline mr-2" />
              Meeting Duration
            </label>
            <div className="grid grid-cols-3 gap-2">
              {[30, 60, 90].map((mins) => (
                <button
                  key={mins}
                  onClick={() => setDuration(mins)}
                  className={`p-2 text-sm rounded border transition-colors ${
                    duration === mins 
                      ? 'border-primary bg-primary/10 text-primary' 
                      : 'border-border hover:bg-accent'
                  }`}
                  data-testid={`button-duration-${mins}`}
                >
                  {mins} min
                </button>
              ))}
            </div>
          </div>

          {/* Token Cost */}
          <div className="mb-6 p-3 bg-muted rounded-lg">
            <div className="flex items-center justify-between text-sm">
              <span>Meeting Cost:</span>
              <span className="font-medium">{tokensCost} tokens</span>
            </div>
            <div className="flex items-center justify-between text-sm mt-1">
              <span>Your Balance:</span>
              <span className={`font-medium ${canAfford ? 'text-green-600' : 'text-red-600'}`}>
                {userTokens} tokens
              </span>
            </div>
            {!canAfford && (
              <p className="text-xs text-red-600 mt-2">
                ⚠️ Insufficient tokens. You need {tokensCost - userTokens} more tokens.
              </p>
            )}
          </div>

          {/* Available Slots */}
          <div>
            <label className="text-sm font-medium mb-3 block">
              <Calendar className="w-4 h-4 inline mr-2" />
              Available Time Slots
            </label>
            <div className="space-y-2">
              {counselor.availableSlots?.map((slot, index) => (
                <button
                  key={index}
                  onClick={() => setSelectedSlot(slot)}
                  disabled={!canAfford}
                  className={`w-full p-3 text-left rounded border transition-colors ${
                    selectedSlot === slot
                      ? 'border-primary bg-primary/10 text-primary'
                      : canAfford
                      ? 'border-border hover:bg-accent'
                      : 'border-border bg-muted text-muted-foreground cursor-not-allowed'
                  }`}
                  data-testid={`button-slot-${index}`}
                >
                  <div className="font-medium">{formatTimeSlot(slot)}</div>
                  <div className="text-xs text-muted-foreground">
                    {duration} minutes • {tokensCost} tokens
                  </div>
                </button>
              )) || (
                <p className="text-sm text-muted-foreground text-center py-4">
                  No available slots at the moment.
                </p>
              )}
            </div>
          </div>
        </div>
        
        <div className="p-6 border-t border-border">
          <div className="flex gap-3">
            <button 
              onClick={onClose}
              className="flex-1 py-2 px-4 rounded-lg border border-border hover:bg-accent transition-colors"
              data-testid="button-cancel-schedule"
            >
              Cancel
            </button>
            <button 
              onClick={handleBookMeeting}
              disabled={!selectedSlot || !canAfford}
              className="flex-1 py-2 px-4 rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
              data-testid="button-book-meeting"
            >
              <VideoIcon className="w-4 h-4" />
              Book Meeting
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}