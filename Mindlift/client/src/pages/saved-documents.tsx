import { useState, useEffect } from "react";
import { ArrowLeft, Download, Trash2, FileText, Image, FileCheck } from "lucide-react";
import { useAuth } from "@/contexts/auth-context";
import { useToast } from "@/hooks/use-toast";
import { useQuery } from "@tanstack/react-query";
import type { Document } from "@shared/schema";

interface SavedDocumentsProps {
  onNavigateBack: () => void;
}

export function SavedDocuments({ onNavigateBack }: SavedDocumentsProps) {
  const { user } = useAuth();
  const { toast } = useToast();

  const { data: documentsResponse, isLoading, refetch } = useQuery<{ documents: Document[] }>({
    queryKey: ['/api/documents', user?.id],
    enabled: !!user?.id,
  });

  const documents = documentsResponse?.documents || [];

  const deleteDocument = async (documentId: string) => {
    try {
      const response = await fetch(`/api/documents/${documentId}`, {
        method: 'DELETE',
        credentials: 'include',
      });

      if (!response.ok) {
        throw new Error('Delete failed');
      }

      toast({
        title: "Success",
        description: "Document deleted successfully",
      });

      refetch();
    } catch (error) {
      toast({
        title: "Error",
        description: "Failed to delete document",
        variant: "destructive",
      });
    }
  };

  const getFileIcon = (fileType: string) => {
    if (fileType.startsWith('image/')) {
      return <Image className="w-5 h-5" />;
    } else if (fileType.includes('pdf')) {
      return <FileCheck className="w-5 h-5" />;
    } else {
      return <FileText className="w-5 h-5" />;
    }
  };

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const formatDate = (date: string | Date) => {
    return new Date(date).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  if (isLoading) {
    return (
      <div className="flex flex-col h-screen">
        {/* Header */}
        <div className="flex items-center justify-between p-4 bg-card border-b border-border">
          <button 
            onClick={onNavigateBack}
            className="p-2 hover:bg-accent rounded-lg transition-colors"
            data-testid="button-back"
          >
            <ArrowLeft className="w-6 h-6" />
          </button>
          
          <h1 className="text-lg font-semibold">
            Saved Documents
          </h1>
          
          <div className="w-10" /> {/* Spacer */}
        </div>

        {/* Loading */}
        <div className="flex-1 flex items-center justify-center">
          <div className="text-center">
            <div className="text-muted-foreground">Loading documents...</div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-screen">
      {/* Header */}
      <div className="flex items-center justify-between p-4 bg-card border-b border-border">
        <button 
          onClick={onNavigateBack}
          className="p-2 hover:bg-accent rounded-lg transition-colors"
          data-testid="button-back"
        >
          <ArrowLeft className="w-6 h-6" />
        </button>
        
        <h1 className="text-lg font-semibold">
          Saved Documents
        </h1>
        
        <div className="w-10" /> {/* Spacer */}
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto">
        {documents.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full p-8 text-center">
            <div className="w-16 h-16 bg-muted rounded-full flex items-center justify-center mb-4">
              <FileText className="w-8 h-8 text-muted-foreground" />
            </div>
            <h3 className="text-lg font-medium mb-2">No documents yet</h3>
            <p className="text-muted-foreground text-sm mb-4">
              Upload documents and images to access them here
            </p>
            <button 
              onClick={onNavigateBack}
              className="text-primary hover:text-primary/80 text-sm font-medium"
              data-testid="button-go-back-upload"
            >
              Go back to upload files
            </button>
          </div>
        ) : (
          <div className="p-4 space-y-3">
            {documents.map((document: Document) => (
              <div 
                key={document.id}
                className="bg-card border border-border rounded-lg p-4"
                data-testid={`document-item-${document.id}`}
              >
                <div className="flex items-start gap-3">
                  <div className="w-10 h-10 bg-primary/20 text-primary rounded-lg flex items-center justify-center flex-shrink-0">
                    {getFileIcon(document.fileType)}
                  </div>
                  
                  <div className="flex-1 min-w-0">
                    <div className="font-medium text-sm truncate" data-testid={`text-filename-${document.id}`}>
                      {document.fileName}
                    </div>
                    <div className="text-xs text-muted-foreground mt-1">
                      {formatFileSize(document.fileSize)} • {formatDate(document.uploadedAt || new Date())}
                    </div>
                  </div>
                  
                  <div className="flex items-center gap-2 flex-shrink-0">
                    <button
                      onClick={() => deleteDocument(document.id)}
                      className="p-2 hover:bg-destructive/10 hover:text-destructive rounded-lg transition-colors"
                      data-testid={`button-delete-${document.id}`}
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}