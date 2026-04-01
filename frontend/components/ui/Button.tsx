'use client';

import React from 'react';
import { Button as AntButton, ButtonProps as AntButtonProps } from 'antd';
import { cn } from '@/lib/utils';

interface ButtonProps extends AntButtonProps {
  className?: string;
}

export function Button({
  children,
  className,
  type = 'primary',
  ...props
}: ButtonProps) {
  return (
    <AntButton
      type={type}
      className={cn('rounded-lg font-medium transition-all', className)}
      {...props}
    >
      {children}
    </AntButton>
  );
}

// Button variants for specific use cases
export function PrimaryButton(props: ButtonProps) {
  return <Button type="primary" {...props} />;
}

export function SecondaryButton(props: ButtonProps) {
  return <Button type="default" {...props} />;
}

export function GhostButton(props: ButtonProps) {
  return <Button type="text" {...props} />;
}

export function DangerButton(props: ButtonProps) {
  return <Button type="primary" danger {...props} />;
}

export default Button;
