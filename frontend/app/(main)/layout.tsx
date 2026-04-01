'use client';

import React from 'react';
import { Layout } from 'antd';
import { Sidebar, Header } from '@/components/layout';
import { ErrorBoundary } from '@/components/common';
import { useRequireAuth } from '@/hooks';

const { Content } = Layout;

export default function MainLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  // Require authentication
  useRequireAuth('/login');

  return (
    <ErrorBoundary>
      <Layout className="min-h-screen">
        <Sidebar />
        <Layout>
          <Header />
          <Content className="bg-background-secondary">
            {children}
          </Content>
        </Layout>
      </Layout>
    </ErrorBoundary>
  );
}
