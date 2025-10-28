"use client";

import { useState, useEffect, useRef, Suspense } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card } from "@/components/ui/card";
import { Send, Loader2, Plus, BookOpen, BarChart3 } from "lucide-react";
import Image from "next/image";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { api, type ChatMessage, type ChatResponse } from "@/lib/api";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function ChatInterface() {
  const searchParams = useSearchParams();
  const initialQuery = searchParams.get("q");
  const router = useRouter();

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId] = useState(() => `user_${Date.now()}`);
  const [currentResponse, setCurrentResponse] = useState<ChatResponse | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const [hasInitialized, setHasInitialized] = useState(false);
  const [streamingContent, setStreamingContent] = useState<string>("");
  // Guards to prevent duplicate sends (StrictMode double-mount, rapid double submit)
  const sendingRef = useRef(false);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  // Best-effort markdown normalization to turn inline bullets into real lists
  const normalizeMarkdown = (text: string) => {
    let t = text;
    // Turn inline bullets like "...: * Item one. * Item two." into real markdown bullets
    t = t.replace(/(^|[\.:;\]\)])\s*\*\s+/g, "$1\n\n- ");
    // Also support middle-dot bullets " • " if present
    t = t.replace(/(^|[\.:;\]\)])\s*•\s+/g, "$1\n\n- ");
    // Collapse excessive blank lines
    t = t.replace(/\n{3,}/g, "\n\n");
    // Within list items, format `Label: Explanation` as **Label:** _Explanation_
    t = t.replace(
      /^(\s*-\s*)([^:\n]+):\s*(.+)$/gm,
      (_m, bullet: string, label: string, expl: string) => {
        const safeLabel = /\*\*/.test(label) ? label.trim() : `**${label.trim()}**`;
        const safeExpl = `_${expl.trim()}_`;
        return `${bullet}${safeLabel}: ${safeExpl}`;
      }
    );
    return t.trim();
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, streamingContent]);

  useEffect(() => {
    if (!initialQuery) return;

    // Use sessionStorage to ensure we only process a given initial query once per session
    const initKey = `chat_init_${sessionId}_${initialQuery}`;
    if (sessionStorage.getItem(initKey)) return;

    sessionStorage.setItem(initKey, "1");
    setHasInitialized(true);
    // Fire and forget
    handleSend(initialQuery);
    // Remove the ?q= param to avoid re-trigger on future mounts
    router.replace("/chat");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialQuery]);

  const handleSend = async (query?: string) => {
    const messageText = query || input.trim();
    if (!messageText) return;
    if (sendingRef.current) return; // prevent re-entrancy
    sendingRef.current = true;

    // Add user message
    const userMessage: ChatMessage = {
      role: "user",
      content: messageText,
    };
    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setIsLoading(true);
    setStreamingContent("");

    try {
      // Use streaming endpoint
      console.log("Calling streaming endpoint:", `${API_BASE_URL}/chat/stream`);
      const response = await fetch(`${API_BASE_URL}/chat/stream`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          session_id: sessionId,
          query: messageText,
          include_sources: true,
          include_confidence: true,
        }),
      });

      console.log("Response status:", response.status, response.ok);

      if (!response.ok) {
        throw new Error(`Failed to fetch stream: ${response.status}`);
      }

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();
      let accumulatedContent = "";
      let tempResponse: any = { sources: [], confidence: null };

      if (reader) {
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          const chunk = decoder.decode(value);
          const lines = chunk.split("\n");

          for (const line of lines) {
            if (line.startsWith("data: ")) {
              try {
                const data = JSON.parse(line.slice(6));
                console.log("Received data:", data.type, data);

                if (data.type === "content") {
                  accumulatedContent += data.content;
                  setStreamingContent(normalizeMarkdown(accumulatedContent));
                } else if (data.type === "sources") {
                  tempResponse.sources = data.sources;
                  console.log("Got sources:", data.sources.length);
                } else if (data.type === "confidence") {
                  tempResponse.confidence = data.confidence;
                } else if (data.type === "done") {
                  console.log("Stream complete, accumulated:", accumulatedContent.length, "chars");
                  // Final message
                  const finalText = normalizeMarkdown(accumulatedContent);
                  const assistantMessage: ChatMessage = {
                    role: "assistant",
                    content: finalText,
                  };
                  setMessages((prev) => [...prev, assistantMessage]);
                  setStreamingContent("");
                  setCurrentResponse({
                    session_id: sessionId,
                    answer: finalText,
                    ...tempResponse,
                  });
                } else if (data.type === "error") {
                  throw new Error(data.error);
                }
              } catch (parseError) {
                console.error("Failed to parse SSE data:", line, parseError);
              }
            }
          }
        }
      }
    } catch (error) {
      console.error("Error:", error);
      const errorMessage: ChatMessage = {
        role: "assistant",
        content: "Sorry, I encountered an error. Please try again.",
      };
      setMessages((prev) => [...prev, errorMessage]);
      setStreamingContent("");
    } finally {
      setIsLoading(false);
      sendingRef.current = false;
    }
  };

  return (
    <div className="min-h-screen w-full relative">
      {/* Crimson Depth Background */}
      <div
        className="absolute inset-0 z-0"
        style={{
          background: "radial-gradient(125% 125% at 50% 10%, #000000 40%, #2b0707 100%)",
        }}
      />

      {/* Content */}
      <div className="relative z-10 h-screen flex flex-col">
        {/* Header */}
        <header className="border-b border-white/10 bg-black/20 backdrop-blur-sm">
          <div className="container mx-auto px-4 py-3 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Image
                src="/nmims_black_logo.jpg"
                alt="NMIMS Logo"
                width={100}
                height={40}
                className="opacity-90"
              />
              {/* <span className="text-white font-semibold hidden sm:inline">
                SRB Assistant
              </span> */}
            </div>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => (window.location.href = "/")}
              className="text-gray-300 hover:text-white hover:bg-white/10 flex items-center gap-2">
              <Plus className="h-4 w-4" />
              New Chat
            </Button>
          </div>
        </header>

        {/* Main Content */}
        <div className="flex-1 overflow-hidden flex">
          {/* Chat Area */}
          <div className="flex-1 flex flex-col">
            {/* Messages */}
            <div className="flex-1 overflow-y-auto px-4 py-6">
              <div className="container mx-auto max-w-4xl space-y-4">
                {messages.length === 0 && (
                  <div className="text-center text-gray-400 mt-20">
                    <p>Start a conversation by asking a question</p>
                  </div>
                )}

                {messages.map((message, idx) => (
                  <div
                    key={idx}
                    className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}>
                    <div
                      className={`max-w-[85%] rounded-lg px-5 py-4 ${
                        message.role === "user"
                          ? "bg-white/10 text-white border border-white/20"
                          : "bg-black/40 text-gray-100 border border-white/10"
                      }`}>
                      {message.role === "user" ? (
                        <p className="text-base leading-relaxed whitespace-pre-wrap">
                          {message.content}
                        </p>
                      ) : (
                        <div className="prose prose-invert max-w-none">
                          <ReactMarkdown
                            remarkPlugins={[remarkGfm]}
                            components={{
                              // Headers with better hierarchy
                              h1: ({ node, ...props }: any) => (
                                <h1
                                  className="text-2xl font-bold text-white mb-4 mt-2 border-b border-white/20 pb-2"
                                  {...props}
                                />
                              ),
                              h2: ({ node, ...props }: any) => (
                                <h2
                                  className="text-xl font-bold text-white mb-3 mt-4"
                                  {...props}
                                />
                              ),
                              h3: ({ node, ...props }: any) => (
                                <h3
                                  className="text-lg font-semibold text-white mb-2 mt-3"
                                  {...props}
                                />
                              ),
                              h4: ({ node, ...props }: any) => (
                                <h4
                                  className="text-base font-semibold text-gray-200 mb-2 mt-2"
                                  {...props}
                                />
                              ),
                              // Paragraphs with better spacing
                              p: ({ node, ...props }: any) => (
                                <p
                                  className="text-gray-200 mb-3 leading-relaxed text-[15px]"
                                  {...props}
                                />
                              ),
                              // Lists with better styling
                              ul: ({ node, ...props }: any) => (
                                <ul
                                  className="list-none space-y-2 mb-4 ml-1"
                                  {...props}
                                />
                              ),
                              ol: ({ node, ...props }: any) => (
                                <ol
                                  className="list-decimal list-outside space-y-2 mb-4 ml-6"
                                  {...props}
                                />
                              ),
                              li: ({ node, children, ...props }: any) => (
                                <li
                                  className="text-gray-200 leading-relaxed text-[15px] pl-0"
                                  {...props}>
                                  <span className="inline-flex items-start">
                                    <span className="text-white/70 mr-2 mt-1">•</span>
                                    <span className="flex-1">{children}</span>
                                  </span>
                                </li>
                              ),
                              // Strong/bold with better contrast
                              strong: ({ node, ...props }: any) => (
                                <strong
                                  className="font-bold text-white"
                                  {...props}
                                />
                              ),
                              // Inline code
                              code: ({ node, className, children, ...props }: any) => {
                                const isInline = !className?.includes("language-");
                                return isInline ? (
                                  <code
                                    className="bg-white/15 px-1.5 py-0.5 rounded text-white/90 font-mono text-sm"
                                    {...props}>
                                    {children}
                                  </code>
                                ) : (
                                  <code
                                    className="block bg-white/10 p-3 rounded-lg text-gray-200 my-3 font-mono text-sm leading-relaxed overflow-x-auto"
                                    {...props}>
                                    {children}
                                  </code>
                                );
                              },
                              // Links
                              a: ({ node, ...props }: any) => (
                                <a
                                  className="text-white underline underline-offset-2 decoration-white/50 hover:decoration-white"
                                  {...props}
                                />
                              ),
                              // Blockquotes
                              blockquote: ({ node, ...props }: any) => (
                                <blockquote
                                  className="border-l-4 border-white/20 pl-4 py-2 my-3 italic text-gray-300 bg-white/5"
                                  {...props}
                                />
                              ),
                              // Tables
                              table: ({ node, ...props }: any) => (
                                <div className="overflow-x-auto my-4">
                                  <table
                                    className="min-w-full border border-white/20 text-sm"
                                    {...props}
                                  />
                                </div>
                              ),
                              thead: ({ node, ...props }: any) => (
                                <thead
                                  className="bg-white/10"
                                  {...props}
                                />
                              ),
                              th: ({ node, ...props }: any) => (
                                <th
                                  className="border border-white/20 px-3 py-2 text-left font-semibold text-white"
                                  {...props}
                                />
                              ),
                              td: ({ node, ...props }: any) => (
                                <td
                                  className="border border-white/20 px-3 py-2 text-gray-200"
                                  {...props}
                                />
                              ),
                              // Horizontal rule
                              hr: ({ node, ...props }: any) => (
                                <hr
                                  className="my-4 border-white/20"
                                  {...props}
                                />
                              ),
                            }}>
                            {message.content}
                          </ReactMarkdown>
                        </div>
                      )}
                    </div>
                  </div>
                ))}

                {/* Streaming message */}
                {streamingContent && (
                  <div className="flex justify-start">
                    <div className="max-w-[85%] rounded-lg px-5 py-4 bg-black/40 text-gray-100 border border-white/10">
                      <div className="prose prose-invert max-w-none">
                        <ReactMarkdown
                          remarkPlugins={[remarkGfm]}
                          components={{
                            h1: ({ node, ...props }: any) => (
                              <h1
                                className="text-2xl font-bold text-white mb-4 mt-2 border-b border-white/20 pb-2"
                                {...props}
                              />
                            ),
                            h2: ({ node, ...props }: any) => (
                              <h2
                                className="text-xl font-bold text-white mb-3 mt-4"
                                {...props}
                              />
                            ),
                            h3: ({ node, ...props }: any) => (
                              <h3
                                className="text-lg font-semibold text-white mb-2 mt-3"
                                {...props}
                              />
                            ),
                            h4: ({ node, ...props }: any) => (
                              <h4
                                className="text-base font-semibold text-gray-200 mb-2 mt-2"
                                {...props}
                              />
                            ),
                            p: ({ node, ...props }: any) => (
                              <p
                                className="text-gray-200 mb-3 leading-relaxed text-[15px]"
                                {...props}
                              />
                            ),
                            ul: ({ node, ...props }: any) => (
                              <ul
                                className="list-none space-y-2 mb-4 ml-1"
                                {...props}
                              />
                            ),
                            ol: ({ node, ...props }: any) => (
                              <ol
                                className="list-decimal list-outside space-y-2 mb-4 ml-6"
                                {...props}
                              />
                            ),
                            li: ({ node, children, ...props }: any) => (
                              <li
                                className="text-gray-200 leading-relaxed text-[15px] pl-0"
                                {...props}>
                                <span className="inline-flex items-start">
                                  <span className="text-white/70 mr-2 mt-1">•</span>
                                  <span className="flex-1">{children}</span>
                                </span>
                              </li>
                            ),
                            strong: ({ node, ...props }: any) => (
                              <strong
                                className="font-bold text-white"
                                {...props}
                              />
                            ),
                            code: ({ node, className, children, ...props }: any) => {
                              const isInline = !className?.includes("language-");
                              return isInline ? (
                                <code
                                  className="bg-white/15 px-1.5 py-0.5 rounded text-white/90 font-mono text-sm"
                                  {...props}>
                                  {children}
                                </code>
                              ) : (
                                <code
                                  className="block bg-white/10 p-3 rounded-lg text-gray-200 my-3 font-mono text-sm leading-relaxed overflow-x-auto"
                                  {...props}>
                                  {children}
                                </code>
                              );
                            },
                            a: ({ node, ...props }: any) => (
                              <a
                                className="text-white underline underline-offset-2 decoration-white/50 hover:decoration-white"
                                {...props}
                              />
                            ),
                          }}>
                          {streamingContent}
                        </ReactMarkdown>
                        <span className="inline-block w-1.5 h-1.5 bg-white/80 rounded-full animate-pulse ml-1 align-baseline"></span>
                      </div>
                    </div>
                  </div>
                )}

                {isLoading && (
                  <div className="flex justify-start">
                    <div className="bg-black/40 border border-white/10 rounded-lg px-4 py-3">
                      <Loader2 className="h-5 w-5 animate-spin text-gray-400" />
                    </div>
                  </div>
                )}

                <div ref={messagesEndRef} />
              </div>
            </div>

            {/* Input */}
            <div className="border-t border-white/10 bg-black/20 backdrop-blur-sm p-4">
              <div className="container mx-auto max-w-4xl">
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    handleSend();
                  }}
                  className="flex gap-2">
                  <Input
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    placeholder="Ask a follow-up question..."
                    disabled={isLoading}
                    className="bg-black/40 border-white/20 text-white placeholder:text-gray-500"
                  />
                  <Button
                    type="submit"
                    size="icon"
                    disabled={!input.trim() || isLoading}
                    className="bg-white/10 hover:bg-white/20 border border-white/30">
                    <Send className="h-4 w-4 text-white" />
                  </Button>
                </form>
              </div>
            </div>
          </div>

          {/* Sources Panel */}
          {currentResponse && currentResponse.sources && (
            <div className="hidden lg:block w-96 border-l border-white/10 bg-black/20 backdrop-blur-sm overflow-y-auto">
              <div className="p-4 space-y-4">
                <h3 className="text-lg font-semibold text-white flex items-center gap-2">
                  <BookOpen
                    className="h-5 w-5 text-red-400/60"
                    strokeWidth={2}
                  />
                  <span>Sources</span>
                  <span className="text-sm text-gray-400">({currentResponse.sources.length})</span>
                </h3>

                {currentResponse.sources.map((source, idx) => (
                  <Card
                    key={idx}
                    className="bg-white/5 border-white/10 hover:border-red-400/30 transition-colors">
                    <div className="p-3 space-y-2">
                      <div className="flex items-start justify-between">
                        <span className="text-sm font-medium text-white flex items-center gap-2">
                          {source.source_type === "vector" ? (
                            <svg
                              className="h-4 w-4 text-red-400"
                              fill="none"
                              viewBox="0 0 24 24"
                              stroke="currentColor"
                              strokeWidth={2}>
                              <path
                                strokeLinecap="round"
                                strokeLinejoin="round"
                                d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                              />
                            </svg>
                          ) : (
                            <svg
                              className="h-4 w-4 text-red-400"
                              fill="none"
                              viewBox="0 0 24 24"
                              stroke="currentColor"
                              strokeWidth={2}>
                              <path
                                strokeLinecap="round"
                                strokeLinejoin="round"
                                d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1"
                              />
                            </svg>
                          )}
                          {source.page ? `Page ${source.page}` : "Graph"}
                        </span>
                        <span className="text-xs text-gray-400">
                          {(source.score * 100).toFixed(1)}%
                        </span>
                      </div>
                      <p className="text-xs text-gray-400">{source.database}</p>
                    </div>
                  </Card>
                ))}

                {currentResponse.confidence && (
                  <Card className="bg-white/5 border-white/10 mt-4 hover:border-red-400/30 transition-colors">
                    <div className="p-3 space-y-3">
                      <h4 className="text-sm font-semibold text-white flex items-center gap-2">
                        <BarChart3
                          className="h-4 w-4 text-red-400"
                          strokeWidth={2}
                        />
                        Confidence
                      </h4>
                      <div className="space-y-2">
                        <div>
                          <div className="flex justify-between text-xs mb-1">
                            <span className="text-gray-400">Overall</span>
                            <span className="text-white">
                              {(currentResponse.confidence.overall * 100).toFixed(1)}%
                            </span>
                          </div>
                          <div className="h-2 bg-white/10 rounded-full overflow-hidden">
                            <div
                              className="h-full bg-red-500"
                              style={{
                                width: `${currentResponse.confidence.overall * 100}%`,
                              }}
                            />
                          </div>
                        </div>
                        <div className="text-xs space-y-1 text-gray-400">
                          <div className="flex justify-between">
                            <span>Retrieval</span>
                            <span>
                              {(currentResponse.confidence.retrieval_quality * 100).toFixed(1)}%
                            </span>
                          </div>
                          <div className="flex justify-between">
                            <span>Grounding</span>
                            <span>
                              {(currentResponse.confidence.answer_grounding * 100).toFixed(1)}%
                            </span>
                          </div>
                          <div className="flex justify-between">
                            <span>Citations</span>
                            <span>
                              {(currentResponse.confidence.citation_coverage * 100).toFixed(1)}%
                            </span>
                          </div>
                        </div>
                      </div>
                    </div>
                  </Card>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default function ChatPage() {
  return (
    <Suspense fallback={<div>Loading...</div>}>
      <ChatInterface />
    </Suspense>
  );
}
