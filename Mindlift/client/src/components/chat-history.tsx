import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { MessageSquare, Plus, Trash2, Calendar, Clock } from "lucide-react";
import { useAuth } from "@/contexts/auth-context";
import { type Conversation } from "@shared/schema";
import { format } from "date-fns";
import { Button } from "@/components/ui/button";
import { apiRequest } from "@/lib/queryClient";

interface ChatHistoryProps {
  onClose: () => void;
  onSelectConversation: (conversationId: string, title: string) => void;
  onNewChat: () => void;
}

export function ChatHistory({ onClose, onSelectConversation, onNewChat }: ChatHistoryProps) {
  const { user } = useAuth();
  const queryClient = useQueryClient();

  const { data: conversations = [], isLoading } = useQuery({
    queryKey: ['conversations', user?.id],
    queryFn: async () => {
      if (!user?.id) return [];
      const response = await fetch(`/api/conversations/user/${user.id}`);
      if (!response.ok) throw new Error('Failed to fetch conversations');
      return (await response.json()) as Conversation[];
    },
    enabled: !!user?.id,
  });

  const deleteConversationMutation = useMutation({
    mutationFn: async (conversationId: string) => {
      const response = await apiRequest('DELETE', `/api/conversations/${conversationId}`);
      return response.json();
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['conversations', user?.id] });
    },
  });

  const handleDeleteConversation = async (conversationId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (confirm('Are you sure you want to delete this conversation?')) {
      deleteConversationMutation.mutate(conversationId);
    }
  };

  const handleNewChat = () => {
    onNewChat();
    onClose();
  };

  const handleSelectConversation = (conversation: Conversation) => {
    onSelectConversation(conversation.id, conversation.title);
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/50" onClick={onClose}>
      <div className="fixed right-0 top-0 h-full w-80 bg-card shadow-xl" onClick={(e) => e.stopPropagation()}>
        <div className="flex flex-col h-full">
          {/* Header */}
          <div className="flex items-center justify-between p-4 border-b border-border">
            <h2 className="text-lg font-semibold flex items-center gap-2">
              <MessageSquare className="w-5 h-5" />
              Chat History
            </h2>
            <button 
              onClick={onClose}
              className="p-2 hover:bg-accent rounded-lg transition-colors"
              data-testid="button-close-chat-history"
            >
              ✕
            </button>
          </div>

          {/* New Chat Button */}
          <div className="p-4 border-b border-border">
            <Button 
              onClick={handleNewChat}
              className="w-full flex items-center gap-2"
              data-testid="button-new-chat"
            >
              <Plus className="w-4 h-4" />
              New Chat
            </Button>
          </div>

          {/* Conversations List */}
          <div className="flex-1 overflow-y-auto p-4">
            {isLoading ? (
              <div className="space-y-3">
                {[...Array(5)].map((_, i) => (
                  <div key={i} className="animate-pulse">
                    <div className="h-4 bg-muted rounded w-3/4 mb-2"></div>
                    <div className="h-3 bg-muted rounded w-1/2"></div>
                  </div>
                ))}
              </div>
            ) : conversations.length === 0 ? (
              <div className="text-center text-muted-foreground py-8">
                <MessageSquare className="w-12 h-12 mx-auto mb-4 text-muted-foreground/50" />
                <p className="text-sm">No chat history yet.</p>
                <p className="text-xs mt-1">Start a conversation to see it here!</p>
              </div>
            ) : (
              <div className="space-y-2">
                {conversations.map((conversation) => (
                  <div
                    key={conversation.id}
                    onClick={() => handleSelectConversation(conversation)}
                    className="group p-3 bg-muted/30 hover:bg-muted/60 rounded-lg cursor-pointer transition-colors border border-transparent hover:border-border"
                    data-testid={`conversation-${conversation.id}`}
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex-1 min-w-0">
                        <h3 className="font-medium text-sm truncate mb-1" title={conversation.title}>
                          {conversation.title}
                        </h3>
                        <div className="flex items-center gap-2 text-xs text-muted-foreground">
                          <Calendar className="w-3 h-3" />
                          <span>
                            {conversation.createdAt 
                              ? format(new Date(conversation.createdAt), 'MMM d, yyyy')
                              : 'Unknown date'
                            }
                          </span>
                          <Clock className="w-3 h-3 ml-2" />
                          <span>
                            {conversation.createdAt 
                              ? format(new Date(conversation.createdAt), 'h:mm a')
                              : 'Unknown time'
                            }
                          </span>
                        </div>
                      </div>
                      <button
                        onClick={(e) => handleDeleteConversation(conversation.id, e)}
                        className="opacity-0 group-hover:opacity-100 p-1 hover:bg-destructive/20 hover:text-destructive rounded transition-all ml-2"
                        data-testid={`button-delete-conversation-${conversation.id}`}
                        title="Delete conversation"
                      >
                        <Trash2 className="w-3 h-3" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Footer */}
          <div className="p-4 border-t border-border">
            <p className="text-xs text-muted-foreground text-center">
              {conversations.length} conversation{conversations.length !== 1 ? 's' : ''} total
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}