import { useEffect, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import { useAuthStore, useIsAuthenticated, useAuthLoading } from '@/stores';

interface UseSessionOptions {
  required?: boolean;
  redirectTo?: string;
}

export function useSession(options: UseSessionOptions = {}) {
  const { required = false, redirectTo = '/login' } = options;
  const router = useRouter();

  const user = useAuthStore((state) => state.user);
  const isAuthenticated = useIsAuthenticated();
  const isLoading = useAuthLoading();
  const init = useAuthStore((state) => state.init);
  const logout = useAuthStore((state) => state.logout);

  // Initialize auth state on mount
  useEffect(() => {
    init();
  }, [init]);

  // Redirect if authentication is required but user is not authenticated
  useEffect(() => {
    if (!isLoading && required && !isAuthenticated) {
      router.push(redirectTo);
    }
  }, [isLoading, required, isAuthenticated, router, redirectTo]);

  const handleLogout = useCallback(async () => {
    logout();
    router.push('/login');
  }, [logout, router]);

  return {
    user,
    isAuthenticated,
    isLoading,
    logout: handleLogout,
  };
}

// Hook for protecting pages that require authentication
export function useRequireAuth(redirectTo: string = '/login') {
  return useSession({ required: true, redirectTo });
}

// Hook for guest-only pages (like login page)
export function useGuestOnly(redirectTo: string = '/chat') {
  const router = useRouter();
  const isAuthenticated = useIsAuthenticated();
  const isLoading = useAuthLoading();
  const init = useAuthStore((state) => state.init);

  useEffect(() => {
    init();
  }, [init]);

  useEffect(() => {
    if (!isLoading && isAuthenticated) {
      router.push(redirectTo);
    }
  }, [isLoading, isAuthenticated, router, redirectTo]);

  return {
    isLoading,
    isAuthenticated,
  };
}
