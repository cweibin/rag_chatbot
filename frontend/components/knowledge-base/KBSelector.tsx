'use client';

import React, { useEffect, useState } from 'react';
import { Select, Spin, Typography } from 'antd';
import { BookOutlined, GlobalOutlined, LockOutlined } from '@ant-design/icons';
import { useKBStore, useKnowledgeBases, useKBLoading } from '@/stores/kbStore';
import { KnowledgeBase } from '@/types';

const { Text } = Typography;

interface KBSelectorProps {
  value?: number | null;
  onChange?: (kbId: number | null, kb: KnowledgeBase | null) => void;
  placeholder?: string;
  className?: string;
  style?: React.CSSProperties;
  disabled?: boolean;
  allowClear?: boolean;
}

export function KBSelector({
  value,
  onChange,
  placeholder = 'Select a knowledge base',
  className,
  style,
  disabled = false,
  allowClear = true,
}: KBSelectorProps) {
  const [searchText, setSearchText] = useState('');
  const fetchKnowledgeBases = useKBStore((state) => state.fetchKnowledgeBases);
  const knowledgeBases = useKnowledgeBases();
  const loading = useKBLoading();

  useEffect(() => {
    // Load knowledge bases on mount
    if (knowledgeBases.length === 0) {
      fetchKnowledgeBases(1, 100);
    }
  }, [fetchKnowledgeBases, knowledgeBases.length]);

  const handleChange = (kbId: number | null) => {
    const selectedKB = knowledgeBases.find((kb) => kb.id === kbId) || null;
    onChange?.(kbId, selectedKB);
  };

  const filterOption = (input: string, option?: { label: string; value: number }) => {
    const kb = knowledgeBases.find((k) => k.id === option?.value);
    if (!kb) return false;
    const searchLower = input.toLowerCase();
    return (
      kb.name.toLowerCase().includes(searchLower) ||
      (kb.description?.toLowerCase().includes(searchLower) ?? false)
    );
  };

  return (
    <Select
      value={value}
      onChange={handleChange}
      placeholder={placeholder}
      loading={loading}
      disabled={disabled}
      allowClear={allowClear}
      showSearch
      onSearch={setSearchText}
      filterOption={filterOption}
      className={className}
      style={style || { minWidth: 200 }}
      suffixIcon={loading ? <Spin size="small" /> : <BookOutlined />}
      options={knowledgeBases.map((kb) => ({
        value: kb.id,
        label: kb.name,
      }))}
      optionRender={(option) => {
        const kb = knowledgeBases.find((k) => k.id === option.value);
        if (!kb) return option.label;

        return (
          <div className="py-1">
            <div className="flex items-center gap-2">
              <Text strong className="truncate">
                {kb.name}
              </Text>
              {kb.is_public ? (
                <GlobalOutlined className="text-blue-400 text-xs" />
              ) : (
                <LockOutlined className="text-gray-400 text-xs" />
              )}
            </div>
            {kb.description && (
              <Text type="secondary" className="text-xs line-clamp-1">
                {kb.description}
              </Text>
            )}
            <Text type="secondary" className="text-xs">
              {kb.document_count} documents • {kb.chunk_count} chunks
            </Text>
          </div>
        );
      }}
    />
  );
}

export default KBSelector;
