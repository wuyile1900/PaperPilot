"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import {
  ArrowLeft,
  Send,
  Loader2,
  BookOpen,
  MessageSquare,
  ChevronRight,
  Sparkles,
} from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { papers, chat } from "@/lib/api";

interface Paper {
  id: string;
  title: string | null;
  authors: string[];
  abstract: string | null;
  section_tree: any;
  parse_status: string;
}

interface Message {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  citations?: any[];
  thinking_steps?: any[];
}

export default function PaperChatPage() {
  const params = useParams();
  const router = useRouter();
  const paperId = params.id as string;

  const [paper, setPaper] = useState<Paper | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [conversationId, setConversationId] = useState<string>("");
  const [isThinking, setIsThinking] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Load paper info
  useEffect(() => {
    papers.get(paperId).then(setPaper).catch(console.error);
  }, [paperId]);

  // Create or load conversation
  useEffect(() => {
    const initConversation = async () => {
      try {
        const conv = await chat.createConversation(paperId, "single");
        setConversationId(conv.id);
        const msgs = await chat.getMessages(conv.id);
        setMessages(msgs);
      } catch (err) {
        console.error("Failed to init conversation:", err);
      }
    };
    initConversation();
  }, [paperId]);

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSend = useCallback(async () => {
    if (!input.trim() || !conversationId || isLoading) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      role: "user",
      content: input.trim(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setIsLoading(true);
    setIsThinking(false);

    const assistantMessage: Message = {
      id: (Date.now() + 1).toString(),
      role: "assistant",
      content: "",
      citations: [],
    };
    setMessages((prev) => [...prev, assistantMessage]);

    let currentContent = "";
    let currentCitations: any[] = [];

    chat.sendMessage(
      conversationId,
      userMessage.content,
      (chunk) => {
        if (chunk.type === "content") {
          currentContent += chunk.text;
          setMessages((prev) =
            prev.map((msg) =
              msg.id === assistantMessage.id
                ? { ...msg, content: currentContent, citations: currentCitations }
                : msg
            )
          );
        } else if (chunk.type === "citation") {
          currentCitations.push(chunk.data);
          setMessages((prev) =
            prev.map((msg) =
              msg.id === assistantMessage.id
                ? { ...msg, citations: currentCitations }
                : msg
            )
          );
        } else if (chunk.type === "thinking") {
          setIsThinking(true);
          setTimeout(() => setIsThinking(false), 2000);
        }
      },
      () => {
        setIsLoading(false);
      },
      (err) => {
        console.error("Chat error:", err);
        setIsLoading(false);
      }
    );
  }, [input, conversationId, isLoading]);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  if (!paper) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background flex flex-col">
      {/* Header */}
      <header className="border-b border-border bg-card/50 backdrop-blur-sm sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 py-3 flex items-center gap-4">
          <button
            onClick={() => router.push("/")}
            className="p-2 hover:bg-muted rounded-lg transition-colors"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div className="flex-1 min-w-0">
            <h1 className="font-semibold truncate">
              {paper.title || "Untitled Paper"}
            </h1>
            <p className="text-xs text-muted-foreground truncate">
              {paper.authors?.join(", ") || "Unknown authors"}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <span className="px-2 py-1 text-xs rounded-full bg-green-500/20 text-green-400">
              {paper.parse_status}
            </span>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <div className="flex-1 flex overflow-hidden">
        {/* Sidebar - Paper Info */}
        <aside className="w-80 border-r border-border bg-card/30 overflow-y-auto hidden lg:block">
          <div className="p-4 space-y-4">
            <div>
              <h3 className="text-sm font-semibold mb-2 flex items-center gap-2">
                <BookOpen className="w-4 h-4" /> Paper Info
              </h3>
              {paper.abstract && (
                <p className="text-sm text-muted-foreground leading-relaxed">
                  {paper.abstract}
                </p>
              )}
            </div>

            {paper.section_tree && (
              <div>
                <h3 className="text-sm font-semibold mb-2">Sections</h3>
                <SectionTree node={paper.section_tree} />
              </div>
            )}
          </div>
        </aside>

        {/* Chat Area */}
        <main className="flex-1 flex flex-col min-w-0">
          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {messages.length === 0 && (
              <div className="flex flex-col items-center justify-center h-full text-center">
                <MessageSquare className="w-12 h-12 text-muted-foreground mb-4" />
                <h3 className="text-lg font-medium mb-2">Start a conversation</h3>
                <p className="text-sm text-muted-foreground max-w-md">
                  Ask questions about methods, experiments, results, or request a summary of this paper.
                </p>
              </div>
            )}

            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex ${
                  msg.role === "user" ? "justify-end" : "justify-start"
                }`}
              >
                <div
                  className={`max-w-[80%] rounded-2xl px-4 py-3 ${
                    msg.role === "user"
                      ? "bg-primary text-primary-foreground"
                      : "bg-card border border-border"
                  }`}
                >
                  {msg.role === "assistant" && isThinking && msg.content === "" ? (
                    <div className="flex items-center gap-2 text-muted-foreground">
                      <Sparkles className="w-4 h-4 animate-pulse" />
                      <span className="text-sm">Thinking...</span>
                    </div>
                  ) : (
                    <div className="markdown-body text-sm">
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>
                        {msg.content}
                      </ReactMarkdown>
                    </div>
                  )}

                  {/* Citations */}
                  {msg.citations && msg.citations.length > 0 && (
                    <div className="mt-3 pt-3 border-t border-border/50 space-y-1">
                      {msg.citations.map((citation, i) => (
                        <div
                          key={i}
                          className="flex items-center gap-2 text-xs text-muted-foreground"
                        >
                          <span className="px-1.5 py-0.5 bg-primary/10 rounded text-primary font-mono">
                            [{i + 1}]
                          </span>
                          <span>
                            {citation.section
                              ? `${citation.section}`
                              : "Unknown section"}
                            {citation.page && ` · p.${citation.page}`}
                          </span>
                          {citation.confidence && (
                            <span className="text-xs opacity-60">
                              ({(citation.confidence * 100).toFixed(0)}%)
                            </span>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}
            <div ref={messagesEndRef} />
          </div>

          {/* Input Area */}
          <div className="border-t border-border p-4">
            <div className="max-w-3xl mx-auto flex items-end gap-2">
              <textarea
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask about methods, results, or request a summary..."
                rows={1}
                className="flex-1 resize-none bg-card border border-border rounded-xl px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-primary/50 min-h-[44px] max-h-[200px]"
                style={{ height: "auto" }}
              />
              <button
                onClick={handleSend}
                disabled={!input.trim() || isLoading}
                className="p-3 bg-primary text-primary-foreground rounded-xl hover:bg-primary/90 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {isLoading ? (
                  <Loader2 className="w-5 h-5 animate-spin" />
                ) : (
                  <Send className="w-5 h-5" />
                )}
              </button>
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}

// Recursive Section Tree Component
function SectionTree({ node, level = 0 }: { node: any; level?: number }) {
  if (!node || !node.children) return null;

  return (
    <ul className="space-y-1">
      {node.children.map((child: any, i: number) => (
        <li key={i}>
          <div
            className="flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground cursor-pointer py-0.5"
            style={{ paddingLeft: `${level * 16}px` }}
          >
            {child.children?.length > 0 && (
              <ChevronRight className="w-3 h-3" />
            )}
            <span className="truncate">{child.title}</span>
          </div>
          {child.children?.length > 0 && (
            <SectionTree node={child} level={level + 1} />
          )}
        </li>
      ))}
    </ul>
  );
}
