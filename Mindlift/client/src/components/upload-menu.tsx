import { Upload, Camera, Image } from "lucide-react";
import { useAuth } from "@/contexts/auth-context";
import { useToast } from "@/hooks/use-toast";
import { SimpleUploader } from './SimpleUploader';

interface UploadMenuProps {
  isOpen: boolean;
  onClose: () => void;
  onUpload?: (type: 'document' | 'camera' | 'gallery') => void;
  onUploadSuccess?: (filename: string) => void;
}

export function UploadMenu({ isOpen, onClose, onUpload, onUploadSuccess }: UploadMenuProps) {
  const { user } = useAuth();
  const { toast } = useToast();

  if (!isOpen) return null;

  // Handle successful upload completion
  const handleUploadComplete = async (result: { url: string; filename: string }) => {
    if (!user) {
      toast({
        title: "Upload Failed",
        description: "User must be logged in",
        variant: "destructive",
      });
      return;
    }

    try {
      // Save document metadata and set ACL policy
      const response = await fetch('/api/documents', {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          userId: user.id,
          documentURL: result.url,
          fileName: result.filename,
          fileType: 'application/octet-stream', // Default type
          fileSize: 0, // Size handled by upload component
        }),
        credentials: 'include',
      });

      if (!response.ok) {
        throw new Error('Failed to save document metadata');
      }
      
      toast({
        title: "Success",
        description: `${result.filename} uploaded successfully`,
      });

      // Call the new success handler to add message to chat
      onUploadSuccess?.(result.filename);
      
      onUpload?.('document');
      onClose();
    } catch (error) {
      console.error('Document save error:', error);
      toast({
        title: "Upload Failed",
        description: "File uploaded but failed to save metadata",
        variant: "destructive",
      });
    }
  };

  return (
    <>
      <div 
        className="fixed inset-0 z-40" 
        onClick={onClose}
        data-testid="upload-menu-backdrop"
      />
      <div 
        className="fixed bottom-20 left-4 right-4 z-50"
        data-testid="upload-menu"
      >
        <div className="upload-menu rounded-xl p-4 mx-auto max-w-sm">
          <div className="space-y-3">
            {/* Upload Document using SimpleUploader */}
            <SimpleUploader
              maxFileSize={10485760} // 10MB
              acceptedTypes=".pdf,.doc,.docx,.txt"
              onComplete={handleUploadComplete}
              buttonClassName="w-full flex items-center gap-3 p-3 hover:bg-accent rounded-lg text-left transition-colors"
            >
              <div className="w-10 h-10 bg-primary/20 text-primary rounded-lg flex items-center justify-center">
                <Upload className="w-5 h-5" />
              </div>
              <div>
                <div className="font-medium text-sm">Upload Document</div>
                <div className="text-xs text-muted-foreground">.pdf, .doc, .docx, .txt</div>
              </div>
            </SimpleUploader>
            
            {/* Scan with Camera using SimpleUploader */}
            <SimpleUploader
              maxFileSize={10485760} // 10MB
              acceptedTypes="image/*"
              onComplete={handleUploadComplete}
              buttonClassName="w-full flex items-center gap-3 p-3 hover:bg-accent rounded-lg text-left transition-colors"
            >
              <div className="w-10 h-10 bg-primary/20 text-primary rounded-lg flex items-center justify-center">
                <Camera className="w-5 h-5" />
              </div>
              <div>
                <div className="font-medium text-sm">Scan with Camera</div>
                <div className="text-xs text-muted-foreground">Capture documents</div>
              </div>
            </SimpleUploader>
            
            {/* Upload from Gallery using SimpleUploader */}
            <SimpleUploader
              maxFileSize={10485760} // 10MB
              acceptedTypes="image/*,.pdf,.doc,.docx,.txt"
              onComplete={handleUploadComplete}
              buttonClassName="w-full flex items-center gap-3 p-3 hover:bg-accent rounded-lg text-left transition-colors"
            >
              <div className="w-10 h-10 bg-primary/20 text-primary rounded-lg flex items-center justify-center">
                <Image className="w-5 h-5" />
              </div>
              <div>
                <div className="font-medium text-sm">Upload from Gallery</div>
                <div className="text-xs text-muted-foreground">Select existing images</div>
              </div>
            </SimpleUploader>
          </div>
        </div>
      </div>
    </>
  );
}
