'use client';

import React from 'react';
import { useRouter } from 'next/navigation';
import { Layout, Button, Avatar, Dropdown, Space } from 'antd';
import {
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  UserOutlined,
  SettingOutlined,
  LogoutOutlined,
} from '@ant-design/icons';
import { useSidebar, useUIStore, useAuthStore } from '@/stores';
import { cn } from '@/lib/utils';

const { Header: AntHeader } = Layout;

interface HeaderProps {
  className?: string;
  title?: string;
}

export function Header({ className, title = 'RAG Chatbot' }: HeaderProps) {
  const router = useRouter();
  const { isCollapsed, isOpen } = useSidebar();
  const { setSidebarOpen, toggleSidebarCollapse } = useUIStore();
  const user = useAuthStore((state) => state.user);
  const logout = useAuthStore((state) => state.logout);

  const handleLogout = () => {
    logout();
    router.push('/login');
  };

  const userMenuItems = [
    {
      key: 'profile',
      icon: <UserOutlined />,
      label: 'Profile',
      onClick: () => router.push('/profile'),
    },
    {
      key: 'settings',
      icon: <SettingOutlined />,
      label: 'Settings',
      onClick: () => router.push('/settings'),
    },
    {
      type: 'divider' as const,
    },
    {
      key: 'logout',
      icon: <LogoutOutlined />,
      label: 'Logout',
      onClick: handleLogout,
    },
  ];

  return (
    <AntHeader
      className={cn(
        'bg-white border-b border-gray-200 px-4 h-14 flex items-center justify-between',
        className
      )}
    >
      <div className="flex items-center gap-4">
        {/* Mobile menu toggle */}
        <Button
          type="text"
          icon={isCollapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
          onClick={() => setSidebarOpen(!isOpen)}
          className="lg:hidden"
        />

        {/* Desktop sidebar collapse toggle */}
        <Button
          type="text"
          icon={isCollapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
          onClick={() => toggleSidebarCollapse()}
          className="hidden lg:flex"
        />

        {/* Page title */}
        <h1 className="text-lg font-semibold text-gray-900">{title}</h1>
      </div>

      {/* User menu */}
      <div className="flex items-center gap-3">
        <Dropdown
          menu={{ items: userMenuItems }}
          placement="bottomRight"
          trigger={['click']}
        >
          <Space className="cursor-pointer">
            <Avatar
              size="small"
              className="bg-primary-500 cursor-pointer"
              icon={<UserOutlined />}
            >
              {(user?.full_name || user?.username)?.charAt(0).toUpperCase()}
            </Avatar>
            <span className="hidden sm:inline text-sm font-medium">
              {user?.full_name || user?.username}
            </span>
          </Space>
        </Dropdown>
      </div>
    </AntHeader>
  );
}

export default Header;
