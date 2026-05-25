"use client";

import { useState, useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import { FileText, Upload, Trash2, Loader2, MessageSquare, BookOpen, Clock } from "lucide-react";
import { papers } from "@/lib/api";

interface Paper {
  id: string;
  title: string | null;
  authors: string[];
  abstract: string | null;
  filename: string;
  parse_status: string;
  created_at: string;
}

export default function HomePage() {
  const router = useRouter();
  const [paperList, setPaperList] = useState<Paper[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<string>("");

  const loadPapers = useCallback(async () => {
    try {
      const data = await papers.list();
      setPaperList(data);
    } catch (err) {
      console.error("Failed to load papers:", err);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadPapers();
    const interval = setInterval(loadPapers, 5000);
    return () => clearInterval(interval);
  }, [loadPapers]);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!file.name.endsWith(".pdf")) {
      alert("Only PDF files are allowed");
      return;
    }

    setIsUploading(true);
    setUploadProgress("Uploading...");

    try {
      const result = await papers.upload(file);
      setUploadProgress(result.message || "Upload successful");
      loadPapers();
      setTimeout(() => setUploadProgress(""), 3000);
    } catch (err: any) {
      setUploadProgress(err.message || "Upload failed");
    } finally {
      setIsUploading(false);
    }
  };

  const handleDelete = async (paperId: string) => {
    if (!confirm("Delete this paper?")) return;
    try {
      await papers.delete(paperId);
      loadPapers();
    } catch (err) {
      console.error("Delete failed:", err);
    }
  };

  const getStatusBadge = (status: string) => {
    const styles: Record<string, string> = {
      pending: "bg-yellow-500/20 text-yellow-400",
      parsing: "bg-blue-500/20 text-blue-400",
      completed: "bg-green-500/20 text-green-400",
      failed: "bg-red-500/20 text-red-400",
    };
    return styles[status] || styles.pending;
  };

  return (
    <main className="min-h-screen bg-background">
      {/* Header */}
      <header className="border-b border-border bg-card/50 backdrop-blur-sm sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <BookOpen className="w-7 h-7 text-primary" />
            <div>
              <h1 className="text-xl font-bold">PaperPilot</h1>
              <p className="text-xs text-muted-foreground">AI Research Assistant</p>
            </div>
          </div>
          <label className="cursor-pointer">
            <input
              type="file"
              accept=".pdf"
              onChange={handleUpload}
              disabled={isUploading}
              className="hidden"
            />
            <div className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 transition-colors disabled:opacity-50">
              {isUploading ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Upload className="w-4 h-4" />
              )}
              <span className="text-sm font-medium">Upload Paper</span>
            </div>
          </label>
        </div>
      </header>

      {/* Main Content */}
      <div className="max-w-7xl mx-auto px-6 py-8">
        {/* Upload Progress */}
        {uploadProgress && (
          <div className="mb-6 p-3 bg-primary/10 border border-primary/20 rounded-lg text-sm text-primary">
            {uploadProgress}
          </div>
        )}

        {/* Stats */}
        <div className="grid grid-cols-3 gap-4 mb-8">
          <div className="p-4 bg-card border border-border rounded-xl">
            <div className="text-2xl font-bold">{paperList.length}</div>
            <div className="text-sm text-muted-foreground">Total Papers</div>
          </div>
          <div className="p-4 bg-card border border-border rounded-xl">
            <div className="text-2xl font-bold">
              {paperList.filter((p) => p.parse_status === "completed").length}
            </div>
            <div className="text-sm text-muted-foreground">Parsed</div>
          </div>
          <div className="p-4 bg-card border border-border rounded-xl">
            <div className="text-2xl font-bold">
              {paperList.filter((p) => p.parse_status === "parsing").length}
            </div>
            <div className="text-sm text-muted-foreground">Processing</div>
          </div>
        </div>

        {/* Paper List */}
        {isLoading ? (
          <div className="flex items-center justify-center py-20">
            <Loader2 className="w-8 h-8 animate-spin text-primary" />
          </div>
        ) : paperList.length === 0 ? (
          <div className="text-center py-20">
            <FileText className="w-16 h-16 text-muted-foreground mx-auto mb-4" />
            <h3 className="text-lg font-medium mb-2">No papers yet</h3>
            <p className="text-muted-foreground mb-4">Upload your first PDF to get started</p>
          </div>
        ) : (
          <div className="grid gap-4">
            {paperList.map((paper) => (
              <div
                key={paper.id}
                className="group p-5 bg-card border border-border rounded-xl hover:border-primary/50 transition-colors"
              >
                <div className="flex items-start justify-between gap-4">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-3 mb-2">
                      <h3
                        className="font-semibold truncate cursor-pointer hover:text-primary transition-colors"
                        onClick={() => router.push(`/papers/${paper.id}`)}
                      >
                        {paper.title || paper.filename}
                      </h3>
                      <span
                        className={`px-2 py-0.5 text-xs rounded-full ${getStatusBadge(
                          paper.parse_status
                        )}`}
                      >
                        {paper.parse_status}
                      </span>
                    </div>
                    {paper.authors?.length > 0 && (
                      <p className="text-sm text-muted-foreground mb-1">
                        {paper.authors.slice(0, 3).join(", ")}
                        {paper.authors.length > 3 && " et al."}
                      </p>
                    )}
                    {paper.abstract && (
                      <p className="text-sm text-muted-foreground line-clamp-2 mb-3">
                        {paper.abstract}
                      </p>
                    )}
                    <div className="flex items-center gap-4 text-xs text-muted-foreground">
                      <span className="flex items-center gap-1">
                        <FileText className="w-3 h-3" />
                        {paper.filename}
                      </span>
                      <span className="flex items-center gap-1">
                        <Clock className="w-3 h-3" />
                        {new Date(paper.created_at).toLocaleDateString()}
                      </span>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
                    {paper.parse_status === "completed" && (
                      <button
                        onClick={() => router.push(`/papers/${paper.id}`)}
                        className="p-2 text-primary hover:bg-primary/10 rounded-lg transition-colors"
                        title="Chat"
                      >
                        <MessageSquare className="w-4 h-4" />
                      </button>
                    )}
                    <button
                      onClick={() => handleDelete(paper.id)}
                      className="p-2 text-destructive hover:bg-destructive/10 rounded-lg transition-colors"
                      title="Delete"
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
    </main>
  );
}
