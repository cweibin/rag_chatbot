import { create } from 'zustand';
import { devtools, persist } from 'zustand/middleware';
import { Message, Conversation, ChatState, ChatActions, SourceReference } from '@/types';
import { generateId } from '@/lib/utils';

interface ChatStore extends ChatState, ChatActions {
  conversations: Conversation[];
  setConversations: (conversations: Conversation[]) => void;
  addConversation: (conversation: Conversation) => void;
  removeConversation: (id: string) => void;
  updateMessageId: (oldId: string, newId: string) => void;
  updateMessageSources: (id: string, sources: SourceReference[]) => void;
}

const initialState: ChatState = {
  currentConversationId: null,
  selectedKnowledgeBaseId: null,
  messages: [],
  isStreaming: false,
  error: null,
};

export const useChatStore = create<ChatStore>()(
  devtools(
    persist(
      (set, get) => ({
        ...initialState,
        conversations: [],

        setCurrentConversation: (id) => {
          set({ currentConversationId: id });
        },

        setSelectedKnowledgeBase: (id) => {
          set({ selectedKnowledgeBaseId: id });
        },

        addMessage: (message) => {
          set((state) => ({
            messages: [...state.messages, message],
          }));
        },

        updateMessage: (id, content) => {
          set((state) => ({
            messages: state.messages.map((msg) =>
              msg.id === id ? { ...msg, content } : msg
            ),
          }));
        },

        setMessages: (messages) => {
          set({ messages });
        },

        setStreaming: (isStreaming) => {
          set({ isStreaming });
        },

        setError: (error) => {
          set({ error });
        },

        clearMessages: () => {
          set({ messages: [] });
        },

        reset: () => {
          set(initialState);
        },

        setConversations: (conversations) => {
          set({ conversations });
        },

        addConversation: (conversation) => {
          set((state) => ({
            conversations: [conversation, ...state.conversations],
          }));
        },

        removeConversation: (id) => {
          set((state) => ({
            conversations: state.conversations.filter((c) => c.id !== id),
            currentConversationId:
              state.currentConversationId === id ? null : state.currentConversationId,
          }));
        },

        updateMessageId: (oldId, newId) => {
          set((state) => ({
            messages: state.messages.map((msg) =>
              msg.id === oldId ? { ...msg, id: newId } : msg
            ),
          }));
        },

        updateMessageSources: (id, sources) => {
          set((state) => ({
            messages: state.messages.map((msg) =>
              msg.id === id ? { ...msg, sources, isStreaming: false } : msg
            ),
          }));
        },
      }),
      {
        name: 'chat-storage',
        partialize: (state) => ({
          currentConversationId: state.currentConversationId,
          selectedKnowledgeBaseId: state.selectedKnowledgeBaseId,
          conversations: state.conversations,
        }),
      }
    ),
    { name: 'ChatStore' }
  )
);

// Selectors for optimized re-renders
export const useCurrentConversationId = () =>
  useChatStore((state) => state.currentConversationId);

export const useSelectedKnowledgeBaseId = () =>
  useChatStore((state) => state.selectedKnowledgeBaseId);

export const useMessages = () => useChatStore((state) => state.messages);

export const useIsStreaming = () => useChatStore((state) => state.isStreaming);

export const useChatError = () => useChatStore((state) => state.error);

export const useConversations = () => useChatStore((state) => state.conversations);

// Helper hook to create a new message
export function useCreateMessage() {
  const addMessage = useChatStore((state) => state.addMessage);
  const currentConversationId = useChatStore((state) => state.currentConversationId);

  return (role: 'user' | 'assistant' | 'system', content: string) => {
    const message: Message = {
      id: generateId(),
      conversationId: currentConversationId || '',
      role,
      content,
      createdAt: new Date().toISOString(),
    };

    addMessage(message);
    return message;
  };
}
