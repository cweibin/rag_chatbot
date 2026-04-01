'use client';

import React from 'react';
import { Card, Tag, Typography, Space, Dropdown, Button } from 'antd';
import {
  BookOutlined,
  FileTextOutlined,
  MoreOutlined,
  EditOutlined,
  DeleteOutlined,
  GlobalOutlined,
  LockOutlined,
} from '@ant-design/icons';
import { KnowledgeBase } from '@/types';
import { cn } from '@/lib/utils';

const { Text, Paragraph } = Typography;

interface KBCardProps {
  knowledgeBase: KnowledgeBase;
  onClick?: () => void;
  onEdit?: () => void;
  onDelete?: () => void;
  className?: string;
}

export function KBCard({
  knowledgeBase,
  onClick,
  onEdit,
  onDelete,
  className,
}: KBCardProps) {
  const dropdownItems = [
    {
      key: 'edit',
      icon: <EditOutlined />,
      label: 'Edit',
      onClick: () => {
        onEdit?.();
      },
    },
    {
      key: 'delete',
      icon: <DeleteOutlined />,
      label: 'Delete',
      danger: true,
      onClick: () => {
        onDelete?.();
      },
    },
  ];

  return (
    <Card
      hoverable
      onClick={onClick}
      className={cn('group cursor-pointer transition-all', className)}
      styles={{
        body: { padding: '16px' },
      }}
    >
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-3 flex-1 min-w-0">
          <div className="w-10 h-10 rounded-lg bg-primary-50 flex items-center justify-center flex-shrink-0">
            <BookOutlined className="text-primary-500 text-lg" />
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2">
              <Text strong className="text-base truncate">
                {knowledgeBase.name}
              </Text>
              {knowledgeBase.is_public ? (
                <Tag icon={<GlobalOutlined />} color="blue">
                  Public
                </Tag>
              ) : (
                <Tag icon={<LockOutlined />} color="default">
                  Private
                </Tag>
              )}
            </div>
            <Paragraph
              type="secondary"
              className="mb-0 mt-1 text-sm line-clamp-2"
              ellipsis={{ rows: 2 }}
            >
              {knowledgeBase.description || 'No description'}
            </Paragraph>
          </div>
        </div>

        <Dropdown
          menu={{ items: dropdownItems }}
          trigger={['click']}
          placement="bottomRight"
        >
          <Button
            type="text"
            icon={<MoreOutlined />}
            className="opacity-0 group-hover:opacity-100 transition-opacity"
            onClick={(e) => e.stopPropagation()}
          />
        </Dropdown>
      </div>

      <div className="mt-4 pt-4 border-t border-gray-100">
        <Space split={<span className="text-gray-300">|</span>} className="text-sm">
          <span className="text-gray-500">
            <FileTextOutlined className="mr-1" />
            {knowledgeBase.document_count} documents
          </span>
          <span className="text-gray-500">
            {knowledgeBase.chunk_count} chunks
          </span>
        </Space>
      </div>
    </Card>
  );
}

export default KBCard;
