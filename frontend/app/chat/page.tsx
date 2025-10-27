"use client";

import { useState, useEffect, useRef, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card } from "@/components/ui/card";
import { Send, Loader2 } from "lucide-react";
import Image from "next/image";
import { api, type ChatMessage, type ChatResponse } from "@/lib/api";

function ChatInterface() {
  const searchParams = useSearchParams();
  const initialQuery = searchParams.get("q");

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId] = useState(() => `user_${Date.now()}`);
  const [currentResponse, setCurrentResponse] = useState<ChatResponse | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    if (initialQuery) {
      handleSend(initialQuery);
    }
  }, [initialQuery]);

  const handleSend = async (query?: string) => {
    const messageText = query || input.trim();
    if (!messageText) return;

    // Add user message
    const userMessage: ChatMessage = {
      role: "user",
      content: messageText,
    };
    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setIsLoading(true);

    try {
      const response = await api.chat({
        session_id: sessionId,
        query: messageText,
        include_sources: true,
        include_confidence: true,
      });

      // Add assistant message
      const assistantMessage: ChatMessage = {
        role: "assistant",
        content: response.answer,
      };
      setMessages((prev) => [...prev, assistantMessage]);
      setCurrentResponse(response);
    } catch (error) {
      console.error("Error:", error);
      const errorMessage: ChatMessage = {
        role: "assistant",
        content: "Sorry, I encountered an error. Please try again.",
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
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
              className="text-gray-300 hover:text-white hover:bg-white/10">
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
                      className={`max-w-[80%] rounded-lg px-4 py-3 ${
                        message.role === "user"
                          ? "bg-white/10 text-white border border-white/20"
                          : "bg-black/40 text-gray-100 border border-white/10"
                      }`}>
                      <p className="whitespace-pre-wrap">{message.content}</p>
                    </div>
                  </div>
                ))}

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
                  <span>📚</span>
                  Sources ({currentResponse.sources.length})
                </h3>

                {currentResponse.sources.map((source, idx) => (
                  <Card
                    key={idx}
                    className="bg-white/5 border-white/10">
                    <div className="p-3 space-y-2">
                      <div className="flex items-start justify-between">
                        <span className="text-sm font-medium text-white">
                          {source.source_type === "vector" ? "📄" : "🔗"}{" "}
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
                  <Card className="bg-white/5 border-white/10 mt-4">
                    <div className="p-3 space-y-3">
                      <h4 className="text-sm font-semibold text-white">📊 Confidence</h4>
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
                              className="h-full bg-green-500"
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
