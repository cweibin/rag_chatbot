'use client';

import React from 'react';
import { Layout, Typography } from 'antd';
import { useGuestOnly } from '@/hooks';

const { Content } = Layout;
const { Title, Text } = Typography;

export default function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  // Redirect authenticated users to chat
  useGuestOnly('/chat');

  return (
    <Layout className="min-h-screen bg-gradient-to-br from-blue-50 to-white">
      <Content className="flex flex-col items-center justify-center p-4">
        {/* Logo / Brand */}
        <div className="mb-8 text-center">
          <Title level={2} className="text-primary-600 mb-2">
            RAG Chatbot
          </Title>
          <Text type="secondary">
            Intelligent conversations powered by AI
          </Text>
        </div>

        {/* Auth Form Container */}
        <div className="w-full max-w-md">
          {children}
        </div>

        {/* Footer */}
        <div className="mt-8 text-center">
          <Text type="secondary" className="text-sm">
            &copy; {new Date().getFullYear()} RAG Chatbot. All rights reserved.
          </Text>
        </div>
      </Content>
    </Layout>
  );
}
