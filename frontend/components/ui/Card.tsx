'use client';

import React from 'react';
import { Card as AntCard, CardProps as AntCardProps } from 'antd';
import { cn } from '@/lib/utils';

interface CardProps extends AntCardProps {
  className?: string;
}

export function Card({ children, className, ...props }: CardProps) {
  return (
    <AntCard
      className={cn('rounded-lg shadow-sm border-gray-200', className)}
      {...props}
    >
      {children}
    </AntCard>
  );
}

// Card with hover effect
export function HoverCard({ children, className, ...props }: CardProps) {
  return (
    <Card
      className={cn(
        'transition-shadow hover:shadow-md cursor-pointer',
        className
      )}
      {...props}
    >
      {children}
    </Card>
  );
}

// Card sections
export function CardHeader({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={cn('border-b border-gray-200 px-4 py-3', className)}>
      {children}
    </div>
  );
}

export function CardContent({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return <div className={cn('p-4', className)}>{children}</div>;
}

export function CardFooter({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={cn('border-t border-gray-200 px-4 py-3', className)}>
      {children}
    </div>
  );
}

export default Card;
