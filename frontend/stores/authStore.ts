import { create } from 'zustand';
import { devtools } from 'zustand/middleware';
import { User, AuthState, AuthActions, LoginCredentials, RegisterCredentials } from '@/types';
import { login as authLogin, logout as authLogout, register as authRegister, getCurrentUser } from '@/lib/auth';

interface AuthStore extends AuthState, AuthActions {
  init: () => Promise<void>;
}

const initialState: AuthState = {
  user: null,
  isAuthenticated: false,
  isLoading: true,
  error: null,
};

export const useAuthStore = create<AuthStore>()(
  devtools(
    (set) => ({
      ...initialState,

      setUser: (user) => {
        set({ user, isAuthenticated: !!user });
      },

      setAuthenticated: (isAuthenticated) => {
        set({ isAuthenticated });
      },

      setLoading: (isLoading) => {
        set({ isLoading });
      },

      setError: (error) => {
        set({ error });
      },

      init: async () => {
        set({ isLoading: true, error: null });
        try {
          const user = await getCurrentUser();
          set({
            user,
            isAuthenticated: !!user,
            isLoading: false,
          });
        } catch (error) {
          set({
            user: null,
            isAuthenticated: false,
            isLoading: false,
          });
        }
      },

      login: async (credentials: LoginCredentials) => {
        set({ isLoading: true, error: null });
        try {
          await authLogin(credentials);
          // After successful login, fetch user profile
          const user = await getCurrentUser();
          set({
            user,
            isAuthenticated: true,
            isLoading: false,
          });
        } catch (error) {
          const errorMessage = error instanceof Error ? error.message : 'Login failed';
          set({
            error: errorMessage,
            isLoading: false,
          });
          throw error;
        }
      },

      logout: () => {
        authLogout();
        set({
          user: null,
          isAuthenticated: false,
          error: null,
        });
      },

      reset: () => {
        set(initialState);
      },
    }),
    { name: 'AuthStore' }
  )
);

// Selectors for optimized re-renders
export const useUser = () => useAuthStore((state) => state.user);

export const useIsAuthenticated = () => useAuthStore((state) => state.isAuthenticated);

export const useAuthLoading = () => useAuthStore((state) => state.isLoading);

export const useAuthError = () => useAuthStore((state) => state.error);

// Helper hook to check if user has specific role/permission
export function useHasPermission(_permission: string): boolean {
  const user = useAuthStore((state) => state.user);
  // Implement permission check based on your auth system
  return !!user;
}
