'use client';

import React from 'react';
import { Input as AntInput } from 'antd';
import type { InputProps as AntInputProps, InputRef } from 'antd';
import type { TextAreaProps as AntTextAreaProps } from 'antd/es/input/TextArea';
import { cn } from '@/lib/utils';

interface InputProps extends AntInputProps {
  className?: string;
}

export function Input({ className, ...props }: InputProps) {
  return (
    <AntInput
      className={cn(
        'rounded-lg border-gray-300 focus:border-primary-500 focus:ring-primary-500',
        className
      )}
      {...props}
    />
  );
}

// TextArea component
interface TextAreaProps extends AntTextAreaProps {
  className?: string;
}

export function TextArea({ className, ...props }: TextAreaProps) {
  return (
    <AntInput.TextArea
      className={cn(
        'rounded-lg border-gray-300 focus:border-primary-500 focus:ring-primary-500',
        className
      )}
      {...props}
    />
  );
}

// Search component
export function SearchInput({ className, ...props }: InputProps) {
  return (
    <Input
      placeholder="Search..."
      className={cn('max-w-xs', className)}
      {...props}
    />
  );
}

// Re-export types for consumers
export type { InputRef };

export default Input;
