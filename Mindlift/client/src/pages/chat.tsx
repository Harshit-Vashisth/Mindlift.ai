import { useState, useRef, useEffect } from "react";
import { Menu, Paperclip, Mic, Send, RotateCcw, Copy, UserCheck, X } from "lucide-react";
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { NavigationMenu } from "@/components/navigation-menu";
import { UploadMenu } from "@/components/upload-menu";
import { ConnectModal } from "@/components/connect-modal";
import { ScheduleModal } from "@/components/schedule-modal";
import { Logo } from "@/components/logo";
import { generateAIResponse, quickQuestions, type ConversationContext } from "@/data/mental-health-qa";
import { useAuth } from "@/contexts/auth-context";
import { type Counselor, formatChatRate, formatMeetingRate } from "@/data/counselors";
import { useQuery, useQueryClient, useMutation } from "@tanstack/react-query";
import { apiRequest } from "@/lib/queryClient";
import { type Conversation, type Message as DBMessage } from "@shared/schema";
import {
  INITIAL_DISCLAIMER,
  RESPONSE_DISCLAIMER
} from "@/data/conversational-logic";

interface Message {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string; // Can be plain string or JSON stringified StructuredResponse
  timestamp: Date;
}

// Helper function to extract actual content (handles JSON stringified structured responses)
function getActualContent(content: string): string {
  try {
    const parsed = JSON.parse(content);
    // If it's a structured response, use summary + details
    if (parsed.format === 'structured') {
      return `${parsed.summary} ${parsed.details}`;
    }
  } catch {
    // Not JSON, return as is
  }
  return content;
}

// Helper function to extract ALL Q&A pairs for full conversation context
function getConversationContext(messages: Message[]): ConversationContext[] {
  const context: ConversationContext[] = [];
  const pairs: Array<{ user: Message; assistant: Message }> = [];
  
  // Filter out system messages and loading messages
  const validMessages = messages.filter(
    msg => msg.role !== 'system' && !msg.id.startsWith('searching-')
  );
  
  // Extract Q&A pairs (user question followed by assistant answer)
  for (let i = 0; i < validMessages.length - 1; i++) {
    if (validMessages[i].role === 'user' && validMessages[i + 1].role === 'assistant') {
      pairs.push({
        user: validMessages[i],
        assistant: validMessages[i + 1]
      });
      i++; // Skip the assistant message since we've already paired it
    }
  }
  
  // Get ALL pairs (not just last 3) to maintain full conversation history
  const allPairs = pairs;

  // Build context array in order: Q1, A1, Q2, A2, Q3, A3, ...
  allPairs.forEach(pair => {
    context.push({
      role: 'user',
      content: pair.user.content
    });
    context.push({
      role: 'assistant',
      content: getActualContent(pair.assistant.content) // Extract actual content
    });
  });
  
  return context;
}

interface ChatProps {
  onNavigateHome: () => void;
  onNavigateSavedDocuments?: () => void;
  onSelectCounselor?: (counselor: Counselor) => void;
  selectedCounselor?: Counselor | null;
}

