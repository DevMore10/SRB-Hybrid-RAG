'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Send } from 'lucide-react';
import Image from 'next/image';

export default function Home() {
  const [query, setQuery] = useState('');
  const router = useRouter();

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim()) {
      router.push(`/chat?q=${encodeURIComponent(query.trim())}`);
    }
  };

  const sampleQueries = [
    "What is the attendance requirement?",
    "Show me Computer Science semester 3 courses",
    "Who is the Vice Chancellor?",
  ];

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
      <div className="relative z-10 flex flex-col items-center justify-center min-h-screen px-4">
        {/* Logo */}
        <div className="mb-8">
          <Image
            src="/nmims_black_logo.jpg"
            alt="NMIMS Logo"
            width={200}
            height={80}
            className="opacity-90"
          />
        </div>

        {/* Title */}
        <div className="text-center mb-12">
          <h1 className="text-4xl md:text-5xl font-bold text-white mb-3">
            NMIMS Student Resource Book
          </h1>
          <p className="text-lg md:text-xl text-gray-300">
            AI-Powered Intelligent Search
          </p>
        </div>

        {/* Search Box */}
        <form onSubmit={handleSubmit} className="w-full max-w-2xl mb-8">
          <div className="relative flex items-center">
            <Input
              type="text"
              placeholder="Ask me anything about NMIMS policies..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="h-14 pr-14 bg-black/40 border-white/20 text-white placeholder:text-gray-400 text-lg"
            />
            <Button
              type="submit"
              size="icon"
              className="absolute right-2 h-10 w-10 bg-white/10 hover:bg-white/20 border border-white/30"
              disabled={!query.trim()}
            >
              <Send className="h-4 w-4 text-white" />
            </Button>
          </div>
        </form>

        {/* Sample Queries */}
        <div className="w-full max-w-2xl">
          <p className="text-sm text-gray-400 mb-3">Try asking:</p>
          <div className="flex flex-col gap-2">
            {sampleQueries.map((sample, idx) => (
              <button
                key={idx}
                onClick={() => setQuery(sample)}
                className="text-left px-4 py-2 rounded-md bg-white/5 hover:bg-white/10 border border-white/10 text-gray-300 text-sm transition-colors"
              >
                {sample}
              </button>
            ))}
          </div>
        </div>

        {/* Get Started Button */}
        <Button
          onClick={() => router.push('/chat')}
          size="lg"
          className="mt-12 bg-white/10 hover:bg-white/20 border border-white/30 text-white"
        >
          Get Started
        </Button>
      </div>
    </div>
  );
}
