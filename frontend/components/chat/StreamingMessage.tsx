'use client';

import React from 'react';
import { Avatar, Typography, Skeleton } from 'antd';
import { RobotOutlined } from '@ant-design/icons';
import { Message } from '@/types';
import { cn } from '@/lib/utils';

const { Paragraph } = Typography;

interface StreamingMessageProps {
  message: Message;
  className?: string;
}

export function StreamingMessage({ message, className }: StreamingMessageProps) {
  return (
    <div className={cn('flex gap-3', className)}>
      {/* Avatar */}
      <Avatar
        size={36}
        className="bg-gray-200 flex-shrink-0"
        icon={<RobotOutlined />}
      />

      {/* Content */}
      <div className="flex-1">
        <div className="bg-gray-100 rounded-2xl rounded-tl-sm px-4 py-2.5">
          {message.content ? (
            <Paragraph className="mb-0 whitespace-pre-wrap text-gray-900">
              {message.content}
              <StreamingCursor />
            </Paragraph>
          ) : (
            <div className="space-y-2">
              <Skeleton active paragraph={{ rows: 2 }} className="mb-0" />
            </div>
          )}
        </div>

        {/* Streaming indicator */}
        <div className="flex items-center gap-2 mt-1 text-xs text-gray-400">
          <span className="inline-flex items-center">
            <span className="animate-pulse mr-1">Generating</span>
            <span className="inline-flex">
              <span className="animate-bounce delay-0">.</span>
              <span className="animate-bounce delay-100">.</span>
              <span className="animate-bounce delay-200">.</span>
            </span>
          </span>
        </div>
      </div>
    </div>
  );
}

// Animated cursor component
function StreamingCursor() {
  return (
    <span className="inline-block w-2 h-4 bg-primary-500 ml-0.5 animate-pulse" />
  );
}

// Typing dots animation
export function TypingDots({ className }: { className?: string }) {
  return (
    <span className={cn('inline-flex items-center gap-1', className)}>
      <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce" />
      <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce delay-100" />
      <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce delay-200" />
    </span>
  );
}

// Loading skeleton for streaming
export function StreamingSkeleton({ className }: { className?: string }) {
  return (
    <div className={cn('flex gap-3', className)}>
      <Avatar
        size={36}
        className="bg-gray-200 flex-shrink-0"
        icon={<RobotOutlined />}
      />

      <div className="flex-1 bg-gray-100 rounded-2xl rounded-tl-sm px-4 py-3">
        <div className="space-y-2">
          <Skeleton active paragraph={{ rows: 2 }} className="mb-0" />
        </div>
      </div>
    </div>
  );
}

export default StreamingMessage;
