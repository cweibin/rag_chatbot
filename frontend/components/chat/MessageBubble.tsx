'use client';

import React, { useState, useEffect } from 'react';
import { Avatar, Typography, Tooltip, Button, Dropdown, message as antdMessage } from 'antd';
import {
  UserOutlined,
  RobotOutlined,
  CopyOutlined,
  CheckOutlined,
  MoreOutlined,
  DeleteOutlined,
  LikeOutlined,
  LikeFilled,
  DislikeOutlined,
  DislikeFilled,
} from '@ant-design/icons';
import { Message, FeedbackRating } from '@/types';
import { cn } from '@/lib/utils';
import { copyToClipboard, formatRelativeTime } from '@/lib/utils';
import { SourceList } from './SourceReference';
import { feedbackApi } from '@/lib/api';

const { Paragraph, Text } = Typography;

interface MessageBubbleProps {
  message: Message;
  className?: string;
  showSources?: boolean;
  showFeedback?: boolean;
  onDelete?: (id: string) => void;
}

export function MessageBubble({
  message,
  className,
  showSources = true,
  showFeedback = true,
  onDelete,
}: MessageBubbleProps) {
  const [copied, setCopied] = useState(false);
  const [feedbackRating, setFeedbackRating] = useState<FeedbackRating | null>(null);
  const [isFeedbackLoading, setIsFeedbackLoading] = useState(false);
  const isUser = message.role === 'user';
  const isAssistant = message.role === 'assistant';

  // Extract numeric message ID for feedback API
  const numericMessageId = message.id ? parseInt(message.id, 10) : null;

  // Fetch existing feedback on mount for assistant messages
  useEffect(() => {
    if (isAssistant && numericMessageId && !isNaN(numericMessageId)) {
      feedbackApi.get(numericMessageId)
        .then((feedback) => {
          if (feedback) {
            setFeedbackRating(feedback.rating);
          }
        })
        .catch(() => {
          // Silently ignore errors when fetching initial feedback state
        });
    }
  }, [isAssistant, numericMessageId]);

  const handleCopy = async () => {
    const success = await copyToClipboard(message.content);
    if (success) {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const handleFeedback = async (rating: FeedbackRating) => {
    if (!numericMessageId || isNaN(numericMessageId)) {
      antdMessage.error('Cannot submit feedback: invalid message ID');
      return;
    }

    setIsFeedbackLoading(true);

    try {
      // If clicking the same rating, remove feedback
      if (feedbackRating === rating) {
        await feedbackApi.delete(numericMessageId);
        setFeedbackRating(null);
        antdMessage.success('Feedback removed');
      } else if (feedbackRating) {
        // Update existing feedback
        await feedbackApi.update(numericMessageId, { rating });
        setFeedbackRating(rating);
        antdMessage.success('Feedback updated');
      } else {
        // Create new feedback
        await feedbackApi.create(numericMessageId, { rating });
        setFeedbackRating(rating);
        antdMessage.success('Thank you for your feedback!');
      }
    } catch (error) {
      console.error('Feedback error:', error);
      antdMessage.error('Failed to submit feedback. Please try again.');
    } finally {
      setIsFeedbackLoading(false);
    }
  };

  const menuItems = [
    {
      key: 'copy',
      icon: copied ? <CheckOutlined /> : <CopyOutlined />,
      label: copied ? 'Copied!' : 'Copy',
      onClick: handleCopy,
    },
    ...(onDelete
      ? [
          {
            type: 'divider' as const,
          },
          {
            key: 'delete',
            icon: <DeleteOutlined />,
            label: 'Delete',
            danger: true,
            onClick: () => onDelete(message.id),
          },
        ]
      : []),
  ];

  return (
    <div
      className={cn(
        'flex gap-3 group',
        isUser ? 'flex-row-reverse' : 'flex-row',
        className
      )}
    >
      {/* Avatar */}
      <Avatar
        size={36}
        className={cn(
          'flex-shrink-0',
          isUser ? 'bg-primary-500' : 'bg-gray-200'
        )}
        icon={isUser ? <UserOutlined /> : <RobotOutlined />}
      >
        {isAssistant && !message.content && 'AI'}
      </Avatar>

      {/* Message Content */}
      <div
        className={cn(
          'flex-1 max-w-[80%]',
          isUser ? 'items-end' : 'items-start'
        )}
      >
        {/* Bubble */}
        <div
          className={cn(
            'rounded-2xl px-4 py-2.5 relative',
            isUser
              ? 'bg-primary-500 text-white rounded-tr-sm'
              : 'bg-gray-100 text-gray-900 rounded-tl-sm'
          )}
        >
          <Paragraph
            className={cn(
              'mb-0 whitespace-pre-wrap',
              isUser ? 'text-white' : 'text-gray-900'
            )}
          >
            {message.content}
          </Paragraph>

          {/* Actions */}
          <div
            className={cn(
              'absolute -bottom-6 opacity-0 group-hover:opacity-100 transition-opacity',
              isUser ? 'right-0' : 'left-0'
            )}
          >
            <Dropdown menu={{ items: menuItems }} trigger={['click']}>
              <Button
                type="text"
                size="small"
                icon={<MoreOutlined />}
                className="text-gray-400 hover:text-gray-600"
              />
            </Dropdown>
          </div>
        </div>

        {/* Timestamp */}
        <Text type="secondary" className="text-xs mt-1 block">
          {formatRelativeTime(message.createdAt)}
        </Text>

        {/* Sources - Only for assistant messages */}
        {showSources && isAssistant && message.sources && message.sources.length > 0 && (
          <SourceList sources={message.sources} />
        )}

        {/* Feedback Buttons - Only for assistant messages */}
        {showFeedback && isAssistant && !message.isStreaming && (
          <div className="flex items-center gap-1 mt-2">
            <Tooltip title={feedbackRating === 'positive' ? 'Remove like' : 'Helpful'}>
              <Button
                type="text"
                size="small"
                icon={feedbackRating === 'positive' ? <LikeFilled /> : <LikeOutlined />}
                className={cn(
                  'text-gray-400 hover:text-primary-500 transition-colors',
                  feedbackRating === 'positive' && 'text-primary-500'
                )}
                loading={isFeedbackLoading}
                onClick={() => handleFeedback('positive')}
              />
            </Tooltip>
            <Tooltip title={feedbackRating === 'negative' ? 'Remove dislike' : 'Not helpful'}>
              <Button
                type="text"
                size="small"
                icon={feedbackRating === 'negative' ? <DislikeFilled /> : <DislikeOutlined />}
                className={cn(
                  'text-gray-400 hover:text-red-500 transition-colors',
                  feedbackRating === 'negative' && 'text-red-500'
                )}
                loading={isFeedbackLoading}
                onClick={() => handleFeedback('negative')}
              />
            </Tooltip>
          </div>
        )}
      </div>
    </div>
  );
}

// Compact message bubble for lists
export function CompactMessageBubble({
  message,
  className,
}: {
  message: Message;
  className?: string;
}) {
  const isUser = message.role === 'user';

  return (
    <div
      className={cn(
        'flex items-start gap-2 p-2 rounded-lg hover:bg-gray-50',
        className
      )}
    >
      <Avatar
        size={28}
        className={cn('flex-shrink-0', isUser ? 'bg-primary-500' : 'bg-gray-200')}
        icon={isUser ? <UserOutlined /> : <RobotOutlined />}
      />
      <div className="flex-1 min-w-0">
        <Paragraph className="mb-0 text-sm truncate" ellipsis={{ rows: 2 }}>
          {message.content}
        </Paragraph>
        <Text type="secondary" className="text-xs">
          {formatRelativeTime(message.createdAt)}
        </Text>
      </div>
    </div>
  );
}

export default MessageBubble;
