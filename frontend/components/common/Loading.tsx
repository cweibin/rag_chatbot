'use client';

import React from 'react';
import { Spin, Skeleton } from 'antd';
import { cn } from '@/lib/utils';

interface LoadingProps {
  className?: string;
  size?: 'small' | 'default' | 'large';
  tip?: string;
  fullScreen?: boolean;
}

export function Loading({
  className,
  size = 'default',
  tip,
  fullScreen = false,
}: LoadingProps) {
  if (fullScreen) {
    return (
      <div className="fixed inset-0 flex items-center justify-center bg-white/80 z-50">
        <Spin size={size} tip={tip}>
          <div className="w-32 h-32" />
        </Spin>
      </div>
    );
  }

  return (
    <div className={cn('flex items-center justify-center py-8', className)}>
      <Spin size={size} tip={tip}>
        <div className="w-16 h-16" />
      </Spin>
    </div>
  );
}

// Loading skeleton for content
export function LoadingSkeleton({
  className,
  rows = 3,
}: {
  className?: string;
  rows?: number;
}) {
  return (
    <div className={cn('space-y-3 p-4', className)}>
      <Skeleton active paragraph={{ rows }} />
    </div>
  );
}

// Loading skeleton for chat messages
export function MessageSkeleton({ className }: { className?: string }) {
  return (
    <div className={cn('space-y-4', className)}>
      {[1, 2, 3].map((i) => (
        <div
          key={i}
          className={cn(
            'flex gap-3',
            i % 2 === 0 ? 'flex-row-reverse' : 'flex-row'
          )}
        >
          <Skeleton.Avatar active size="small" />
          <div className="flex-1 max-w-[70%]">
            <Skeleton active paragraph={{ rows: 2 }} />
          </div>
        </div>
      ))}
    </div>
  );
}

// Loading overlay for components
export function LoadingOverlay({
  loading,
  children,
  tip,
}: {
  loading: boolean;
  children: React.ReactNode;
  tip?: string;
}) {
  return (
    <Spin spinning={loading} tip={tip}>
      {children}
    </Spin>
  );
}

export default Loading;
