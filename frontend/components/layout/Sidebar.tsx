'use client';

import React from 'react';
import { useRouter, usePathname } from 'next/navigation';
import { Layout, Menu, Button, Tooltip } from 'antd';
import {
  MessageOutlined,
  HistoryOutlined,
  PlusOutlined,
  SettingOutlined,
  LogoutOutlined,
  BookOutlined,
} from '@ant-design/icons';
import { useSidebarCollapsed, useAuthStore } from '@/stores';
import { cn } from '@/lib/utils';

const { Sider } = Layout;

const menuItems = [
  {
    key: '/chat',
    icon: <MessageOutlined />,
    label: 'New Chat',
  },
  {
    key: '/knowledge-bases',
    icon: <BookOutlined />,
    label: 'Knowledge Bases',
  },
  {
    key: '/history',
    icon: <HistoryOutlined />,
    label: 'History',
  },
];

interface SidebarProps {
  className?: string;
}

export function Sidebar({ className }: SidebarProps) {
  const router = useRouter();
  const pathname = usePathname();
  const isCollapsed = useSidebarCollapsed();
  const user = useAuthStore((state) => state.user);
  const logout = useAuthStore((state) => state.logout);

  const handleMenuClick = ({ key }: { key: string }) => {
    router.push(key);
  };

  const handleNewChat = () => {
    router.push('/chat');
  };

  const handleLogout = () => {
    logout();
    router.push('/login');
  };

  return (
    <Sider
      collapsible
      collapsed={isCollapsed}
      trigger={null}
      width={240}
      collapsedWidth={64}
      className={cn(
        'bg-white border-r border-gray-200 min-h-screen',
        className
      )}
    >
      <div className="flex flex-col h-full">
        {/* Logo / Brand */}
        <div className="flex items-center justify-center h-16 border-b border-gray-200">
          {isCollapsed ? (
            <span className="text-xl font-bold text-primary-500">R</span>
          ) : (
            <span className="text-xl font-bold text-primary-500">RAG Chat</span>
          )}
        </div>

        {/* New Chat Button */}
        <div className="p-3">
          <Tooltip title={isCollapsed ? 'New Chat' : ''} placement="right">
            <Button
              type="primary"
              icon={<PlusOutlined />}
              block
              onClick={handleNewChat}
              className="flex items-center justify-center"
            >
              {!isCollapsed && 'New Chat'}
            </Button>
          </Tooltip>
        </div>

        {/* Navigation Menu */}
        <Menu
          mode="inline"
          selectedKeys={[pathname]}
          items={menuItems}
          onClick={handleMenuClick}
          className="border-none flex-1"
          inlineCollapsed={isCollapsed}
        />

        {/* User Section */}
        <div className="border-t border-gray-200 p-3">
          {user && !isCollapsed && (
            <div className="flex items-center gap-2 mb-3 px-2">
              <div className="w-8 h-8 rounded-full bg-primary-100 flex items-center justify-center">
                <span className="text-sm font-medium text-primary-600">
                  {(user.full_name || user.username)?.charAt(0).toUpperCase() || 'U'}
                </span>
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium truncate">{user.full_name || user.username}</p>
                <p className="text-xs text-gray-500 truncate">{user.email}</p>
              </div>
            </div>
          )}

          <Menu
            mode="inline"
            inlineCollapsed={isCollapsed}
            items={[
              {
                key: 'settings',
                icon: <SettingOutlined />,
                label: 'Settings',
              },
              {
                key: 'logout',
                icon: <LogoutOutlined />,
                label: 'Logout',
                onClick: handleLogout,
              },
            ]}
            className="border-none"
          />
        </div>
      </div>
    </Sider>
  );
}

export default Sidebar;
