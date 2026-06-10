import { useState, useEffect } from "react";
import { Logo } from "@/components/logo";
import { NavigationMenu } from "@/components/navigation-menu";
import { ConnectModal } from "@/components/connect-modal";
import { Menu } from "lucide-react";
import { quickQuestions } from "@/data/mental-health-qa";
import { useAuth } from "@/contexts/auth-context";
import { type Counselor } from "@/data/counselors";
import { useQuery } from "@tanstack/react-query";

interface HomeProps {
  onStartChat: () => void;
  onNavigateSavedDocuments?: () => void;
  onSelectCounselor?: (counselor: Counselor) => void;
}

export function Home({ onStartChat, onNavigateSavedDocuments, onSelectCounselor }: HomeProps) {
  const [isNavigationOpen, setIsNavigationOpen] = useState(false);
  const [isConnectModalOpen, setIsConnectModalOpen] = useState(false);
  const [isProfileExpanded, setIsProfileExpanded] = useState(false);
  const [currentPhraseIndex, setCurrentPhraseIndex] = useState(0);
  const [displayText, setDisplayText] = useState("");
  const [isTyping, setIsTyping] = useState(true);
  const { user } = useAuth();

  // Query to fetch user's current token balance
  const { data: tokenBalance } = useQuery({
    queryKey: ['userTokens', user?.id],
    queryFn: async () => {
      if (!user?.id) return { tokens: 0 };
      const response = await fetch(`/api/tokens/${user.id}`);
      if (!response.ok) throw new Error('Failed to fetch tokens');
      return response.json();
    },
    enabled: !!user?.id,
    staleTime: 30000,
  });

  // Get current token count
  const currentTokens = tokenBalance?.tokens ?? user?.tokens ?? 0;

  const phrases = [
    "Ask MindLift AI...",
    "How are you feeling today?",
    "I am here to support you..."
  ];

  useEffect(() => {
    const currentPhrase = phrases[currentPhraseIndex];
    let timeoutId: NodeJS.Timeout;

    if (isTyping) {
      // Typing effect
      if (displayText.length < currentPhrase.length) {
        timeoutId = setTimeout(() => {
          setDisplayText(currentPhrase.slice(0, displayText.length + 1));
        }, 100);
      } else {
        // Pause before starting to delete
        timeoutId = setTimeout(() => {
          setIsTyping(false);
        }, 2000);
      }
    } else {
      // Deleting effect
      if (displayText.length > 0) {
        timeoutId = setTimeout(() => {
          setDisplayText(displayText.slice(0, -1));
        }, 50);
      } else {
        // Move to next phrase
        setCurrentPhraseIndex((prev) => (prev + 1) % phrases.length);
        setIsTyping(true);
      }
    }

    return () => clearTimeout(timeoutId);
  }, [displayText, isTyping, currentPhraseIndex, phrases]);

  // Auto-collapse profile after 4 seconds
  useEffect(() => {
    if (isProfileExpanded) {
      const timer = setTimeout(() => {
        setIsProfileExpanded(false);
      }, 4000);
      
      return () => clearTimeout(timer);
    }
  }, [isProfileExpanded]);

  const handleQuickQuestion = (question: string) => {
    onStartChat();
  };

  return (
    <div className="min-h-screen bg-background flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between p-4">
        <button 
          onClick={() => setIsNavigationOpen(true)}
          className="p-2 hover:bg-accent rounded-lg transition-colors"
          data-testid="button-menu"
        >
          <Menu className="w-6 h-6" />
        </button>
        
        <button 
          onClick={() => setIsProfileExpanded(!isProfileExpanded)}
          className={`hover:bg-accent rounded-lg transition-all duration-300 ease-in-out overflow-hidden ${
            isProfileExpanded ? 'pr-3' : ''
          }`}
          data-testid="button-user-profile"
        >
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-purple-600 rounded-full flex items-center justify-center text-white text-sm font-semibold flex-shrink-0">
              {user?.username?.charAt(0).toUpperCase() || 'U'}
            </div>
            <div 
              className={`transition-all duration-300 ease-in-out ${
                isProfileExpanded ? 'opacity-100 max-w-[200px]' : 'opacity-0 max-w-0'
              }`}
              data-testid="profile-expanded-info"
            >
              <div className="text-sm font-medium text-foreground whitespace-nowrap">
                {user?.username || 'User'}
              </div>
              <div className="text-xs text-muted-foreground whitespace-nowrap">
                {currentTokens} tokens
              </div>
            </div>
          </div>
        </button>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex flex-col items-center justify-center px-4 sm:px-6 md:px-8 space-y-8">
        {/* Logo and Brand */}
        <div className="text-center w-full">
          <div className="flex justify-center mb-6">
            <Logo className="w-24 h-24" />
          </div>

          <h1 className="text-4xl font-bold mb-2">
            <span className="gradient-text">MindLift AI</span>
          </h1>
          <p className="text-muted-foreground text-base" data-testid="text-tagline">
            Your AI-Powered Depression Counselor
          </p>
        </div>

        {/* Mental Health Support Grid */}
        <div className="grid grid-cols-2 gap-3 w-full sm:w-[95%] md:w-[85%] lg:max-w-2xl">
          <button
            onClick={() => handleQuickQuestion("I've been feeling sad and hopeless lately")}
            className="bg-secondary/50 hover:bg-secondary border border-border rounded-xl p-4 text-left transition-colors"
            data-testid="button-depression-support"
          >
            <div className="text-lg mb-1">💙</div>
            <div className="text-sm font-medium">Depression Support</div>
            <div className="text-xs text-muted-foreground mt-1">Feeling down</div>
          </button>

          <button
            onClick={() => handleQuickQuestion("I've been having trouble sleeping")}
            className="bg-secondary/50 hover:bg-secondary border border-border rounded-xl p-4 text-left transition-colors"
            data-testid="button-sleep-issues"
          >
            <div className="text-lg mb-1">🌙</div>
            <div className="text-sm font-medium">Sleep Issues</div>
            <div className="text-xs text-muted-foreground mt-1">Sleep problems</div>
          </button>

          <button
            onClick={() => handleQuickQuestion("I've lost interest in things I used to enjoy")}
            className="bg-secondary/50 hover:bg-secondary border border-border rounded-xl p-4 text-left transition-colors"
            data-testid="button-anhedonia"
          >
            <div className="text-lg mb-1">😔</div>
            <div className="text-sm font-medium">Loss of Interest</div>
            <div className="text-xs text-muted-foreground mt-1">Anhedonia</div>
          </button>

          <button
            onClick={() => handleQuickQuestion("I've been feeling anxious and worried")}
            className="bg-secondary/50 hover:bg-secondary border border-border rounded-xl p-4 text-left transition-colors"
            data-testid="button-anxiety"
          >
            <div className="text-lg mb-1">😰</div>
            <div className="text-sm font-medium">Anxiety</div>
            <div className="text-xs text-muted-foreground mt-1">Worry & stress</div>
          </button>
        </div>
      </div>

      {/* Bottom Input Area */}
      <div className="p-4">
        <div className="bg-input border border-border rounded-2xl p-4">
          <button
            onClick={onStartChat}
            className="w-full text-left text-muted-foreground"
            data-testid="input-start-chat"
          >
            <span className="inline-flex items-center">
              {displayText}
              <span className={`ml-1 w-0.5 h-4 bg-muted-foreground ${isTyping ? 'animate-pulse' : 'animate-pulse'}`} />
            </span>
          </button>
        </div>
      </div>

      {/* Navigation Menu */}
      <NavigationMenu 
        isOpen={isNavigationOpen}
        onClose={() => setIsNavigationOpen(false)}
        onNavigateHome={() => {}} // Already on home
        onNavigateSavedDocuments={onNavigateSavedDocuments}
      />

      {/* Connect Modal */}
      <ConnectModal 
        isOpen={isConnectModalOpen}
        onClose={() => setIsConnectModalOpen(false)}
        onSelectCounselor={onSelectCounselor}
      />
    </div>
  );
}
