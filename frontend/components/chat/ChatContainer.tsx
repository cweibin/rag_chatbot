'use client';

import React, { useRef, useEffect } from 'react';
import { Spin, Typography } from 'antd';
import { BookOutlined } from '@ant-design/icons';
import { useMessages, useIsStreaming, useChatError, useSelectedKnowledgeBaseId } from '@/stores';
import { MessageBubble } from './MessageBubble';
import { StreamingMessage } from './StreamingMessage';
import { ChatInput } from './ChatInput';
import { NoMessages } from '@/components/common';
import { cn } from '@/lib/utils';
import { Message } from '@/types';

const { Text } = Typography;

interface ChatContainerProps {
  className?: string;
  onSendMessage: (message: string) => void;
  onStopStreaming?: () => void;
}

export function ChatContainer({
  className,
  onSendMessage,
  onStopStreaming,
}: ChatContainerProps) {
  const messages = useMessages();
  const isStreaming = useIsStreaming();
  const error = useChatError();
  const selectedKnowledgeBaseId = useSelectedKnowledgeBaseId();
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Get the last streaming message
  const lastMessage = messages[messages.length - 1];
  const isLastMessageStreaming =
    lastMessage?.role === 'assistant' && lastMessage?.isStreaming;

  // Filter out streaming message from regular messages
  const displayMessages = isLastMessageStreaming
    ? messages.slice(0, -1)
    : messages;

  const hasMessages = messages.length > 0;

  return (
    <div className={cn('flex flex-col h-full', className)}>
      {/* Knowledge Base Banner */}
      {selectedKnowledgeBaseId && (
        <div className="px-4 py-2 bg-blue-50 border-b border-blue-100 flex items-center gap-2">
          <BookOutlined className="text-blue-500" />
          <Text className="text-sm text-blue-700">
            Using selected knowledge base for answers
          </Text>
        </div>
      )}

      {/* Messages Area */}
      <div
        ref={containerRef}
        className="flex-1 overflow-y-auto px-4 py-6 space-y-4"
      >
        {!hasMessages ? (
          <div className="flex items-center justify-center h-full">
            <NoMessages />
          </div>
        ) : (
          <>
            {/* Regular messages */}
            {displayMessages.map((message: Message) => (
              <MessageBubble key={message.id} message={message} />
            ))}

            {/* Streaming message */}
            {isLastMessageStreaming && lastMessage && (
              <StreamingMessage message={lastMessage} />
            )}

            {/* Loading indicator */}
            {isStreaming && !isLastMessageStreaming && (
              <div className="flex items-center gap-2 text-gray-500 py-2">
                <Spin size="small" />
                <span className="text-sm">Thinking...</span>
              </div>
            )}

            {/* Error display */}
            {error && (
              <div className="bg-red-50 border border-red-200 rounded-lg p-3 text-red-600 text-sm">
                {error}
              </div>
            )}

            {/* Scroll anchor */}
            <div ref={messagesEndRef} />
          </>
        )}
      </div>

      {/* Input Area */}
      <ChatInput
        onSend={onSendMessage}
        onStop={onStopStreaming}
        isStreaming={isStreaming}
        disabled={false}
      />
    </div>
  );
}

export default ChatContainer;
