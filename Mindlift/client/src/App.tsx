import { useState } from "react";
import { QueryClientProvider } from "@tanstack/react-query";
import { queryClient } from "./lib/queryClient";
import { Toaster } from "@/components/ui/toaster";
import { TooltipProvider } from "@/components/ui/tooltip";
import { ThemeProvider } from "@/contexts/theme-context";
import { AuthProvider, useAuth } from "@/contexts/auth-context";
import { Router, Route, Switch, useLocation } from "wouter";
import { Home } from "@/pages/home";
import { Chat } from "@/pages/chat";
import { Login } from "@/pages/login";
import { SavedDocuments } from "@/pages/saved-documents";
import { MeetingPage } from "@/pages/meeting";
import { Progress } from "@/pages/progress";
import { Admin } from "@/pages/admin";
import { type Counselor } from "@/data/counselors";

function AppContent() {
  const [selectedCounselor, setSelectedCounselor] = useState<Counselor | null>(null);
  const { isAuthenticated, isAdmin } = useAuth();
  const [location, navigate] = useLocation();

  const handleSelectCounselor = (counselor: Counselor) => {
    setSelectedCounselor(counselor);
    navigate('/chat');
  };

  if (!isAuthenticated) {
    return <Login onLoginSuccess={() => navigate('/')} />;
  }

  return (
    <div className="max-w-sm md:max-w-2xl lg:max-w-4xl xl:max-w-5xl mx-auto bg-background min-h-screen relative">
      <Switch>
        <Route path="/">
          <Home 
            onStartChat={() => navigate('/chat')}
            onNavigateSavedDocuments={() => navigate('/saved-documents')}
            onSelectCounselor={handleSelectCounselor}
          />
        </Route>
        <Route path="/chat">
          <Chat 
            onNavigateHome={() => navigate('/')}
            onNavigateSavedDocuments={() => navigate('/saved-documents')}
            onSelectCounselor={handleSelectCounselor}
            selectedCounselor={selectedCounselor}
          />
        </Route>
        <Route path="/saved-documents">
          <SavedDocuments onNavigateBack={() => navigate('/')} />
        </Route>
        <Route path="/progress">
          <Progress onNavigateBack={() => navigate('/')} />
        </Route>
        <Route path="/admin">
          {isAdmin ? <Admin onNavigateBack={() => navigate('/')} /> : <Home
            onStartChat={() => navigate('/chat')}
            onNavigateSavedDocuments={() => navigate('/saved-documents')}
            onSelectCounselor={handleSelectCounselor}
          />}
        </Route>
        <Route path="/meeting">
          <div className="max-w-6xl mx-auto min-h-screen">
            <MeetingPage />
          </div>
        </Route>
      </Switch>
    </div>
  );
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <ThemeProvider>
          <TooltipProvider>
            <Router>
              <div className="min-h-screen bg-background text-foreground">
                <AppContent />
              </div>
              <Toaster />
            </Router>
          </TooltipProvider>
        </ThemeProvider>
      </AuthProvider>
    </QueryClientProvider>
  );
}

export default App;
