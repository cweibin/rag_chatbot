'use client';

import React, { useState } from 'react';
import { Typography, Button, Space, Tooltip } from 'antd';
import { PlusOutlined, BookOutlined } from '@ant-design/icons';
import { ChatContainer } from '@/components/chat';
import { KBSelector } from '@/components/knowledge-base';
import { useChat } from '@/hooks';
import { useChatStore, useSelectedKnowledgeBaseId } from '@/stores';
import { KnowledgeBase } from '@/types';

const { Title, Text } = Typography;

export default function ChatPage() {
  const { sendMessage, stopStreaming, startNewConversation, selectedKnowledgeBaseId } = useChat();
  const setSelectedKnowledgeBase = useChatStore((state) => state.setSelectedKnowledgeBase);

  const handleSendMessage = (message: string) => {
    sendMessage(message);
  };

  const handleStopStreaming = () => {
    stopStreaming();
  };

  const handleNewChat = () => {
    startNewConversation();
  };

  const handleKBChange = (kbId: number | null, kb: KnowledgeBase | null) => {
    setSelectedKnowledgeBase(kbId);
  };

  return (
    <div className="h-[calc(100vh-56px)] flex flex-col">
      {/* Page Header */}
      <div className="px-6 py-4 border-b border-gray-200 bg-white">
        <div className="flex items-center justify-between">
          <div>
            <Title level={4} className="mb-0">
              Chat
            </Title>
            <Text type="secondary" className="text-sm">
              Ask questions and get answers powered by your documents
            </Text>
          </div>
          <Space>
            <KBSelector
              value={selectedKnowledgeBaseId}
              onChange={handleKBChange}
              placeholder="Select knowledge base"
              style={{ minWidth: 220 }}
            />
            <Tooltip title="New Chat">
              <Button
                icon={<PlusOutlined />}
                onClick={handleNewChat}
              >
                New Chat
              </Button>
            </Tooltip>
          </Space>
        </div>
      </div>

      {/* Chat Container */}
      <ChatContainer
        onSendMessage={handleSendMessage}
        onStopStreaming={handleStopStreaming}
        className="flex-1"
      />
    </div>
  );
}
