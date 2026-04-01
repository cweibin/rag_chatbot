// User Types
export interface User {
  id: number;
  email: string;
  username: string;
  full_name?: string;
  avatar_url?: string;
  bio?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

// Auth Types - matches backend UserLogin schema
export interface LoginCredentials {
  username: string;  // Can be username or email
  password: string;
}

// Register credentials - matches backend UserCreate schema
export interface RegisterCredentials {
  email: string;
  username: string;
  password: string;
  full_name?: string;
}

// Auth response - matches backend Token schema
export interface AuthResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface Session {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
}

// Auth State for Zustand
export interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
}

// Auth Actions for Zustand
export interface AuthActions {
  setUser: (user: User | null) => void;
  setAuthenticated: (isAuthenticated: boolean) => void;
  setLoading: (isLoading: boolean) => void;
  setError: (error: string | null) => void;
  login: (credentials: LoginCredentials) => Promise<void>;
  logout: () => void;
  reset: () => void;
}
