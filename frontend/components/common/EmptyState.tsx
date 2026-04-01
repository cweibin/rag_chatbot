'use client';

import React from 'react';
import { Button, Empty, Typography, Card, Space } from 'antd';
import {
  MessageOutlined,
  FileTextOutlined,
  SearchOutlined,
  BookOutlined,
  ArrowRightOutlined,
} from '@ant-design/icons';
import { cn } from '@/lib/utils';

const { Text, Title } = Typography;

interface EmptyStateProps {
  className?: string;
  icon?: React.ReactNode;
  title: string;
  description?: string;
  action?: {
    label: string;
    onClick: () => void;
  };
}

export function EmptyState({
  className,
  icon,
  title,
  description,
  action,
}: EmptyStateProps) {
  return (
    <div
      className={cn(
        'flex flex-col items-center justify-center py-12 px-4',
        className
      )}
    >
      <div className="text-gray-400 mb-4">
        {icon || <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} />}
      </div>
      <Title level={5} className="text-gray-700 mb-2">
        {title}
      </Title>
      {description && (
        <Text type="secondary" className="text-center mb-4">
          {description}
        </Text>
      )}
      {action && (
        <Button type="primary" onClick={action.onClick}>
          {action.label}
        </Button>
      )}
    </div>
  );
}

// Pre-configured empty states for common scenarios
export function NoMessages({ onStartChat }: { onStartChat?: () => void }) {
  return (
    <div className="max-w-lg mx-auto text-center">
      <div className="mb-6">
        <MessageOutlined className="text-5xl text-primary-400" />
      </div>
      <Title level={4} className="mb-2">
        Start a Conversation
      </Title>
      <Text type="secondary" className="block mb-6">
        Ask questions about your documents and get AI-powered answers with source citations.
      </Text>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-left">
        <Card size="small" className="border-gray-200">
          <Space direction="vertical" size="small">
            <div className="flex items-center gap-2">
              <BookOutlined className="text-primary-500" />
              <Text strong>Select a Knowledge Base</Text>
            </div>
            <Text type="secondary" className="text-xs">
              Choose a knowledge base from the dropdown above to search your documents.
            </Text>
          </Space>
        </Card>

        <Card size="small" className="border-gray-200">
          <Space direction="vertical" size="small">
            <div className="flex items-center gap-2">
              <MessageOutlined className="text-primary-500" />
              <Text strong>Ask Questions</Text>
            </div>
            <Text type="secondary" className="text-xs">
              Type your question below and get answers with source references.
            </Text>
          </Space>
        </Card>
      </div>

      <div className="mt-6 p-4 bg-gray-50 rounded-lg">
        <Text type="secondary" className="text-sm">
          <strong>Tip:</strong> Select a knowledge base first to get more accurate answers from your documents.
        </Text>
      </div>
    </div>
  );
}

export function NoHistory({ onNewChat }: { onNewChat?: () => void }) {
  return (
    <EmptyState
      icon={<FileTextOutlined className="text-4xl" />}
      title="No conversation history"
      description="Your past conversations will appear here"
      action={
        onNewChat
          ? {
              label: 'Start New Chat',
              onClick: onNewChat,
            }
          : undefined
      }
    />
  );
}

export function NoSearchResults({
  query,
  onClear,
}: {
  query?: string;
  onClear?: () => void;
}) {
  return (
    <EmptyState
      icon={<SearchOutlined className="text-4xl" />}
      title="No results found"
      description={
        query
          ? `No conversations matching "${query}"`
          : 'Try adjusting your search terms'
      }
      action={
        onClear
          ? {
              label: 'Clear Search',
              onClick: onClear,
            }
          : undefined
      }
    />
  );
}

export default EmptyState;
