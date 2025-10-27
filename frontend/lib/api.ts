import axios from 'axios';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export interface QueryRequest {
  query: string;
  include_sources?: boolean;
  include_confidence?: boolean;
  include_decision_log?: boolean;
}

export interface ChatRequest {
  session_id?: string;
  query: string;
  include_sources?: boolean;
  include_confidence?: boolean;
  reset_conversation?: boolean;
}

export interface SourceAttribution {
  index: number;
  source_type: string;
  database: string;
  page: number | null;
  score: number;
}

export interface ConfidenceScores {
  retrieval_quality: number;
  answer_grounding: number;
  citation_coverage: number;
  overall: number;
}

export interface ChatMessage {
  role: string;
  content: string;
  timestamp?: string;
}

export interface QueryResponse {
  answer: string;
  confidence?: ConfidenceScores;
  sources?: SourceAttribution[];
  retrieval_strategy?: string;
  why_strategy?: string;
  decision_log?: string[];
  processing_time_ms?: number;
}

export interface ChatResponse {
  session_id: string;
  answer: string;
  confidence?: ConfidenceScores;
  sources?: SourceAttribution[];
  retrieval_strategy?: string;
  why_strategy?: string;
  conversation_history?: ChatMessage[];
  processing_time_ms?: number;
}

export const api = {
  // Single query (stateless)
  async query(request: QueryRequest): Promise<QueryResponse> {
    const response = await axios.post<QueryResponse>(`${API_BASE_URL}/query`, request);
    return response.data;
  },

  // Conversational chat (stateful)
  async chat(request: ChatRequest): Promise<ChatResponse> {
    const response = await axios.post<ChatResponse>(`${API_BASE_URL}/chat`, request);
    return response.data;
  },

  // Health check
  async health() {
    const response = await axios.get(`${API_BASE_URL}/health`);
    return response.data;
  },

  // System stats
  async stats() {
    const response = await axios.get(`${API_BASE_URL}/stats`);
    return response.data;
  },
};
