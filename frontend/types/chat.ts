// Chat Message Types
export interface Message {
  id: string;
  conversationId: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  createdAt: string;
  sources?: SourceReference[];
  isStreaming?: boolean;
}

// Source Reference for RAG responses
// Matches backend API response format
export interface SourceReference {
  documentId: number;
  documentName: string;
  chunkId: string;
  content: string;
  score: number;
}

// Raw API response format (snake_case from backend)
export interface SourceReferenceAPI {
  document_id: number;
  document_name: string;
  chunk_id: string;
  content?: string;
  score: number;
}

// Convert API response to frontend format
export function convertSourceFromAPI(source: SourceReferenceAPI): SourceReference {
  return {
    documentId: source.document_id,
    documentName: source.document_name,
    chunkId: source.chunk_id,
    content: source.content || '',
    score: source.score,
  };
}

// Frontend-friendly source reference with computed fields
export interface SourceReferenceDisplay extends SourceReference {
  id: string; // Generated from chunkId for React key
}

// Conversation Types
export interface Conversation {
  id: string;
  title: string;
  createdAt: string;
  updatedAt: string;
  messageCount: number;
  lastMessage?: string;
}

export interface ConversationDetail extends Conversation {
  messages: Message[];
}

// Chat Request/Response Types
export interface ChatRequest {
  conversationId?: string;
  message: string;
  knowledgeBaseId?: number;
  documentIds?: string[];
}

export interface ChatResponse {
  conversationId: string;
  messageId: string;
  content: string;
  sources: SourceReference[];
}

// Streaming Event Types
export interface StreamChunk {
  type: 'content' | 'sources' | 'done' | 'error';
  content?: string;
  sources?: SourceReferenceAPI[];  // API returns snake_case
  error?: string;
}

// Pagination Types
export interface PaginatedResponse<T> {
  data: T[];
  total: number;
  page: number;
  pageSize: number;
  hasMore: boolean;
}

// Chat State for Zustand
export interface ChatState {
  currentConversationId: string | null;
  selectedKnowledgeBaseId: number | null;
  messages: Message[];
  isStreaming: boolean;
  error: string | null;
}

// Chat Actions for Zustand
export interface ChatActions {
  setCurrentConversation: (id: string | null) => void;
  setSelectedKnowledgeBase: (id: number | null) => void;
  addMessage: (message: Message) => void;
  updateMessage: (id: string, content: string) => void;
  setMessages: (messages: Message[]) => void;
  setStreaming: (isStreaming: boolean) => void;
  setError: (error: string | null) => void;
  clearMessages: () => void;
  reset: () => void;
}

// ============================================
// Feedback Types
// ============================================

// Feedback rating type
export type FeedbackRating = 'positive' | 'negative';

// Feedback categories for detailed feedback
export type FeedbackCategory =
  | 'accurate'
  | 'helpful'
  | 'clear'
  | 'inaccurate'
  | 'incomplete'
  | 'irrelevant'
  | 'confusing'
  | 'other';

// Request body for creating feedback
export interface FeedbackCreate {
  rating: FeedbackRating;
  comment?: string;
  categories?: FeedbackCategory[];
}

// Request body for updating feedback
export interface FeedbackUpdate {
  rating?: FeedbackRating;
  comment?: string;
  categories?: FeedbackCategory[];
}

// Feedback response from API
export interface Feedback {
  id: number;
  messageId: number;
  userId: number;
  rating: FeedbackRating;
  comment?: string;
  categories?: FeedbackCategory[];
  createdAt: string;
  updatedAt: string;
}

// Feedback state for UI components
export interface FeedbackState {
  feedback: Feedback | null;
  isLoading: boolean;
  error: string | null;
}
