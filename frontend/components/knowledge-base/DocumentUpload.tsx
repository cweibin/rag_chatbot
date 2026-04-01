'use client';

import React, { useState } from 'react';
import { Upload, Button, message, Typography, List, Progress, Space } from 'antd';
import {
  UploadOutlined,
  FileOutlined,
  DeleteOutlined,
  CheckCircleOutlined,
  LoadingOutlined,
  ExclamationCircleOutlined,
} from '@ant-design/icons';
import type { UploadFile, UploadProps } from 'antd/es/upload/interface';
import { Document } from '@/types';

const { Text } = Typography;

interface DocumentUploadProps {
  knowledgeBaseId: number;
  documents: Document[];
  onUpload: (file: File) => Promise<void>;
  onDelete: (docId: number) => Promise<void>;
  uploading?: boolean;
}

export function DocumentUpload({
  knowledgeBaseId,
  documents,
  onUpload,
  onDelete,
  uploading,
}: DocumentUploadProps) {
  const [fileList, setFileList] = useState<UploadFile[]>([]);

  const handleUpload: UploadProps['customRequest'] = async (options) => {
    const { file, onSuccess, onError } = options;

    try {
      await onUpload(file as File);
      message.success(`${(file as File).name} uploaded successfully`);
      setFileList([]);
      onSuccess?.('ok');
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : 'Upload failed';
      message.error(errorMessage);
      onError?.(new Error(errorMessage));
    }
  };

  const handleRemove = (file: UploadFile) => {
    setFileList(fileList.filter((f) => f.uid !== file.uid));
  };

  const getStatusIcon = (status: Document['status']) => {
    switch (status) {
      case 'completed':
        return <CheckCircleOutlined className="text-green-500" />;
      case 'processing':
        return <LoadingOutlined className="text-blue-500 spin" />;
      case 'failed':
        return <ExclamationCircleOutlined className="text-red-500" />;
      default:
        return <FileOutlined className="text-gray-400" />;
    }
  };

  const getStatusText = (status: Document['status']) => {
    switch (status) {
      case 'completed':
        return 'Ready';
      case 'processing':
        return 'Processing...';
      case 'failed':
        return 'Failed';
      default:
        return 'Pending';
    }
  };

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  return (
    <div className="space-y-4">
      <Upload
        multiple
        fileList={fileList}
        customRequest={handleUpload}
        onRemove={handleRemove}
        onChange={({ fileList }) => setFileList(fileList)}
        accept=".pdf,.doc,.docx,.txt,.md"
        showUploadList={false}
      >
        <Button icon={<UploadOutlined />} loading={uploading}>
          Upload Documents
        </Button>
      </Upload>

      <Text type="secondary" className="text-sm">
        Supported formats: PDF, Word (.doc, .docx), Text (.txt), Markdown (.md)
      </Text>

      {documents.length > 0 && (
        <List
          className="mt-4"
          header={<Text strong>Documents ({documents.length})</Text>}
          bordered
          dataSource={documents}
          renderItem={(doc) => (
            <List.Item
              actions={[
                <Button
                  key="delete"
                  type="text"
                  danger
                  icon={<DeleteOutlined />}
                  onClick={() => onDelete(doc.id)}
                />,
              ]}
            >
              <List.Item.Meta
                avatar={getStatusIcon(doc.status)}
                title={
                  <Space>
                    <Text>{doc.original_filename}</Text>
                    <Text type="secondary" className="text-xs">
                      ({formatFileSize(doc.file_size)})
                    </Text>
                  </Space>
                }
                description={
                  <div className="flex items-center gap-2">
                    <Text type="secondary" className="text-xs">
                      {getStatusText(doc.status)}
                    </Text>
                    {doc.status === 'completed' && doc.chunk_count > 0 && (
                      <Text type="secondary" className="text-xs">
                        • {doc.chunk_count} chunks
                      </Text>
                    )}
                    {doc.status === 'failed' && doc.error_message && (
                      <Text type="danger" className="text-xs">
                        • {doc.error_message}
                      </Text>
                    )}
                  </div>
                }
              />
            </List.Item>
          )}
        />
      )}
    </div>
  );
}

export default DocumentUpload;
