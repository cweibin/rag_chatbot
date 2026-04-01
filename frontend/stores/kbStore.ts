import { create } from 'zustand';
import { devtools } from 'zustand/middleware';
import { KnowledgeBase, KnowledgeBaseCreate, KnowledgeBaseUpdate, Document } from '@/types';
import apiClient from '@/lib/api';

interface KBState {
  knowledgeBases: KnowledgeBase[];
  currentKB: KnowledgeBase | null;
  documents: Document[];
  isLoading: boolean;
  error: string | null;
  totalPages: number;
  currentPage: number;
}

interface KBActions {
  fetchKnowledgeBases: (page?: number, pageSize?: number) => Promise<void>;
  fetchKnowledgeBase: (id: number) => Promise<void>;
  createKnowledgeBase: (data: KnowledgeBaseCreate) => Promise<KnowledgeBase>;
  updateKnowledgeBase: (id: number, data: KnowledgeBaseUpdate) => Promise<void>;
  deleteKnowledgeBase: (id: number) => Promise<void>;
  fetchDocuments: (kbId: number) => Promise<void>;
  uploadDocument: (kbId: number, file: File) => Promise<void>;
  deleteDocument: (docId: number) => Promise<void>;
  setCurrentKB: (kb: KnowledgeBase | null) => void;
  clearError: () => void;
  reset: () => void;
}

const initialState: KBState = {
  knowledgeBases: [],
  currentKB: null,
  documents: [],
  isLoading: false,
  error: null,
  totalPages: 0,
  currentPage: 1,
};

export const useKBStore = create<KBState & KBActions>()(
  devtools(
    (set, get) => ({
      ...initialState,

      fetchKnowledgeBases: async (page = 1, pageSize = 20) => {
        set({ isLoading: true, error: null });
        try {
          const response = await apiClient.get('/knowledge-bases', {
            params: { page, page_size: pageSize },
          });
          set({
            knowledgeBases: response.data.items,
            totalPages: response.data.total_pages,
            currentPage: page,
            isLoading: false,
          });
        } catch (error) {
          set({
            error: error instanceof Error ? error.message : 'Failed to fetch knowledge bases',
            isLoading: false,
          });
        }
      },

      fetchKnowledgeBase: async (id: number) => {
        set({ isLoading: true, error: null });
        try {
          const response = await apiClient.get(`/knowledge-bases/${id}`);
          set({ currentKB: response.data, isLoading: false });
        } catch (error) {
          set({
            error: error instanceof Error ? error.message : 'Failed to fetch knowledge base',
            isLoading: false,
          });
        }
      },

      createKnowledgeBase: async (data: KnowledgeBaseCreate) => {
        set({ isLoading: true, error: null });
        try {
          const response = await apiClient.post('/knowledge-bases', data);
          const newKB = response.data;
          set((state) => ({
            knowledgeBases: [newKB, ...state.knowledgeBases],
            isLoading: false,
          }));
          return newKB;
        } catch (error) {
          set({
            error: error instanceof Error ? error.message : 'Failed to create knowledge base',
            isLoading: false,
          });
          throw error;
        }
      },

      updateKnowledgeBase: async (id: number, data: KnowledgeBaseUpdate) => {
        set({ isLoading: true, error: null });
        try {
          const response = await apiClient.patch(`/knowledge-bases/${id}`, data);
          const updatedKB = response.data;
          set((state) => ({
            knowledgeBases: state.knowledgeBases.map((kb) =>
              kb.id === id ? updatedKB : kb
            ),
            currentKB: state.currentKB?.id === id ? updatedKB : state.currentKB,
            isLoading: false,
          }));
        } catch (error) {
          set({
            error: error instanceof Error ? error.message : 'Failed to update knowledge base',
            isLoading: false,
          });
          throw error;
        }
      },

      deleteKnowledgeBase: async (id: number) => {
        set({ isLoading: true, error: null });
        try {
          await apiClient.delete(`/knowledge-bases/${id}`);
          set((state) => ({
            knowledgeBases: state.knowledgeBases.filter((kb) => kb.id !== id),
            currentKB: state.currentKB?.id === id ? null : state.currentKB,
            isLoading: false,
          }));
        } catch (error) {
          set({
            error: error instanceof Error ? error.message : 'Failed to delete knowledge base',
            isLoading: false,
          });
          throw error;
        }
      },

      fetchDocuments: async (kbId: number) => {
        set({ isLoading: true, error: null });
        try {
          const response = await apiClient.get(`/documents`, {
            params: { knowledge_base_id: kbId },
          });
          set({ documents: response.data.items || [], isLoading: false });
        } catch (error) {
          set({
            error: error instanceof Error ? error.message : 'Failed to fetch documents',
            isLoading: false,
          });
        }
      },

      uploadDocument: async (kbId: number, file: File) => {
        set({ isLoading: true, error: null });
        try {
          const formData = new FormData();
          formData.append('file', file);

          await apiClient.post(`/documents/upload?knowledge_base_id=${kbId}`, formData, {
            headers: { 'Content-Type': 'multipart/form-data' },
          });

          // Refresh documents after upload
          await get().fetchDocuments(kbId);
        } catch (error) {
          set({
            error: error instanceof Error ? error.message : 'Failed to upload document',
            isLoading: false,
          });
          throw error;
        }
      },

      deleteDocument: async (docId: number) => {
        set({ error: null });
        try {
          await apiClient.delete(`/documents/${docId}`);
          set((state) => ({
            documents: state.documents.filter((doc) => doc.id !== docId),
          }));
        } catch (error) {
          set({
            error: error instanceof Error ? error.message : 'Failed to delete document',
          });
          throw error;
        }
      },

      setCurrentKB: (kb) => set({ currentKB: kb }),

      clearError: () => set({ error: null }),

      reset: () => set(initialState),
    }),
    { name: 'KBStore' }
  )
);

// Selectors
export const useKnowledgeBases = () => useKBStore((state) => state.knowledgeBases);
export const useCurrentKB = () => useKBStore((state) => state.currentKB);
export const useKBDocuments = () => useKBStore((state) => state.documents);
export const useKBLoading = () => useKBStore((state) => state.isLoading);
export const useKBError = () => useKBStore((state) => state.error);
