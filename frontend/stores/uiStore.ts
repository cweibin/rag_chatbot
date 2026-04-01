import { create } from 'zustand';
import { devtools, persist } from 'zustand/middleware';

// Theme types
type Theme = 'light' | 'dark' | 'system';

// Sidebar state
interface SidebarState {
  isOpen: boolean;
  isCollapsed: boolean;
}

// Modal state
interface ModalState {
  [key: string]: boolean;
}

// UI Store State
interface UIState {
  theme: Theme;
  sidebar: SidebarState;
  modals: ModalState;
  isLoading: boolean;
  notifications: Notification[];
}

// UI Store Actions
interface UIActions {
  setTheme: (theme: Theme) => void;
  toggleSidebar: () => void;
  setSidebarOpen: (isOpen: boolean) => void;
  toggleSidebarCollapse: () => void;
  openModal: (modalId: string) => void;
  closeModal: (modalId: string) => void;
  toggleModal: (modalId: string) => void;
  setLoading: (isLoading: boolean) => void;
  addNotification: (notification: Omit<Notification, 'id'>) => void;
  removeNotification: (id: string) => void;
  clearNotifications: () => void;
}

// Notification type
interface Notification {
  id: string;
  type: 'success' | 'error' | 'warning' | 'info';
  title: string;
  message?: string;
  duration?: number;
}

type UIStore = UIState & UIActions;

const initialState: UIState = {
  theme: 'system',
  sidebar: {
    isOpen: true,
    isCollapsed: false,
  },
  modals: {},
  isLoading: false,
  notifications: [],
};

// Generate unique ID for notifications
const generateNotificationId = () => `notification-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;

export const useUIStore = create<UIStore>()(
  devtools(
    persist(
      (set, get) => ({
        ...initialState,

        setTheme: (theme) => {
          set({ theme });
          // Apply theme to document
          if (typeof window !== 'undefined') {
            const root = document.documentElement;
            if (theme === 'dark') {
              root.classList.add('dark');
            } else if (theme === 'light') {
              root.classList.remove('dark');
            } else {
              // System preference
              const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
              if (prefersDark) {
                root.classList.add('dark');
              } else {
                root.classList.remove('dark');
              }
            }
          }
        },

        toggleSidebar: () => {
          set((state) => ({
            sidebar: {
              ...state.sidebar,
              isOpen: !state.sidebar.isOpen,
            },
          }));
        },

        setSidebarOpen: (isOpen) => {
          set((state) => ({
            sidebar: {
              ...state.sidebar,
              isOpen,
            },
          }));
        },

        toggleSidebarCollapse: () => {
          set((state) => ({
            sidebar: {
              ...state.sidebar,
              isCollapsed: !state.sidebar.isCollapsed,
            },
          }));
        },

        openModal: (modalId) => {
          set((state) => ({
            modals: {
              ...state.modals,
              [modalId]: true,
            },
          }));
        },

        closeModal: (modalId) => {
          set((state) => ({
            modals: {
              ...state.modals,
              [modalId]: false,
            },
          }));
        },

        toggleModal: (modalId) => {
          set((state) => ({
            modals: {
              ...state.modals,
              [modalId]: !state.modals[modalId],
            },
          }));
        },

        setLoading: (isLoading) => {
          set({ isLoading });
        },

        addNotification: (notification) => {
          const id = generateNotificationId();
          const newNotification: Notification = {
            id,
            ...notification,
          };

          set((state) => ({
            notifications: [...state.notifications, newNotification],
          }));

          // Auto-remove notification after duration
          const duration = notification.duration ?? 5000;
          if (duration > 0) {
            setTimeout(() => {
              get().removeNotification(id);
            }, duration);
          }
        },

        removeNotification: (id) => {
          set((state) => ({
            notifications: state.notifications.filter((n) => n.id !== id),
          }));
        },

        clearNotifications: () => {
          set({ notifications: [] });
        },
      }),
      {
        name: 'ui-storage',
        partialize: (state) => ({
          theme: state.theme,
          sidebar: state.sidebar,
        }),
      }
    ),
    { name: 'UIStore' }
  )
);

// Selectors
export const useTheme = () => useUIStore((state) => state.theme);

export const useSidebar = () => useUIStore((state) => state.sidebar);

export const useSidebarOpen = () => useUIStore((state) => state.sidebar.isOpen);

export const useSidebarCollapsed = () => useUIStore((state) => state.sidebar.isCollapsed);

export const useModal = (modalId: string) => useUIStore((state) => state.modals[modalId] ?? false);

export const useNotifications = () => useUIStore((state) => state.notifications);

export const useIsLoading = () => useUIStore((state) => state.isLoading);

// Helper hooks
export function useNotify() {
  const addNotification = useUIStore((state) => state.addNotification);

  return {
    success: (title: string, message?: string) =>
      addNotification({ type: 'success', title, message }),
    error: (title: string, message?: string) =>
      addNotification({ type: 'error', title, message }),
    warning: (title: string, message?: string) =>
      addNotification({ type: 'warning', title, message }),
    info: (title: string, message?: string) =>
      addNotification({ type: 'info', title, message }),
  };
}
