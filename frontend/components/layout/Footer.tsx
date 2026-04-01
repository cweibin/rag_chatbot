'use client';

import React from 'react';
import { Layout, Typography } from 'antd';
import { cn } from '@/lib/utils';

const { Footer: AntFooter } = Layout;
const { Text, Link } = Typography;

interface FooterProps {
  className?: string;
}

export function Footer({ className }: FooterProps) {
  const currentYear = new Date().getFullYear();

  return (
    <AntFooter
      className={cn(
        'bg-white border-t border-gray-200 py-4 px-6 text-center',
        className
      )}
    >
      <div className="flex flex-col sm:flex-row items-center justify-center gap-2">
        <Text type="secondary" className="text-sm">
          &copy; {currentYear} RAG Chatbot. All rights reserved.
        </Text>
        <div className="hidden sm:block text-gray-300">|</div>
        <div className="flex items-center gap-4">
          <Link href="/privacy" className="text-sm text-gray-500 hover:text-primary-500">
            Privacy Policy
          </Link>
          <Link href="/terms" className="text-sm text-gray-500 hover:text-primary-500">
            Terms of Service
          </Link>
          <Link href="/help" className="text-sm text-gray-500 hover:text-primary-500">
            Help
          </Link>
        </div>
      </div>
    </AntFooter>
  );
}

export default Footer;
