import { useState, useCallback, useRef, useEffect } from 'react';
import { StreamChunk } from '@/types';
import { createSSEConnection } from '@/lib/sse';

interface UseStreamingOptions {
  onChunk?: (chunk: StreamChunk) => void;
  onComplete?: (fullContent: string) => void;
  onError?: (error: Error) => void;
}

interface UseStreamingReturn {
  content: string;
  isStreaming: boolean;
  error: Error | null;
  startStreaming: (url: string, body?: unknown) => Promise<void>;
  stopStreaming: () => void;
  reset: () => void;
}

export function useStreaming(options: UseStreamingOptions = {}): UseStreamingReturn {
  const [content, setContent] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const abortControllerRef = useRef<AbortController | null>(null);
  const contentRef = useRef('');

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }
    };
  }, []);

  const startStreaming = useCallback(
    async (url: string, body?: unknown) => {
      // Reset state
      setContent('');
      contentRef.current = '';
      setError(null);
      setIsStreaming(true);

      // Cancel any existing stream
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }
      abortControllerRef.current = new AbortController();

      try {
        const response = await fetch(url, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Accept: 'text/event-stream',
          },
          body: body ? JSON.stringify(body) : undefined,
          signal: abortControllerRef.current.signal,
          credentials: 'include',
        });

        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }

        await createSSEConnection(response, {
          onMessage: (chunk: StreamChunk) => {
            if (chunk.type === 'content' && chunk.content) {
              contentRef.current += chunk.content;
              setContent(contentRef.current);
              options.onChunk?.(chunk);
            } else if (chunk.type === 'done') {
              setIsStreaming(false);
              options.onComplete?.(contentRef.current);
            } else if (chunk.type === 'error') {
              throw new Error(chunk.error || 'Streaming error');
            }
          },
          onError: (err) => {
            setError(err);
            setIsStreaming(false);
            options.onError?.(err);
          },
          onDone: () => {
            setIsStreaming(false);
            options.onComplete?.(contentRef.current);
          },
        });
      } catch (err) {
        const error = err instanceof Error ? err : new Error('Unknown streaming error');
        if (error.name !== 'AbortError') {
          setError(error);
          options.onError?.(error);
        }
        setIsStreaming(false);
      }
    },
    [options]
  );

  const stopStreaming = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
    setIsStreaming(false);
  }, []);

  const reset = useCallback(() => {
    setContent('');
    contentRef.current = '';
    setError(null);
    setIsStreaming(false);
  }, []);

  return {
    content,
    isStreaming,
    error,
    startStreaming,
    stopStreaming,
    reset,
  };
}

// Hook for typing animation effect
export function useTypewriter(text: string, speed: number = 50) {
  const [displayedText, setDisplayedText] = useState('');
  const [isTyping, setIsTyping] = useState(false);

  useEffect(() => {
    if (!text) {
      setDisplayedText('');
      return;
    }

    setIsTyping(true);
    let index = 0;

    const timer = setInterval(() => {
      if (index < text.length) {
        setDisplayedText(text.slice(0, index + 1));
        index++;
      } else {
        setIsTyping(false);
        clearInterval(timer);
      }
    }, speed);

    return () => {
      clearInterval(timer);
      setIsTyping(false);
    };
  }, [text, speed]);

  return { displayedText, isTyping };
}
