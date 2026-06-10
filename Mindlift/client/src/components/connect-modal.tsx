import { User, Star, MapPin, Circle, ChevronRight } from "lucide-react";
import { sampleCounselors, formatChatRate, formatMeetingRate, type Counselor } from "@/data/counselors";

interface ConnectModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSelectCounselor?: (counselor: Counselor) => void;
}

export function ConnectModal({ isOpen, onClose, onSelectCounselor }: ConnectModalProps) {
  if (!isOpen) return null;

  const handleSelectCounselor = (counselor: Counselor) => {
    onSelectCounselor?.(counselor);
    onClose();
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'online': return 'text-green-500';
      case 'busy': return 'text-yellow-500';
      case 'offline': return 'text-gray-500';
      default: return 'text-gray-500';
    }
  };

  const getStatusText = (status: string) => {
    switch (status) {
      case 'online': return 'Available';
      case 'busy': return 'Busy';
      case 'offline': return 'Offline';
      default: return 'Unknown';
    }
  };

  return (
    <div 
      className="fixed inset-0 bg-background/95 backdrop-blur-sm z-50 flex items-center justify-center p-4"
      data-testid="connect-modal"
      onClick={onClose}
    >
      <div 
        className="bg-card rounded-xl w-full max-w-sm md:max-w-md lg:max-w-lg xl:max-w-xl max-h-[80vh] md:max-h-[85vh] flex flex-col"
        onClick={e => e.stopPropagation()}
      >
        <div className="p-6 border-b border-border">
          <h3 className="text-lg font-semibold">Select a Counselor</h3>
          <p className="text-muted-foreground text-sm mt-1">
            Choose from our available mental health professionals
          </p>
        </div>
        
        <div className="flex-1 overflow-y-auto">
          {sampleCounselors.map((counselor) => (
            <button
              key={counselor.id}
              onClick={() => handleSelectCounselor(counselor)}
              className="w-full p-4 border-b border-border hover:bg-accent transition-colors text-left"
              data-testid={`button-select-counselor-${counselor.id}`}
              disabled={counselor.status === 'offline'}
            >
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <h4 className="font-medium">{counselor.fullName}</h4>
                    {counselor.rating && (
                      <div className="flex items-center gap-1">
                        <Star className="w-3 h-3 fill-yellow-400 text-yellow-400" />
                        <span className="text-xs text-muted-foreground">{counselor.rating}</span>
                      </div>
                    )}
                  </div>
                  
                  <div className="flex items-center gap-2 mb-2">
                    <Circle className={`w-2 h-2 fill-current ${getStatusColor(counselor.status)}`} />
                    <span className={`text-xs ${getStatusColor(counselor.status)}`}>
                      {getStatusText(counselor.status)}
                    </span>
                    {counselor.location && (
                      <>
                        <span className="text-xs text-muted-foreground">•</span>
                        <div className="flex items-center gap-1">
                          <MapPin className="w-3 h-3 text-muted-foreground" />
                          <span className="text-xs text-muted-foreground">{counselor.location}</span>
                        </div>
                      </>
                    )}
                  </div>
                  
                  <p className="text-xs text-muted-foreground mb-2">
                    {counselor.specialties.join(", ")}
                  </p>
                  
                  <div className="text-sm font-medium text-primary">
                    Chat: {formatChatRate(counselor.chatTokensPerMinute)} | Meet: {formatMeetingRate(counselor.meetingTokensPerHour)}
                  </div>
                </div>
                
                <ChevronRight className="w-5 h-5 text-muted-foreground ml-2 flex-shrink-0" />
              </div>
            </button>
          ))}
        </div>
        
        <div className="p-4 border-t border-border">
          <button 
            onClick={onClose}
            className="w-full py-2 px-4 rounded-lg border border-border hover:bg-accent transition-colors"
            data-testid="button-cancel-counselor-selection"
          >
            Cancel
          </button>
        </div>
      </div>
    </div>
  );
}
