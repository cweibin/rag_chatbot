'use client';

import React, { useState, useRef, KeyboardEvent } from 'react';
import { Input, Button, Tooltip, Space } from 'antd';
import { SendOutlined, StopOutlined, PaperClipOutlined } from '@ant-design/icons';
import { cn } from '@/lib/utils';

const { TextArea } = Input;

interface ChatInputProps {
  className?: string;
  onSend: (message: string) => void;
  onStop?: () => void;
  isStreaming?: boolean;
  disabled?: boolean;
  placeholder?: string;
  maxLength?: number;
}

export function ChatInput({
  className,
  onSend,
  onStop,
  isStreaming = false,
  disabled = false,
  placeholder = 'Type your message...',
  maxLength = 4000,
}: ChatInputProps) {
  const [message, setMessage] = useState('');
  const textAreaRef = useRef<HTMLTextAreaElement>(null);

  const handleSend = () => {
    const trimmedMessage = message.trim();
    if (trimmedMessage && !isStreaming && !disabled) {
      onSend(trimmedMessage);
      setMessage('');
      textAreaRef.current?.focus();
    }
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    // Send on Enter (without Shift)
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setMessage(e.target.value);
  };

  const canSend = message.trim().length > 0 && !isStreaming && !disabled;

  return (
    <div
      className={cn(
        'border-t border-gray-200 bg-white p-4',
        className
      )}
    >
      <div className="max-w-4xl mx-auto">
        <div className="flex items-end gap-2 bg-gray-50 rounded-2xl border border-gray-200 p-2">
          {/* Attachment button (optional) */}
          <Tooltip title="Attach file">
            <Button
              type="text"
              icon={<PaperClipOutlined />}
              disabled={disabled || isStreaming}
              className="text-gray-400 hover:text-gray-600"
            />
          </Tooltip>

          {/* Text input */}
          <TextArea
            ref={textAreaRef}
            value={message}
            onChange={handleChange}
            onKeyDown={handleKeyDown}
            placeholder={placeholder}
            disabled={disabled}
            maxLength={maxLength}
            autoSize={{ minRows: 1, maxRows: 6 }}
            className="flex-1 border-none bg-transparent resize-none focus:shadow-none"
            style={{ boxShadow: 'none' }}
          />

          {/* Character count */}
          {message.length > maxLength * 0.8 && (
            <span className="text-xs text-gray-400">
              {message.length}/{maxLength}
            </span>
          )}

          {/* Action buttons */}
          <Space size="small">
            {isStreaming ? (
              <Tooltip title="Stop generating">
                <Button
                  type="primary"
                  danger
                  icon={<StopOutlined />}
                  onClick={onStop}
                  className="rounded-full"
                />
              </Tooltip>
            ) : (
              <Tooltip title={canSend ? 'Send message' : 'Type a message'}>
                <Button
                  type="primary"
                  icon={<SendOutlined />}
                  onClick={handleSend}
                  disabled={!canSend}
                  className="rounded-full"
                />
              </Tooltip>
            )}
          </Space>
        </div>

        {/* Help text */}
        <p className="text-xs text-gray-400 text-center mt-2">
          Press Enter to send, Shift+Enter for new line
        </p>
      </div>
    </div>
  );
}

// Compact input for inline use
export function CompactChatInput({
  onSend,
  isStreaming,
  disabled,
  className,
}: ChatInputProps) {
  const [message, setMessage] = useState('');

  const handleSend = () => {
    if (message.trim()) {
      onSend(message.trim());
      setMessage('');
    }
  };

  return (
    <div className={cn('flex gap-2', className)}>
      <Input
        value={message}
        onChange={(e) => setMessage(e.target.value)}
        onPressEnter={handleSend}
        placeholder="Type a message..."
        disabled={disabled || isStreaming}
        className="flex-1"
      />
      <Button
        type="primary"
        icon={<SendOutlined />}
        onClick={handleSend}
        loading={isStreaming}
        disabled={!message.trim() || disabled}
      />
    </div>
  );
}

export default ChatInput;
