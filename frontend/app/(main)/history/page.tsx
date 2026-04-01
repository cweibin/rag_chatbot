'use client';

import React, { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { Typography, List, Card, Empty, Input, Button, Tag, Modal, message } from 'antd';
import {
  SearchOutlined,
  DeleteOutlined,
  MessageOutlined,
  ClockCircleOutlined,
} from '@ant-design/icons';
import { useConversations, useChatStore } from '@/stores';
import { formatRelativeTime, truncate } from '@/lib/utils';
import { chatApi } from '@/lib/api';
import { Loading, LoadingSkeleton, NoHistory } from '@/components/common';

const { Title, Text, Paragraph } = Typography;
const { Search } = Input;

interface Conversation {
  id: string;
  title: string;
  createdAt: string;
  updatedAt: string;
  messageCount: number;
  lastMessage?: string;
}

export default function HistoryPage() {
  const router = useRouter();
  const conversations = useConversations();
  const setConversations = useChatStore((state) => state.setConversations);
  const removeConversation = useChatStore((state) => state.removeConversation);
  const setCurrentConversation = useChatStore((state) => state.setCurrentConversation);

  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [deleteModalOpen, setDeleteModalOpen] = useState(false);
  const [conversationToDelete, setConversationToDelete] = useState<string | null>(null);

  // Fetch conversations on mount
  useEffect(() => {
    const fetchConversations = async () => {
      try {
        setLoading(true);
        // const data = await chatApi.getConversations();
        // setConversations(data.conversations);

        // Mock data for development
        const mockConversations: Conversation[] = [
          {
            id: '1',
            title: 'Understanding Machine Learning',
            createdAt: new Date(Date.now() - 86400000).toISOString(),
            updatedAt: new Date(Date.now() - 3600000).toISOString(),
            messageCount: 12,
            lastMessage: 'Thank you for the detailed explanation!',
          },
          {
            id: '2',
            title: 'Project Requirements Discussion',
            createdAt: new Date(Date.now() - 172800000).toISOString(),
            updatedAt: new Date(Date.now() - 86400000).toISOString(),
            messageCount: 8,
            lastMessage: 'Let me review the documents and get back to you.',
          },
        ];
        setConversations(mockConversations);
      } catch (error) {
        console.error('Failed to fetch conversations:', error);
        message.error('Failed to load conversation history');
      } finally {
        setLoading(false);
      }
    };

    fetchConversations();
  }, [setConversations]);

  const filteredConversations = conversations.filter((conv) =>
    conv.title.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const handleSelectConversation = (id: string) => {
    setCurrentConversation(id);
    router.push('/chat');
  };

  const handleDeleteClick = (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setConversationToDelete(id);
    setDeleteModalOpen(true);
  };

  const handleConfirmDelete = async () => {
    if (!conversationToDelete) return;

    try {
      await chatApi.deleteConversation(conversationToDelete);
      removeConversation(conversationToDelete);
      message.success('Conversation deleted');
    } catch (error) {
      message.error('Failed to delete conversation');
    } finally {
      setDeleteModalOpen(false);
      setConversationToDelete(null);
    }
  };

  const handleNewChat = () => {
    setCurrentConversation(null);
    router.push('/chat');
  };

  if (loading) {
    return (
      <div className="p-6">
        <LoadingSkeleton rows={5} />
      </div>
    );
  }

  return (
    <div className="p-6">
      {/* Page Header */}
      <div className="mb-6">
        <Title level={4} className="mb-2">
          Conversation History
        </Title>
        <Text type="secondary">
          View and manage your past conversations
        </Text>
      </div>

      {/* Search */}
      <div className="mb-6 max-w-md">
        <Search
          placeholder="Search conversations..."
          prefix={<SearchOutlined />}
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          allowClear
        />
      </div>

      {/* Conversation List */}
      {filteredConversations.length === 0 ? (
        <NoHistory onNewChat={handleNewChat} />
      ) : (
        <List
          grid={{
            gutter: 16,
            xs: 1,
            sm: 1,
            md: 2,
            lg: 2,
            xl: 3,
            xxl: 4,
          }}
          dataSource={filteredConversations}
          renderItem={(conversation) => (
            <List.Item>
              <Card
                hoverable
                className="h-full"
                onClick={() => handleSelectConversation(conversation.id)}
                actions={[
                  <Button
                    key="delete"
                    type="text"
                    danger
                    icon={<DeleteOutlined />}
                    onClick={(e) => handleDeleteClick(conversation.id, e)}
                  >
                    Delete
                  </Button>,
                ]}
              >
                <Card.Meta
                  avatar={
                    <Tag icon={<MessageOutlined />} color="blue">
                      {conversation.messageCount}
                    </Tag>
                  }
                  title={truncate(conversation.title, 40)}
                  description={
                    <div className="space-y-2">
                      <Paragraph
                        ellipsis={{ rows: 2 }}
                        className="text-gray-600 text-sm mb-0"
                      >
                        {conversation.lastMessage || 'No messages'}
                      </Paragraph>
                      <Text type="secondary" className="text-xs">
                        <ClockCircleOutlined className="mr-1" />
                        {formatRelativeTime(conversation.updatedAt)}
                      </Text>
                    </div>
                  }
                />
              </Card>
            </List.Item>
          )}
        />
      )}

      {/* Delete Confirmation Modal */}
      <Modal
        title="Delete Conversation"
        open={deleteModalOpen}
        onOk={handleConfirmDelete}
        onCancel={() => setDeleteModalOpen(false)}
        okText="Delete"
        okButtonProps={{ danger: true }}
      >
        <Text>Are you sure you want to delete this conversation? This action cannot be undone.</Text>
      </Modal>
    </div>
  );
}
