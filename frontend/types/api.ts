// API Response Types
export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  error?: ApiError;
}

export interface ApiError {
  code: string;
  message: string;
  details?: Record<string, unknown>;
}

// API Configuration
export interface ApiConfig {
  baseURL: string;
  timeout?: number;
  headers?: Record<string, string>;
}

// Knowledge Base Types
export interface KnowledgeBase {
  id: number;
  name: string;
  description: string | null;
  user_id: number;
  collection_name: string;
  document_count: number;
  chunk_count: number;
  chunk_size: number;
  chunk_overlap: number;
  is_active: boolean;
  is_public: boolean;
  created_at: string;
  updated_at: string;
}

export interface KnowledgeBaseCreate {
  name: string;
  description?: string;
  chunk_size?: number;
  chunk_overlap?: number;
  is_public?: boolean;
}

export interface KnowledgeBaseUpdate {
  name?: string;
  description?: string;
  is_active?: boolean;
  is_public?: boolean;
  chunk_size?: number;
  chunk_overlap?: number;
}

// Document Types (for RAG)
export interface Document {
  id: number;
  title: string;
  knowledge_base_id: number;
  filename: string;
  original_filename: string;
  file_path: string;
  file_size: number;
  file_type: string;
  file_hash: string;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  chunk_count: number;
  character_count: number;
  error_message?: string;
  created_at: string;
  updated_at: string;
}

export interface DocumentCreate {
  knowledge_base_id: number;
  file: File;
}

export interface UploadResponse {
  documentId: string;
  status: string;
}

// Health Check
export interface HealthCheckResponse {
  status: 'healthy' | 'unhealthy';
  version: string;
  timestamp: string;
}

// Error Types
export type ErrorCode =
  | 'UNAUTHORIZED'
  | 'FORBIDDEN'
  | 'NOT_FOUND'
  | 'VALIDATION_ERROR'
  | 'INTERNAL_ERROR'
  | 'RATE_LIMIT_EXCEEDED';

export class AppError extends Error {
  code: ErrorCode;
  statusCode: number;
  details?: Record<string, unknown>;

  constructor(
    message: string,
    code: ErrorCode,
    statusCode: number = 500,
    details?: Record<string, unknown>
  ) {
    super(message);
    this.name = 'AppError';
    this.code = code;
    this.statusCode = statusCode;
    this.details = details;
  }
}