export function Chat({ onNavigateHome, onNavigateSavedDocuments, onSelectCounselor, selectedCounselor }: ChatProps) {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [currentConversationId, setCurrentConversationId] = useState<string | null>(null);
  const [currentConversationTitle, setCurrentConversationTitle] = useState<string | null>(null);
  const [conversationCount, setConversationCount] = useState(0); // Track conversation number
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      role: 'assistant',
      content: INITIAL_DISCLAIMER,
      timestamp: new Date()
    }
  ]);
  const [inputValue, setInputValue] = useState("");
  const [isNavigationOpen, setIsNavigationOpen] = useState(false);
  const [isUploadMenuOpen, setIsUploadMenuOpen] = useState(false);
  const [isConnectModalOpen, setIsConnectModalOpen] = useState(false);
  const [isScheduleModalOpen, setIsScheduleModalOpen] = useState(false);
  const [hasMeetingScheduled, setHasMeetingScheduled] = useState(false);
  const [isChattingWithCounselor, setIsChattingWithCounselor] = useState(false);
  const [tokensJustDeducted, setTokensJustDeducted] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const recognitionRef = useRef<any>(null);
  const isChattingRef = useRef(false);
  // True while a message is being sent. Blocks the DB-load effect from
  // overwriting the optimistic UI (e.g. the "searching…" animation) when a
  // brand-new conversation is created mid-send and triggers a messages refetch.
  const sendingRef = useRef(false);
  const [isProfileExpanded, setIsProfileExpanded] = useState(false);
  const [currentPhraseIndex, setCurrentPhraseIndex] = useState(0);
  const [displayText, setDisplayText] = useState("");
  const [isTyping, setIsTyping] = useState(true);
  const [loadingProgress, setLoadingProgress] = useState(0);
  const [showProgressBar, setShowProgressBar] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const loadingTimerRef = useRef<NodeJS.Timeout | null>(null);
  const progressTimerRef = useRef<NodeJS.Timeout | null>(null);
  const previousCounselorIdRef = useRef<string | null>(null);
  const tokenDeductionTimerRef = useRef<NodeJS.Timeout | null>(null);

  // Query to fetch user's current token balance
  const { data: tokenBalance, refetch: refetchTokens } = useQuery({
    queryKey: ['userTokens', user?.id],
    queryFn: async () => {
      if (!user?.id) return { tokens: 0 };
      const response = await fetch(`/api/tokens/${user.id}`);
      if (!response.ok) throw new Error('Failed to fetch tokens');
      return response.json();
    },
    enabled: !!user?.id,
    staleTime: 30000, // Consider data stale after 30 seconds
  });

  // Get current token count (prefer fetched data over user object)
  const currentTokens = tokenBalance?.tokens ?? user?.tokens ?? 0;

  // Mutations for conversation management
  const createConversationMutation = useMutation({
    mutationFn: async (title: string) => {
      const response = await apiRequest('POST', '/api/conversations', { title, userId: user?.id });
      return response.json();
    },
  });

  const saveMessageMutation = useMutation({
    mutationFn: async ({ conversationId, role, content, source }: { conversationId: string; role: string; content: string; source?: string }) => {
      const response = await apiRequest('POST', `/api/conversations/${conversationId}/messages`, { role, content, source });
      return response.json();
    },
  });

  // Token deduction mutation for lawyer chat
  const deductTokensMutation = useMutation({
    mutationFn: async ({ tokensToDeduct, reason }: { tokensToDeduct: number; reason: string }) => {
      const response = await apiRequest('POST', '/api/tokens/deduct', {
        userId: user?.id,
        tokensToDeduct,
        reason,
      });
      return response.json();
    },
    onSuccess: () => {
      // Refresh token balance after deduction
      refetchTokens();
      
      // Show visual feedback that tokens were deducted
      setTokensJustDeducted(true);
      setTimeout(() => setTokensJustDeducted(false), 2000); // Hide after 2 seconds
    },
    onError: (error) => {
      console.error('Token deduction failed:', error);
      // Stop chatting if token deduction fails
      setIsChattingWithCounselor(false);
      if (onSelectCounselor) {
        onSelectCounselor(undefined as any);
      }
    },
  });

  // Load messages for a conversation
  const { data: conversationMessages } = useQuery({
    queryKey: ['conversation-messages', currentConversationId],
    queryFn: async () => {
      if (!currentConversationId) return [];
      console.log('Fetching messages for conversation:', currentConversationId);
      const response = await fetch(`/api/conversations/${currentConversationId}/messages`, {
        headers: {
          'Cache-Control': 'no-cache',
        },
      });
      if (!response.ok) throw new Error('Failed to fetch messages');
      const messages = await response.json() as DBMessage[];
      console.log('Fetched messages:', messages.length, 'messages');
      return messages;
    },
    enabled: !!currentConversationId,
    staleTime: 0, // Always consider data stale
    gcTime: 0, // Don't cache data
  });

  // Update local messages when conversation messages are loaded
  useEffect(() => {
    console.log('useEffect triggered - conversationId:', currentConversationId, 'messages:', conversationMessages?.length);
    // Don't clobber the live UI while a send is in flight — creating a new
    // conversation mid-send refetches messages and would erase the loading
    // animation and the just-typed message.
    if (sendingRef.current) {
      console.log('Skipping message load — send in progress');
      return;
    }
    if (currentConversationId && conversationMessages) {
      // Convert DB messages to local format
      const loadedMessages: Message[] = conversationMessages.map(msg => ({
        id: msg.id,
        role: msg.role as 'user' | 'assistant' | 'system',
        content: msg.content,
        timestamp: new Date(msg.createdAt || Date.now()),
      }));

      console.log('Converted messages:', loadedMessages.length);

      // Add welcome message if no messages exist
      if (loadedMessages.length === 0) {
        loadedMessages.unshift({
          id: '1',
          role: 'assistant',
          content: "Welcome back! I'm here to help you with your mental health and depression concerns. How can I support you today?",
          timestamp: new Date()
        });
      }

      setMessages(loadedMessages);
    }
  }, [currentConversationId, conversationMessages]);

  // Expose the active conversation so mood tracking can group points by chat.
  useEffect(() => {
    if (currentConversationId) {
      localStorage.setItem('mindlift_active_conv', JSON.stringify({
        id: currentConversationId,
        title: currentConversationTitle || 'Conversation',
      }));
    }
  }, [currentConversationId, currentConversationTitle]);

  const phrases = [
    "Ask MindLift AI...",
    "How are you feeling today?",
    "I am here to support you..."
  ];

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Auto-collapse profile after 4 seconds
  useEffect(() => {
    if (isProfileExpanded) {
      const timer = setTimeout(() => {
        setIsProfileExpanded(false);
      }, 4000);
      
      return () => clearTimeout(timer);
    }
  }, [isProfileExpanded]);

  // Reset meeting scheduled flag when counselor actually changes (not on re-render)
  useEffect(() => {
    const currentCounselorId = selectedCounselor?.id || null;
    const previousCounselorId = previousCounselorIdRef.current;
    
    // Only reset if the counselor ID actually changed (not on initial render or re-render with same counselor)
    if (previousCounselorId !== null && previousCounselorId !== currentCounselorId) {
      setHasMeetingScheduled(false);
    }
    
    // Start chatting with counselor when one is selected
    if (currentCounselorId) {
      setIsChattingWithCounselor(true);
      isChattingRef.current = true;
    } else {
      setIsChattingWithCounselor(false);
      isChattingRef.current = false;
    }
    
    // Update the ref for next comparison
    previousCounselorIdRef.current = currentCounselorId;
  }, [selectedCounselor]);

  // Token deduction timer - runs every minute while chatting with a counselor
  useEffect(() => {
    // Don't restart timer if it's already running
    if (tokenDeductionTimerRef.current) {
      return;
    }

    // Only start timer if chatting with a counselor
    if (isChattingWithCounselor && selectedCounselor && user?.id) {
      const chatRate = selectedCounselor.chatTokensPerMinute;
      const counselorName = selectedCounselor.fullName;
      const userId = user.id;
      
      console.log('🟢 Starting token deduction timer for counselor:', counselorName, 'Rate:', chatRate, 'tokens/min');
      
      // Start the timer to deduct tokens every minute
      tokenDeductionTimerRef.current = setInterval(async () => {
        // Guard against race conditions - check if still chatting before deducting
        if (!isChattingRef.current) {
          console.log('⏸️ Skipping deduction - chat has ended');
          return;
        }
        
        console.log('💰 Deducting', chatRate, 'tokens for counselor chat');
        
        try {
          // Fetch current token balance
          const tokenResponse = await fetch(`/api/tokens/${userId}`);
          const tokenData = await tokenResponse.json();
          const balance = tokenData.tokens || 0;
          
          console.log('Current balance:', balance, 'Required:', chatRate);
          
          // Check if user has enough tokens before deducting
          if (balance >= chatRate) {
            deductTokensMutation.mutate({
              tokensToDeduct: chatRate,
              reason: `Chat with ${counselorName} - ${chatRate} tokens/min`,
            });
          } else {
            // Stop the timer if insufficient tokens
            console.warn('❌ Insufficient tokens, ending counselor chat');
            if (tokenDeductionTimerRef.current) {
              clearInterval(tokenDeductionTimerRef.current);
              tokenDeductionTimerRef.current = null;
            }
            
            // End the chat automatically
            const insufficientMessage: Message = {
              id: `insufficient-${Date.now()}`,
              role: "system" as const,
              content: `⚠️ Your token balance is insufficient to continue chatting with ${counselorName}. The chat has been automatically ended. Please add more tokens to continue.`,
              timestamp: new Date()
            };
            setMessages(prev => [...prev, insufficientMessage]);
            
            // Reset counselor selection
            setIsChattingWithCounselor(false);
            if (onSelectCounselor) {
              onSelectCounselor(undefined as any);
            }
          }
        } catch (error) {
          console.error('Error in token deduction:', error);
        }
      }, 60000); // 60000ms = 1 minute
    }

    // Cleanup on unmount
    return () => {
      if (tokenDeductionTimerRef.current) {
        console.log('🔴 Clearing token deduction timer');
        clearInterval(tokenDeductionTimerRef.current);
        tokenDeductionTimerRef.current = null;
      }
    };
  }, [isChattingWithCounselor && selectedCounselor ? selectedCounselor.id : null]);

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

  const addMessage = async (role: 'user' | 'assistant' | 'system', content: string, conversationId?: string) => {
    const newMessage: Message = {
      id: Date.now().toString(),
      role,
      content,
      timestamp: new Date()
    };
    setMessages(prev => [...prev, newMessage]);

    // Use provided conversationId or current one
    const useConversationId = conversationId || currentConversationId;
    
    // Save to database if we have a conversation
    console.log('addMessage - conversationId:', useConversationId, 'role:', role, 'content preview:', content.substring(0, 50));
    if (useConversationId && role !== 'system') {
      try {
        console.log('Saving message to database...');
        await saveMessageMutation.mutateAsync({
          conversationId: useConversationId,
          role,
          content,
        });
        console.log('Message saved successfully');
      } catch (error) {
        console.error('Failed to save message:', error);
      }
    } else {
      console.log('Not saving message - conversationId:', useConversationId, 'role:', role);
    }
  };

  const handleSendMessage = async () => {
    if (!inputValue.trim()) return;

    sendingRef.current = true;
    const userMessage = inputValue;
    setInputValue("");

    let conversationId = currentConversationId;

    // Create a new conversation if we don't have one
    if (!conversationId && user?.id) {
      try {
        const conversation = await createConversationMutation.mutateAsync(
          `Chat started at ${new Date().toLocaleString()}`
        );
        conversationId = conversation.id;
        setCurrentConversationId(conversation.id);
        setCurrentConversationTitle(conversation.title);
        // Invalidate conversations cache to refresh chat history
        queryClient.invalidateQueries({ queryKey: ['conversations', user.id] });
      } catch (error) {
        console.error('Failed to create conversation:', error);
        return; // Don't proceed if conversation creation failed
      }
    }

    await addMessage('user', userMessage, conversationId || undefined);

    // Show dynamic loading messages
    const searchingId = `searching-${Date.now()}-${Math.random()}`;
    const loadingMessages = [
      '💭 Analyzing your emotional patterns...',
      '🧠 Processing your mental health concerns...',
      '💙 Understanding your depression symptoms...',
      '🌱 Identifying support strategies...',
      '🤝 Connecting with empathetic responses...',
      '✨ Synthesizing personalized guidance...'
    ];
    
    const searchingMessage: Message = {
      id: searchingId,
      role: 'assistant',
      content: loadingMessages[0],
      timestamp: new Date()
    };
    setMessages(prev => [...prev, searchingMessage]);

    // Reset progress bar states
    setShowProgressBar(false);
    setLoadingProgress(0);
    
    // Start timer for progress bar (show after 5 seconds)
    loadingTimerRef.current = setTimeout(() => {
      setShowProgressBar(true);
      setLoadingProgress(10);
      
      // Incrementally increase progress
      let progress = 10;
      progressTimerRef.current = setInterval(() => {
        progress += Math.random() * 15; // Random increment for natural feel
        if (progress < 90) {
          setLoadingProgress(progress);
        }
      }, 1000);
    }, 5000);

    // Cycle through loading messages
    let messageIndex = 0;
    const loadingInterval = setInterval(() => {
      messageIndex++;
      if (messageIndex < loadingMessages.length) {
        setMessages(prev => prev.map(msg => 
          msg.id === searchingId 
            ? { ...msg, content: loadingMessages[messageIndex] }
            : msg
        ));
      } else {
        clearInterval(loadingInterval);
      }
    }, 800);

    // Get actual AI response with conversation context
    (async () => {
      const startTime = Date.now();
      
      // Always call the API directly - no intake questions
        const context = getConversationContext(messages);
      console.log('📞 Calling API with message:', userMessage);
      console.log('📚 Conversation context:', context.length, 'messages');
      
      let aiResponse: { answer: string; source: string };
      try {
        aiResponse = await generateAIResponse(userMessage, context, conversationCount + 1, user?.id);
      } catch (err: any) {
        clearInterval(loadingInterval);
        if (loadingTimerRef.current) clearTimeout(loadingTimerRef.current);
        if (progressTimerRef.current) clearInterval(progressTimerRef.current);
        setShowProgressBar(false);
        const notice = err?.code === 'INSUFFICIENT_TOKENS'
          ? "🪙 You're out of tokens. Please add more tokens to continue chatting."
          : "⚠️ Sorry, I couldn't respond just now. Please try again in a moment.";
        setMessages(prev => prev.map(m => m.id === searchingId ? { ...m, content: notice } : m));
        sendingRef.current = false;
        refetchTokens();
        return;
      }
      refetchTokens(); // a token was spent server-side; refresh the header count
      console.log('✅ Received API response:', aiResponse.answer.substring(0, 100), '| source:', aiResponse.source);
      const aiSource = aiResponse.source;

        // Add disclaimer only on the first message of the conversation
      const response = aiResponse.answer + (conversationCount === 0 ? RESPONSE_DISCLAIMER : '');
        
        // Increment conversation count
        setConversationCount(prev => prev + 1);
      
      const elapsedTime = Date.now() - startTime;
      
      // Ensure minimum display time of 2 seconds for loading animation
      const minDisplayTime = 2000;
      const remainingTime = Math.max(0, minDisplayTime - elapsedTime);
      
      await new Promise(resolve => setTimeout(resolve, remainingTime));
      
      // Clear all loading timers
      clearInterval(loadingInterval);
      if (loadingTimerRef.current) clearTimeout(loadingTimerRef.current);
      if (progressTimerRef.current) clearInterval(progressTimerRef.current);
      
      // Complete progress bar if shown
      if (showProgressBar) {
        setLoadingProgress(100);
        setTimeout(() => {
          setShowProgressBar(false);
        }, 500);
      }
      
      // Process response (always string now)
      const contentToSave = typeof response === 'string' ? response : String(response);

      setMessages(prev => prev.map(msg =>
        msg.id === searchingId
          ? { ...msg, content: contentToSave }
          : msg
      ));

      // Response is rendered; safe to let the DB-load effect run again.
      sendingRef.current = false;

      // Save assistant response to database
      console.log('Saving AI response - conversationId:', conversationId);
      if (conversationId) {
        try {
          console.log('Saving AI response to database...');
          await saveMessageMutation.mutateAsync({
            conversationId: conversationId,
            role: 'assistant',
            content: contentToSave,
            source: aiSource,
          });
          console.log('AI response saved successfully');

          // Invalidate cache to trigger refetch
          queryClient.invalidateQueries({ queryKey: ['conversation-messages', conversationId] });
        } catch (error) {
          console.error('Failed to save assistant message:', error);
        }
      } else {
        console.log('Not saving AI response - no conversationId');
      }
    })();
  };

  const handleQuickQuestion = async (question: string) => {
    sendingRef.current = true;
    let conversationId = currentConversationId;

    // Create a new conversation if we don't have one
    if (!conversationId && user?.id) {
      try {
        const conversation = await createConversationMutation.mutateAsync(
          `Chat started at ${new Date().toLocaleString()}`
        );
        conversationId = conversation.id;
        setCurrentConversationId(conversation.id);
        setCurrentConversationTitle(conversation.title);
        // Invalidate conversations cache to refresh chat history
        queryClient.invalidateQueries({ queryKey: ['conversations', user.id] });
      } catch (error) {
        console.error('Failed to create conversation:', error);
        return; // Don't proceed if conversation creation failed
      }
    }

    await addMessage('user', question, conversationId || undefined);
    
    // Show dynamic loading messages
    const searchingId = `searching-${Date.now()}-${Math.random()}`;
    const loadingMessages = [
      '💭 Analyzing your emotional patterns...',
      '🧠 Processing your mental health concerns...',
      '💙 Understanding your depression symptoms...',
      '🌱 Identifying support strategies...',
      '🤝 Connecting with empathetic responses...',
      '✨ Synthesizing personalized guidance...'
    ];
    
    const searchingMessage: Message = {
      id: searchingId,
      role: 'assistant',
      content: loadingMessages[0],
      timestamp: new Date()
    };
    setMessages(prev => [...prev, searchingMessage]);

    // Reset progress bar states
    setShowProgressBar(false);
    setLoadingProgress(0);
    
    // Start timer for progress bar (show after 5 seconds)
    loadingTimerRef.current = setTimeout(() => {
      setShowProgressBar(true);
      setLoadingProgress(10);
      
      // Incrementally increase progress
      let progress = 10;
      progressTimerRef.current = setInterval(() => {
        progress += Math.random() * 15; // Random increment for natural feel
        if (progress < 90) {
          setLoadingProgress(progress);
        }
      }, 1000);
    }, 5000);

    // Cycle through loading messages
    let messageIndex = 0;
    const loadingInterval = setInterval(() => {
      messageIndex++;
      if (messageIndex < loadingMessages.length) {
        setMessages(prev => prev.map(msg => 
          msg.id === searchingId 
            ? { ...msg, content: loadingMessages[messageIndex] }
            : msg
        ));
      } else {
        clearInterval(loadingInterval);
      }
    }, 800);

    // Get actual AI response with conversation context
    (async () => {
      const startTime = Date.now();
      
      // Always call the API directly - no intake questions
        const context = getConversationContext(messages);
      console.log('📞 Calling API with question:', question);
      console.log('📚 Conversation context:', context.length, 'messages');
      
      let aiResponse: { answer: string; source: string };
      try {
        aiResponse = await generateAIResponse(question, context, conversationCount + 1, user?.id);
      } catch (err: any) {
        clearInterval(loadingInterval);
        if (loadingTimerRef.current) clearTimeout(loadingTimerRef.current);
        if (progressTimerRef.current) clearInterval(progressTimerRef.current);
        setShowProgressBar(false);
        const notice = err?.code === 'INSUFFICIENT_TOKENS'
          ? "🪙 You're out of tokens. Please add more tokens to continue chatting."
          : "⚠️ Sorry, I couldn't respond just now. Please try again in a moment.";
        setMessages(prev => prev.map(m => m.id === searchingId ? { ...m, content: notice } : m));
        sendingRef.current = false;
        refetchTokens();
        return;
      }
      refetchTokens(); // a token was spent server-side; refresh the header count
      console.log('✅ Received API response:', aiResponse.answer.substring(0, 100), '| source:', aiResponse.source);
      const aiSource = aiResponse.source;

        // Add disclaimer only on the first message of the conversation
      const response = aiResponse.answer + (conversationCount === 0 ? RESPONSE_DISCLAIMER : '');
        
        // Increment conversation count
        setConversationCount(prev => prev + 1);
      
      const elapsedTime = Date.now() - startTime;
      
      // Ensure minimum display time of 2 seconds for loading animation
      const minDisplayTime = 2000;
      const remainingTime = Math.max(0, minDisplayTime - elapsedTime);
      
      await new Promise(resolve => setTimeout(resolve, remainingTime));
      
      // Clear all loading timers
      clearInterval(loadingInterval);
      if (loadingTimerRef.current) clearTimeout(loadingTimerRef.current);
      if (progressTimerRef.current) clearInterval(progressTimerRef.current);
      
      // Complete progress bar if shown
      if (showProgressBar) {
        setLoadingProgress(100);
        setTimeout(() => {
          setShowProgressBar(false);
        }, 500);
      }
      
      // Process response (always string now)
      const contentToSave = typeof response === 'string' ? response : String(response);
      
      setMessages(prev => prev.map(msg =>
        msg.id === searchingId
          ? { ...msg, content: contentToSave }
          : msg
      ));

      // Response is rendered; safe to let the DB-load effect run again.
      sendingRef.current = false;

      // Save assistant response to database
      console.log('Saving AI response (quick question) - conversationId:', conversationId);
      if (conversationId) {
        try {
          console.log('Saving AI response to database...');
          await saveMessageMutation.mutateAsync({
            conversationId: conversationId,
            role: 'assistant',
            content: contentToSave,
            source: aiSource,
          });
          console.log('AI response saved successfully');

          // Invalidate cache to trigger refetch
          queryClient.invalidateQueries({ queryKey: ['conversation-messages', conversationId] });
        } catch (error) {
          console.error('Failed to save assistant message:', error);
        }
      } else {
        console.log('Not saving AI response - no conversationId');
      }
    })();
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      handleSendMessage();
    }
  };

  // Handle successful upload from SimpleUploader (after database save)
  const handleUploadSuccess = (filename: string) => {
    // Add user message about the uploaded file (only after successful database save)
    addMessage('user', `📎 Uploaded: ${filename}`);
    
    // Show searching message first
    const searchingId = `searching-${Date.now()}-${Math.random()}`;
    const searchingMessage: Message = {
      id: searchingId,
      role: 'assistant',
      content: 'Searching...',
      timestamp: new Date()
    };
    setMessages(prev => [...prev, searchingMessage]);

    // Simulate file processing
    setTimeout(() => {
      const response = `I've received your document "${filename}". Your document has been saved to your account and you can access it from the Saved Documents section.\n\nFor detailed document review and mental health assessment, I recommend connecting with a licensed mental health counselor who can provide personalized support and treatment recommendations.`;
      setMessages(prev => prev.map(msg => 
        msg.id === searchingId 
          ? { ...msg, content: response }
          : msg
      ));
    }, 2000);
  };

  // Legacy function - remove if not needed for file inputs
  const handleUpload = (type: 'document' | 'camera' | 'gallery') => {
    // This function is now called by UploadMenu after successful database save
    // Just close the upload menu - the SimpleUploader handles everything else
    setIsUploadMenuOpen(false);
  };

  const handleFileUpload = (file: File) => {
    // Show user message about the uploaded file
    addMessage('user', `📎 Uploaded: ${file.name} (${(file.size / 1024).toFixed(1)} KB)`);
    
    // Show searching message first
    const searchingId = `searching-${Date.now()}-${Math.random()}`;
    const searchingMessage: Message = {
      id: searchingId,
      role: 'assistant',
      content: 'Searching...',
      timestamp: new Date()
    };
    setMessages(prev => [...prev, searchingMessage]);

    // Simulate file processing
    setTimeout(() => {
      const response = `I've received your document "${file.name}". While I can see you've uploaded a file, I'm currently in development mode and cannot process the actual content of documents yet.\n\nFor proper document review and mental health assessment, I recommend connecting with a licensed mental health counselor who can provide personalized support based on your specific needs.`;
      setMessages(prev => prev.map(msg => 
        msg.id === searchingId 
          ? { ...msg, content: response }
          : msg
      ));
    }, 2000);
  };

  const startListening = () => {
    // Check browser support
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

    if (!SpeechRecognition) {
      addMessage('system', '⚠️ Speech recognition is not supported in this browser. Please use Chrome, Edge, or Safari.');
      return;
    }

    // Initialize recognition
    const recognition = new SpeechRecognition();
    recognition.continuous = false; // Auto-pause after silence
    recognition.interimResults = true; // Show results as user speaks
    recognition.lang = 'en-US';
    recognition.maxAlternatives = 1;

    let finalTranscript = '';

    recognition.onresult = (event: any) => {
      let interimTranscript = '';

      for (let i = event.resultIndex; i < event.results.length; i++) {
        const transcript = event.results[i][0].transcript;

        if (event.results[i].isFinal) {
          finalTranscript += transcript + ' ';
        } else {
          interimTranscript += transcript;
        }
      }

      // Update input field with interim results (shown in gray while speaking)
      const fullTranscript = finalTranscript + interimTranscript;
      setInputValue(fullTranscript);
    };

    recognition.onend = () => {
      setIsListening(false);
      setIsRecording(false);
      // Keep the final transcript in the input field
      setInputValue(finalTranscript.trim());
    };

    recognition.onerror = (event: any) => {
      console.error('Speech recognition error:', event.error);
      setIsListening(false);
      setIsRecording(false);

      if (event.error === 'no-speech') {
        addMessage('system', '⚠️ No speech detected. Please try again.');
      } else if (event.error === 'not-allowed') {
        addMessage('system', '⚠️ Microphone access denied. Please enable microphone permissions.');
      } else {
        addMessage('system', `⚠️ Speech recognition error: ${event.error}`);
      }
    };

    recognitionRef.current = recognition;
    recognition.start();
    setIsListening(true);
    setIsRecording(true);
  };

  const stopListening = () => {
    if (recognitionRef.current) {
      recognitionRef.current.stop();
    }
  };

  const handleVoiceRecord = () => {
    if (isListening) {
      stopListening();
    } else {
      startListening();
    }
  };

  const handleVoiceMessage = (audioBlob: Blob) => {
    // Show user message about the voice recording
    addMessage('user', `🎤 Voice message recorded (${(audioBlob.size / 1024).toFixed(1)} KB)`);
    
    // Show searching message first
    const searchingId = `searching-${Date.now()}-${Math.random()}`;
    const searchingMessage: Message = {
      id: searchingId,
      role: 'assistant',
      content: 'Searching...',
      timestamp: new Date()
    };
    setMessages(prev => [...prev, searchingMessage]);

    // Simulate voice processing
    setTimeout(() => {
      const response = `I've received your voice message. While I can see you've recorded audio, I'm currently in development mode and cannot process speech-to-text yet.\n\nFor immediate mental health support, I recommend connecting with a licensed mental health counselor who can discuss your concerns directly over the phone or in person.`;
      setMessages(prev => prev.map(msg => 
        msg.id === searchingId 
          ? { ...msg, content: response }
          : msg
      ));
    }, 2000);
  };

  const handleRegenerateResponse = (messageId: string) => {
    // Find the AI message to regenerate
    const messageIndex = messages.findIndex(msg => msg.id === messageId);
    if (messageIndex === -1) return;

    // Find the previous user message to regenerate response for
    let userMessage = '';
    for (let i = messageIndex - 1; i >= 0; i--) {
      if (messages[i].role === 'user') {
        userMessage = messages[i].content;
        break;
      }
    }

    if (!userMessage) return;

    // Replace the current AI message with "Searching..."
    setMessages(prev => prev.map(msg => 
      msg.id === messageId 
        ? { ...msg, content: 'Searching...' }
        : msg
    ));

    // Generate new response with conversation context
    setTimeout(async () => {
      // Extract last 3 Q&A pairs for context (excluding the message being regenerated)
      const contextMessages = messages.filter(msg => msg.id !== messageId);
      const context = getConversationContext(contextMessages);
      try {
        const response = await generateAIResponse(userMessage, context, conversationCount, user?.id);
        setMessages(prev => prev.map(msg =>
          msg.id === messageId ? { ...msg, content: response.answer } : msg
        ));
      } catch (err: any) {
        const notice = err?.code === 'INSUFFICIENT_TOKENS'
          ? "🪙 You're out of tokens. Please add more tokens to continue."
          : "⚠️ Couldn't regenerate a response. Please try again.";
        setMessages(prev => prev.map(msg =>
          msg.id === messageId ? { ...msg, content: notice } : msg
        ));
      }
      refetchTokens(); // regenerate also spends a token server-side
    }, 2000);
  };

  const handleCopyResponse = async (content: string) => {
    try {
      await navigator.clipboard.writeText(content);
      // Could add a toast notification here
    } catch (error) {
      console.error('Failed to copy text:', error);
    }
  };

  const handleMeetingBooking = async (slot: string, tokensCost: number) => {
    if (!user || !selectedCounselor) return;
    
    try {
      const response = await fetch('/api/meetings/book', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          userId: user.id,
          counselorId: selectedCounselor.id,
          scheduledAt: slot,
          duration: 60, // Default to 60 minutes for now
          tokensCost: tokensCost,
        }),
      });

      const result = await response.json();

      if (response.ok) {
        // Refresh the token balance from the server
        await refetchTokens();
        
        // Invalidate and refetch user tokens query to ensure UI updates
        queryClient.invalidateQueries({ queryKey: ['userTokens', user.id] });
        
        // Mark that a meeting has been scheduled (hide the banner)
        setHasMeetingScheduled(true);
        
        // Add a system message to show the meeting was booked
        const meetingMessage: Message = {
          id: Date.now().toString(),
          content: `✅ Meeting scheduled for ${slot} with ${selectedCounselor.fullName}. ${tokensCost} tokens have been deducted from your account. Meeting URL: ${result.meeting.meetingUrl}`,
          role: "system" as const,
          timestamp: new Date()
        };
        
        setMessages(prev => [...prev, meetingMessage]);
        setIsScheduleModalOpen(false);
      } else {
        // Handle error
        const errorMessage: Message = {
          id: Date.now().toString(),
          content: `❌ Failed to book meeting: ${result.error}`,
          role: "system" as const,
          timestamp: new Date()
        };
        setMessages(prev => [...prev, errorMessage]);
      }
    } catch (error) {
      console.error('Meeting booking error:', error);
      const errorMessage: Message = {
        id: Date.now().toString(),
        content: `❌ Failed to book meeting due to network error.`,
        role: "system" as const,
        timestamp: new Date()
      };
      setMessages(prev => [...prev, errorMessage]);
    }
  };


  // Conversation management handlers
  const handleSelectConversation = async (conversationId: string, title: string) => {
    console.log('Selecting conversation:', conversationId, title);

    // Opening a chat is an explicit action — always allow the load effect to run.
    sendingRef.current = false;

    setCurrentConversationId(conversationId);
    setCurrentConversationTitle(title);
    setConversationCount(4);
    queryClient.invalidateQueries({ queryKey: ['conversation-messages', conversationId] });

    // Load the messages directly here rather than relying on the reactive
    // query→effect chain (which was racy and sometimes left the chat blank).
    try {
      const res = await fetch(`/api/conversations/${conversationId}/messages`, {
        headers: { 'Cache-Control': 'no-cache' },
      });
      if (!res.ok) throw new Error(`Failed to load messages (${res.status})`);
      const dbMsgs = await res.json() as DBMessage[];
      const loaded: Message[] = dbMsgs.map((m) => ({
        id: m.id,
        role: m.role as 'user' | 'assistant' | 'system',
        content: m.content,
        timestamp: new Date(m.createdAt || Date.now()),
      }));
      if (loaded.length === 0) {
        loaded.push({
          id: '1',
          role: 'assistant',
          content: "Welcome back! I'm here to help you with your mental health and depression concerns. How can I support you today?",
          timestamp: new Date(),
        });
      }
      setMessages(loaded);
      console.log('Opened conversation with', loaded.length, 'messages');
    } catch (error) {
      console.error('Failed to open conversation:', error);
    }
  };

  const handleNewChat = () => {
    // Clear counselor selection when starting new chat
    if (onSelectCounselor) {
      onSelectCounselor(undefined as any);
    }
    
    // Reset meeting scheduled flag for new chat
    setHasMeetingScheduled(false);
    
    // Reset chatting with counselor flag
    setIsChattingWithCounselor(false);
    
    // Reset conversation count for new chat
    setConversationCount(0);
    
    setCurrentConversationId(null);
    setCurrentConversationTitle(null);
    setMessages([
      {
        id: '1',
        role: 'assistant',
        content: INITIAL_DISCLAIMER,
        timestamp: new Date()
      }
    ]);
  };
  
  const handleEndCounselorChat = () => {
    // Immediately stop the token deduction timer to prevent extra charges
    if (tokenDeductionTimerRef.current) {
      console.log('🛑 User ending chat - stopping timer immediately');
      clearInterval(tokenDeductionTimerRef.current);
      tokenDeductionTimerRef.current = null;
    }
    
    // Set ref to false to guard against any pending timer callbacks
    isChattingRef.current = false;
    
    // End counselor chat and start new chat automatically
    handleNewChat();
  };

  const showWelcomeQuestions = messages.length === 1;

  return (
    <div className="flex flex-col h-screen">
      {/* Header */}
      <div className="flex items-center justify-between p-4 bg-card border-b border-border">
        <button 
          onClick={() => setIsNavigationOpen(true)}
          className="p-2 hover:bg-accent rounded-lg transition-colors"
          data-testid="button-menu"
        >
          <Menu className="w-6 h-6" />
        </button>
        
        <h1 className="text-lg font-semibold">
          <span className="gradient-text">MindLift AI</span>
        </h1>
        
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

      {/* Connected Counselor Banner - Only show when chatting with counselor or scheduling meeting */}
      {selectedCounselor && !hasMeetingScheduled && (isChattingWithCounselor || isScheduleModalOpen) && (
        <div className="bg-green-50 dark:bg-green-900/20 border-b border-green-200 dark:border-green-800 p-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 bg-green-500 text-white rounded-full flex items-center justify-center">
                <UserCheck className="w-4 h-4" />
              </div>
              <div>
                <p className="text-sm font-medium text-green-800 dark:text-green-200">
                  Connected to {selectedCounselor.fullName}
                </p>
                <p className="text-xs text-green-600 dark:text-green-400">
                  {selectedCounselor.specialties.join(", ")}
                </p>
              </div>
            </div>
            {isChattingWithCounselor && !isScheduleModalOpen ? (
              <button 
                onClick={handleEndCounselorChat}
                className="text-xs bg-red-600 text-white px-3 py-1 rounded hover:bg-red-700 transition-colors"
                data-testid="button-end-chat"
              >
                End
              </button>
            ) : (
              <button 
                onClick={() => setIsConnectModalOpen(true)}
                className="text-xs text-green-700 dark:text-green-300 hover:text-green-900 dark:hover:text-green-100 underline"
                data-testid="button-change-counselor"
              >
                Change
              </button>
            )}
          </div>
          
          {/* Token Balance and Pricing */}
          <div className="mt-3 pt-3 border-t border-green-200 dark:border-green-800">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-4">
                <div className="text-xs flex items-center gap-1">
                  <span className="text-green-800 dark:text-green-200 font-medium">
                    Your Tokens: {currentTokens}
                  </span>
                  {tokensJustDeducted && (
                    <span className="text-red-600 dark:text-red-400 animate-pulse text-[10px]">
                      -{selectedCounselor.chatTokensPerMinute}
                    </span>
                  )}
                </div>
                <div className="text-xs text-green-600 dark:text-green-400">
                  Chat: {formatChatRate(selectedCounselor.chatTokensPerMinute)}
                </div>
                <div className="text-xs text-green-600 dark:text-green-400">
                  Meeting: {formatMeetingRate(selectedCounselor.meetingTokensPerHour)}
                </div>
              </div>
              <button 
                onClick={() => setIsScheduleModalOpen(true)}
                className="text-xs bg-green-600 text-white px-3 py-1 rounded hover:bg-green-700 transition-colors"
                data-testid="button-schedule-meeting"
              >
                Schedule Meeting
              </button>
            </div>
            
            {/* Token Warning */}
            {currentTokens < selectedCounselor.chatTokensPerMinute && (
              <div className="mt-2 text-xs text-yellow-700 dark:text-yellow-300 bg-yellow-100 dark:bg-yellow-900/20 px-2 py-1 rounded">
                ⚠️ Insufficient tokens for chat. You need {selectedCounselor.chatTokensPerMinute} tokens per minute.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Chat Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4" data-testid="chat-messages">
        {messages.map((message) => (
          <div key={message.id}>
            {message.role === 'assistant' ? (
              <div className="ai-bubble rounded-xl p-4 w-full">
                <div className="flex items-center gap-2 mb-3">
                  <Logo className="w-6 h-6" />
                  <span className="text-xs text-muted-foreground font-medium">MindLift AI</span>
                </div>
                <div className={`text-sm leading-relaxed ${message.content.includes('...') && (message.content.includes('🔍') || message.content.includes('📚') || message.content.includes('⚖️') || message.content.includes('🧠') || message.content.includes('🤖') || message.content.includes('✨')) ? 'searching-dots' : ''}`} data-testid={`text-message-${message.id}`}>
                  {message.content.includes('...') && (message.content.includes('🔍') || message.content.includes('📚') || message.content.includes('⚖️') || message.content.includes('🧠') || message.content.includes('🤖') || message.content.includes('✨')) ? (
                    <div>
                      <span className="text-muted-foreground italic">{message.content}</span>
                      {showProgressBar && (
                        <div className="mt-3" data-testid="loading-progress">
                          <div className="w-full bg-secondary/30 rounded-full h-2 overflow-hidden">
                            <div 
                              className="bg-primary h-full rounded-full transition-all duration-500 ease-out"
                              style={{ width: `${loadingProgress}%` }}
                            />
                          </div>
                          <p className="text-xs text-muted-foreground mt-1 text-center">
                            {loadingProgress < 100 ? `Processing... ${Math.round(loadingProgress)}%` : 'Complete!'}
                          </p>
                        </div>
                      )}
                    </div>
                  ) : (
                    // Simple message rendering - just show the content
                        <div className="markdown-content">
                          <ReactMarkdown remarkPlugins={[remarkGfm]}>
                            {message.content}
                          </ReactMarkdown>
                            </div>
                  )}
                </div>
                
                {/* Action buttons for completed responses */}
                {!(message.content.includes('...') && (message.content.includes('🔍') || message.content.includes('📚') || message.content.includes('⚖️') || message.content.includes('🧠') || message.content.includes('🤖') || message.content.includes('✨'))) && (
                  <div className="flex items-center gap-2 mt-3 pt-3 border-t border-border/30">
                    <button 
                      onClick={() => handleRegenerateResponse(message.id)}
                      className="flex items-center gap-1.5 px-3 py-1.5 text-xs text-muted-foreground hover:text-foreground hover:bg-accent rounded-lg transition-colors"
                      data-testid={`button-regenerate-${message.id}`}
                    >
                      <RotateCcw className="w-3.5 h-3.5" />
                      Regenerate
                    </button>
                    <button 
                      onClick={() => handleCopyResponse(message.content)}
                      className="flex items-center gap-1.5 px-3 py-1.5 text-xs text-muted-foreground hover:text-foreground hover:bg-accent rounded-lg transition-colors"
                      data-testid={`button-copy-${message.id}`}
                    >
                      <Copy className="w-3.5 h-3.5" />
                      Copy
                    </button>
                  </div>
                )}
              </div>
            ) : (
              <div className="user-message p-3 rounded-xl text-sm text-white max-w-[85%] ml-auto" data-testid={`text-user-message-${message.id}`}>
                {message.content}
              </div>
            )}
          </div>
        ))}

        {/* Sample Questions */}
        {showWelcomeQuestions && (
          <div className="space-y-2">
            <p className="text-muted-foreground text-sm font-medium px-2">Try asking about:</p>
            <div className="grid gap-2 md:grid-cols-2 lg:grid-cols-3">
              {quickQuestions.map((item, index) => (
                <button 
                  key={index}
                  onClick={() => handleQuickQuestion(item.question)}
                  className="bg-secondary text-secondary-foreground p-3 rounded-lg text-left text-sm hover:bg-accent transition-colors"
                  data-testid={`button-quick-question-${index}`}
                >
                  {item.icon} {item.text}
                </button>
              ))}
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Bottom Input Bar */}
      <div className="p-4 bg-card border-t border-border">
        <div className="flex items-center gap-3 w-full">
          {/* Document Upload */}
          <button 
            onClick={() => setIsUploadMenuOpen(true)}
            className="p-2 hover:bg-accent rounded-lg transition-colors"
            data-testid="button-upload"
          >
            <Paperclip className="w-6 h-6 text-muted-foreground" />
          </button>

          {/* Text Input */}
          <div className="flex-1 relative">
            <input 
              type="text" 
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder=""
              className="w-full bg-input border border-border rounded-xl px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
              data-testid="input-message"
            />
            {!inputValue && (
              <div className="absolute inset-0 flex items-center px-4 pointer-events-none">
                <span className="text-muted-foreground text-sm inline-flex items-center">
                  {displayText}
                  <span className={`ml-1 w-0.5 h-4 bg-muted-foreground ${isTyping ? 'animate-pulse' : 'animate-pulse'}`} />
                </span>
              </div>
            )}
          </div>

          {/* Voice Input */}
          <button 
            onClick={handleVoiceRecord}
            className={`p-2 rounded-lg transition-colors ${
              isRecording 
                ? 'bg-red-500 text-white animate-pulse' 
                : 'hover:bg-accent text-muted-foreground'
            }`}
            data-testid="button-voice"
          >
            <Mic className="w-6 h-6" />
          </button>

          {/* Send Button */}
          <button 
            onClick={handleSendMessage}
            className="bg-primary text-primary-foreground p-2 rounded-lg hover:bg-primary/90 transition-colors"
            data-testid="button-send"
          >
            <Send className="w-6 h-6" />
          </button>
        </div>
        
        {/* Disclaimer */}
        <div className="text-center px-4 pb-2">
          <p className="text-xs text-muted-foreground">
            MindLift AI can make mistakes. <a href="#" className="underline hover:text-foreground">Check important info</a>
          </p>
        </div>
      </div>

      {/* Hidden file input */}
      <input 
        ref={fileInputRef}
        type="file"
        accept=".pdf,.doc,.docx,.txt,.jpg,.jpeg,.png"
        onChange={(e) => {
          const file = e.target.files?.[0];
          if (file) {
            handleFileUpload(file);
          }
        }}
        className="hidden"
      />

      {/* Modals */}
      <NavigationMenu 
        isOpen={isNavigationOpen}
        onClose={() => setIsNavigationOpen(false)}
        onNavigateHome={onNavigateHome}
        onNavigateSavedDocuments={onNavigateSavedDocuments}
        onSelectConversation={handleSelectConversation}
        onNewChat={handleNewChat}
      />
      
      <UploadMenu 
        isOpen={isUploadMenuOpen}
        onClose={() => setIsUploadMenuOpen(false)}
        onUpload={handleUpload}
        onUploadSuccess={handleUploadSuccess}
      />
      
      <ConnectModal 
        isOpen={isConnectModalOpen}
        onClose={() => setIsConnectModalOpen(false)}
        onSelectCounselor={onSelectCounselor}
      />
      
      {selectedCounselor && (
        <ScheduleModal 
          isOpen={isScheduleModalOpen}
          onClose={() => setIsScheduleModalOpen(false)}
          counselor={selectedCounselor}
          userTokens={currentTokens}
          onBookMeeting={handleMeetingBooking}
        />
      )}
    </div>
  );
}
