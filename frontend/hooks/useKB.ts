'use client';

import { useCallback, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { message } from 'antd';
import {
  useKBStore,
  useKnowledgeBases,
  useCurrentKB,
  useKBDocuments,
  useKBLoading,
  useKBError,
} from '@/stores/kbStore';
import { KnowledgeBaseCreate, KnowledgeBaseUpdate } from '@/types';

export function useKB() {
  const router = useRouter();
  const store = useKBStore();
  const knowledgeBases = useKnowledgeBases();
  const currentKB = useCurrentKB();
  const documents = useKBDocuments();
  const loading = useKBLoading();
  const error = useKBError();

  const loadKnowledgeBases = useCallback(
    (page?: number, pageSize?: number) => {
      store.fetchKnowledgeBases(page, pageSize);
    },
    [store]
  );

  const loadKnowledgeBase = useCallback(
    (id: number) => {
      store.fetchKnowledgeBase(id);
    },
    [store]
  );

  const loadDocuments = useCallback(
    (kbId: number) => {
      store.fetchDocuments(kbId);
    },
    [store]
  );

  const createKB = useCallback(
    async (data: KnowledgeBaseCreate) => {
      try {
        const kb = await store.createKnowledgeBase(data);
        message.success('Knowledge base created successfully');
        return kb;
      } catch (err) {
        message.error(err instanceof Error ? err.message : 'Failed to create knowledge base');
        throw err;
      }
    },
    [store]
  );

  const updateKB = useCallback(
    async (id: number, data: KnowledgeBaseUpdate) => {
      try {
        await store.updateKnowledgeBase(id, data);
        message.success('Knowledge base updated successfully');
      } catch (err) {
        message.error(err instanceof Error ? err.message : 'Failed to update knowledge base');
        throw err;
      }
    },
    [store]
  );

  const deleteKB = useCallback(
    async (id: number) => {
      try {
        await store.deleteKnowledgeBase(id);
        message.success('Knowledge base deleted successfully');
      } catch (err) {
        message.error(err instanceof Error ? err.message : 'Failed to delete knowledge base');
        throw err;
      }
    },
    [store]
  );

  const uploadDoc = useCallback(
    async (kbId: number, file: File) => {
      try {
        await store.uploadDocument(kbId, file);
        message.success('Document uploaded successfully');
      } catch (err) {
        message.error(err instanceof Error ? err.message : 'Failed to upload document');
        throw err;
      }
    },
    [store]
  );

  const deleteDoc = useCallback(
    async (docId: number) => {
      try {
        await store.deleteDocument(docId);
        message.success('Document deleted successfully');
      } catch (err) {
        message.error(err instanceof Error ? err.message : 'Failed to delete document');
        throw err;
      }
    },
    [store]
  );

  const navigateToKB = useCallback(
    (id: number) => {
      router.push(`/knowledge-bases/${id}`);
    },
    [router]
  );

  const navigateToKBList = useCallback(() => {
    router.push('/knowledge-bases');
  }, [router]);

  return {
    // State
    knowledgeBases,
    currentKB,
    documents,
    loading,
    error,
    totalPages: store.totalPages,
    currentPage: store.currentPage,

    // Actions
    loadKnowledgeBases,
    loadKnowledgeBase,
    loadDocuments,
    createKB,
    updateKB,
    deleteKB,
    uploadDoc,
    deleteDoc,
    setCurrentKB: store.setCurrentKB,
    clearError: store.clearError,

    // Navigation
    navigateToKB,
    navigateToKBList,
  };
}

export default useKB;
