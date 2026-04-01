import { useCallback, useRef } from 'react';
import { useChatStore, useCreateMessage, useSelectedKnowledgeBaseId } from '@/stores';
import { chatApi } from '@/lib/api';
import { StreamChunk, SourceReference, convertSourceFromAPI, SourceReferenceAPI } from '@/types';
import { createSSEConnection } from '@/lib/sse';
import { generateId } from '@/lib/utils';

interface UseChatOptions {
  onError?: (error: Error) => void;
  onComplete?: () => void;
}

export function useChat(options: UseChatOptions = {}) {
  const {
    currentConversationId,
    setCurrentConversation,
    addMessage,
    updateMessage,
    updateMessageId,
    updateMessageSources,
    setStreaming,
    setError,
    clearMessages,
  } = useChatStore();

  const selectedKnowledgeBaseId = useSelectedKnowledgeBaseId();
  const createMessage = useCreateMessage();
  const abortControllerRef = useRef<AbortController | null>(null);

  const sendMessage = useCallback(
    async (content: string, knowledgeBaseId?: number) => {
      if (!content.trim()) return;

      // Use provided KB ID or the selected one from store
      const kbId = knowledgeBaseId ?? selectedKnowledgeBaseId;

      // Create user message
      const userMessage = createMessage('user', content);

      // Create placeholder for assistant message
      const assistantMessageId = generateId();
      const assistantMessage = {
        id: assistantMessageId,
        conversationId: currentConversationId || '',
        role: 'assistant' as const,
        content: '',
        createdAt: new Date().toISOString(),
        isStreaming: true,
      };
      addMessage(assistantMessage);

      setStreaming(true);
      setError(null);

      // Abort any existing request
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }
      abortControllerRef.current = new AbortController();

      try {
        const response = await chatApi.sendMessage({
          session_id: currentConversationId ? parseInt(currentConversationId, 10) : undefined,
          message: content,
          knowledge_base_id: kbId ?? undefined,
        });

        // Check if response is SSE
        const contentType = response.headers.get('content-type') || '';

        if (contentType.includes('text/event-stream')) {
          // Handle SSE streaming
          await createSSEConnection(response, {
            onMessage: (chunk: StreamChunk) => {
              if (chunk.type === 'content' && chunk.content) {
                updateMessage(assistantMessageId, chunk.content);
              } else if (chunk.type === 'sources' && chunk.sources) {
                // Convert sources from API format and update
                const convertedSources = (chunk.sources as SourceReferenceAPI[]).map(convertSourceFromAPI);
                updateMessageSources(assistantMessageId, convertedSources);
              } else if (chunk.type === 'done') {
                setStreaming(false);
                options.onComplete?.();
              } else if (chunk.type === 'error') {
                setError(chunk.error || 'An error occurred');
                setStreaming(false);
                options.onError?.(new Error(chunk.error || 'Unknown error'));
              }
            },
            onError: (error) => {
              setError(error.message);
              setStreaming(false);
              options.onError?.(error);
            },
            onDone: () => {
              setStreaming(false);
              options.onComplete?.();
            },
          });
        } else {
          // Handle regular JSON response
          const data = await response.json();

          // Update session/conversation ID
          if (data.session_id && !currentConversationId) {
            setCurrentConversation(data.session_id.toString());
          }

          // Update message with the real ID from backend
          if (data.message?.id) {
            updateMessageId(assistantMessageId, data.message.id.toString());
          }

          // Update message content
          updateMessage(assistantMessageId, data.message?.content || data.content || '');

          // Update sources if present
          if (data.sources && Array.isArray(data.sources)) {
            const convertedSources = (data.sources as SourceReferenceAPI[]).map(convertSourceFromAPI);
            updateMessageSources(assistantMessageId, convertedSources);
          }

          setStreaming(false);
          options.onComplete?.();
        }
      } catch (error) {
        const errorMessage = error instanceof Error ? error.message : 'Failed to send message';
        setError(errorMessage);
        setStreaming(false);
        options.onError?.(error instanceof Error ? error : new Error(errorMessage));
      }
    },
    [
      currentConversationId,
      selectedKnowledgeBaseId,
      setCurrentConversation,
      createMessage,
      addMessage,
      updateMessage,
      updateMessageId,
      updateMessageSources,
      setStreaming,
      setError,
      options,
    ]
  );

  const stopStreaming = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
    setStreaming(false);
  }, [setStreaming]);

  const clearChat = useCallback(() => {
    clearMessages();
    setCurrentConversation(null);
    setError(null);
  }, [clearMessages, setCurrentConversation, setError]);

  const startNewConversation = useCallback(() => {
    clearMessages();
    setCurrentConversation(null);
  }, [clearMessages, setCurrentConversation]);

  return {
    sendMessage,
    stopStreaming,
    clearChat,
    startNewConversation,
    currentConversationId,
    selectedKnowledgeBaseId,
  };
}
