import { useState } from "react";
import { MessageSquare, Bookmark, Settings, Home, X, Sun, Moon, LogOut, TrendingUp, ShieldCheck } from "lucide-react";
import { useLocation } from "wouter";
import { useTheme } from "@/contexts/theme-context";
import { useAuth } from "@/contexts/auth-context";
import { ChatHistory } from "@/components/chat-history";

interface NavigationMenuProps {
  isOpen: boolean;
  onClose: () => void;
  onNavigateHome: () => void;
  onNavigateSavedDocuments?: () => void;
  onSelectConversation?: (conversationId: string, title: string) => void;
  onNewChat?: () => void;
}

export function NavigationMenu({ isOpen, onClose, onNavigateHome, onNavigateSavedDocuments, onSelectConversation, onNewChat }: NavigationMenuProps) {
  // Hooks must run unconditionally and in the same order on every render, so all
  // hook calls come BEFORE any early return (Rules of Hooks). Returning null
  // before these (as before) changed the hook count when the menu opened and
  // crashed the menu — which broke opening chats from history.
  const { theme, toggleTheme } = useTheme();
  const { user, logout, isAdmin } = useAuth();
  const [, navigate] = useLocation();
  const [isChatHistoryOpen, setIsChatHistoryOpen] = useState(false);

  if (!isOpen) return null;

  const handleHomeClick = () => {
    onNavigateHome();
    onClose();
  };

  const handleLogout = async () => {
    await logout();
    onClose();
  };

  return (
    <div 
      className="fixed inset-0 bg-background/95 backdrop-blur-sm z-50"
      data-testid="navigation-menu"
    >
      <div className="bg-card w-80 md:w-96 lg:w-[420px] h-full shadow-xl">
        <div className="p-6 border-b border-border">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-semibold">
              <span className="gradient-text">MindLift AI</span>
            </h2>
            <button 
              onClick={onClose}
              className="p-2 hover:bg-accent rounded-lg transition-colors"
              data-testid="button-close-menu"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>
        
        <div className="p-6 space-y-4">
          <button 
            onClick={() => setIsChatHistoryOpen(true)}
            className="w-full flex items-center gap-3 p-3 hover:bg-accent rounded-lg text-left transition-colors"
            data-testid="button-chat-history"
          >
            <MessageSquare className="w-5 h-5 text-muted-foreground" />
            <span className="font-medium">Chat History</span>
          </button>

          <button
            onClick={() => {
              navigate("/progress");
              onClose();
            }}
            className="w-full flex items-center gap-3 p-3 hover:bg-accent rounded-lg text-left transition-colors"
            data-testid="button-progress"
          >
            <TrendingUp className="w-5 h-5 text-muted-foreground" />
            <span className="font-medium">Progress</span>
          </button>

          {isAdmin && (
            <button
              onClick={() => {
                navigate("/admin");
                onClose();
              }}
              className="w-full flex items-center gap-3 p-3 hover:bg-accent rounded-lg text-left transition-colors"
              data-testid="button-admin"
            >
              <ShieldCheck className="w-5 h-5 text-primary" />
              <span className="font-medium">Admin Dashboard</span>
            </button>
          )}

          <button
            onClick={() => {
              onNavigateSavedDocuments?.();
              onClose();
            }}
            className="w-full flex items-center gap-3 p-3 hover:bg-accent rounded-lg text-left transition-colors"
            data-testid="button-saved-documents"
          >
            <Bookmark className="w-5 h-5 text-muted-foreground" />
            <span className="font-medium">Saved Documents</span>
          </button>
          
          <button 
            className="w-full flex items-center gap-3 p-3 hover:bg-accent rounded-lg text-left transition-colors"
            data-testid="button-settings"
          >
            <Settings className="w-5 h-5 text-muted-foreground" />
            <span className="font-medium">Settings</span>
          </button>
          
          <button 
            onClick={toggleTheme}
            className="w-full flex items-center justify-between gap-3 p-3 hover:bg-accent rounded-lg text-left transition-colors"
            data-testid="button-theme-toggle"
          >
            <div className="flex items-center gap-3">
              {theme === "light" ? (
                <Sun className="w-5 h-5 text-muted-foreground" />
              ) : (
                <Moon className="w-5 h-5 text-muted-foreground" />
              )}
              <span className="font-medium">Theme</span>
            </div>
            <span className="text-sm text-muted-foreground capitalize">{theme}</span>
          </button>
          
          <button 
            onClick={handleHomeClick}
            className="w-full flex items-center gap-3 p-3 hover:bg-accent rounded-lg text-left transition-colors"
            data-testid="button-home"
          >
            <Home className="w-5 h-5 text-muted-foreground" />
            <span className="font-medium">Home</span>
          </button>
          
          <hr className="border-border" />
          
          <button 
            onClick={handleLogout}
            className="w-full flex items-center gap-3 p-3 hover:bg-accent rounded-lg text-left transition-colors text-destructive hover:text-destructive"
            data-testid="button-logout"
          >
            <LogOut className="w-5 h-5" />
            <span className="font-medium">Sign Out</span>
          </button>
          
          {user && (
            <div className="mt-4 p-3 bg-muted rounded-lg">
              <p className="text-xs text-muted-foreground">Signed in as:</p>
              <p className="text-sm font-medium">{user.firstName} {user.lastName}</p>
              <p className="text-xs text-muted-foreground">@{user.username}</p>
            </div>
          )}
        </div>
      </div>
      
      {/* Chat History Modal */}
      {isChatHistoryOpen && (
        <ChatHistory
          onClose={() => setIsChatHistoryOpen(false)}
          onSelectConversation={(conversationId, title) => {
            onSelectConversation?.(conversationId, title);
            setIsChatHistoryOpen(false);
            onClose();
          }}
          onNewChat={() => {
            onNewChat?.();
            setIsChatHistoryOpen(false);
            onClose();
          }}
        />
      )}
    </div>
  );
}
