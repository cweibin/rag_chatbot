'use client';

import React, { useState } from 'react';
import { Card, Tag, Typography, Tooltip, Button } from 'antd';
import {
  FileTextOutlined,
  InfoCircleOutlined,
  DownOutlined,
  RightOutlined,
} from '@ant-design/icons';
import type { SourceReference as SourceReferenceType } from '@/types';
import { cn } from '@/lib/utils';
import { truncate } from '@/lib/utils';

const { Text, Paragraph } = Typography;

interface SourceReferenceProps {
  source: SourceReferenceType;
  index?: number;
  className?: string;
  compact?: boolean;
}

export function SourceReference({
  source,
  index,
  className,
  compact = false,
}: SourceReferenceProps) {
  // Generate a unique key from chunkId or documentId
  const sourceKey = source.chunkId || `doc-${source.documentId}`;

  // Format relevance score as percentage
  const relevancePercent = Math.round(source.score * 100);

  if (compact) {
    return (
      <Tooltip
        title={
          <div className="max-w-xs">
            <Text strong className="text-white">
              {source.documentName}
            </Text>
            <Text className="text-gray-300 text-xs block">
              Relevance: {relevancePercent}%
            </Text>
            <Paragraph
              className="text-gray-300 text-xs mt-1 mb-0"
              ellipsis={{ rows: 3 }}
            >
              {source.content}
            </Paragraph>
          </div>
        }
      >
        <Tag
          icon={<FileTextOutlined />}
          className="cursor-pointer hover:bg-gray-100 transition-colors"
        >
          {index && `[${index}] `}
          {truncate(source.documentName, 20)}
        </Tag>
      </Tooltip>
    );
  }

  return (
    <Card
      size="small"
      className={cn('max-w-sm', className)}
      title={
        <div className="flex items-center gap-2">
          <FileTextOutlined className="text-primary-500" />
          <Text ellipsis className="flex-1" title={source.documentName}>
            {source.documentName}
          </Text>
        </div>
      }
      extra={
        <div className="flex items-center gap-2">
          <Tooltip title={`Relevance: ${relevancePercent}%`}>
            <div className="flex items-center gap-1">
              <InfoCircleOutlined className="text-gray-400" />
              <Text type="secondary" className="text-xs">
                {relevancePercent}%
              </Text>
            </div>
          </Tooltip>
        </div>
      }
    >
      <Paragraph
        ellipsis={{ rows: 3, expandable: true, symbol: 'more' }}
        className="text-sm text-gray-600 mb-0"
      >
        {source.content}
      </Paragraph>
    </Card>
  );
}

// Expandable source list component
interface SourceListProps {
  sources: SourceReferenceType[];
  className?: string;
  maxVisible?: number;
}

export function SourceList({
  sources,
  className,
  maxVisible = 3,
}: SourceListProps) {
  const [isExpanded, setIsExpanded] = useState(false);

  const visibleSources = isExpanded ? sources : sources.slice(0, maxVisible);
  const hiddenCount = sources.length - maxVisible;
  const hasMore = hiddenCount > 0;

  if (sources.length === 0) {
    return null;
  }

  return (
    <div className={cn('mt-3', className)}>
      {/* Header */}
      <div className="flex items-center gap-2 mb-2">
        <FileTextOutlined className="text-gray-400 text-sm" />
        <Text type="secondary" className="text-xs font-medium">
          Source References ({sources.length})
        </Text>
      </div>

      {/* Source Tags */}
      <div className="flex flex-wrap gap-1.5">
        {visibleSources.map((source, index) => (
          <SourceReference
            key={source.chunkId || `doc-${source.documentId}-${index}`}
            source={source}
            index={index + 1}
            compact
          />
        ))}
      </div>

      {/* Expand/Collapse Button */}
      {hasMore && (
        <Button
          type="link"
          size="small"
          className="p-0 h-auto mt-1 text-xs"
          icon={isExpanded ? <DownOutlined /> : <RightOutlined />}
          onClick={() => setIsExpanded(!isExpanded)}
        >
          {isExpanded ? 'Show less' : `Show ${hiddenCount} more`}
        </Button>
      )}
    </div>
  );
}

export default SourceReference;
