'use client';

import React, { useEffect, useState } from 'react';
import { useRouter, useParams } from 'next/navigation';
import {
  Typography,
  Button,
  Spin,
  message,
  Card,
  Descriptions,
  Tag,
  Modal,
  Form,
  Input,
  InputNumber,
  Switch,
  Tabs,
} from 'antd';
import {
  ArrowLeftOutlined,
  EditOutlined,
  DeleteOutlined,
  GlobalOutlined,
  LockOutlined,
  BookOutlined,
  FileTextOutlined,
} from '@ant-design/icons';
import { DocumentUpload } from '@/components/knowledge-base';
import {
  useKBStore,
  useCurrentKB,
  useKBDocuments,
  useKBLoading,
  useKBError,
} from '@/stores/kbStore';
import { KnowledgeBaseUpdate } from '@/types';

const { Title, Text, Paragraph } = Typography;
const { TextArea } = Input;

export default function KnowledgeBaseDetailPage() {
  const router = useRouter();
  const params = useParams();
  const kbId = Number(params.id);

  const [editModalOpen, setEditModalOpen] = useState(false);
  const [deleteModalOpen, setDeleteModalOpen] = useState(false);
  const [form] = Form.useForm();

  const {
    fetchKnowledgeBase,
    fetchDocuments,
    updateKnowledgeBase,
    deleteKnowledgeBase,
    uploadDocument,
    deleteDocument,
    clearError,
  } = useKBStore();

  const currentKB = useCurrentKB();
  const documents = useKBDocuments();
  const loading = useKBLoading();
  const error = useKBError();

  useEffect(() => {
    if (kbId) {
      fetchKnowledgeBase(kbId);
      fetchDocuments(kbId);
    }
  }, [kbId, fetchKnowledgeBase, fetchDocuments]);

  useEffect(() => {
    if (error) {
      message.error(error);
      clearError();
    }
  }, [error, clearError]);

  const handleEdit = () => {
    if (currentKB) {
      form.setFieldsValue({
        name: currentKB.name,
        description: currentKB.description,
        chunk_size: currentKB.chunk_size,
        chunk_overlap: currentKB.chunk_overlap,
        is_public: currentKB.is_public,
      });
      setEditModalOpen(true);
    }
  };

  const handleUpdate = async (data: KnowledgeBaseUpdate) => {
    try {
      await updateKnowledgeBase(kbId, data);
      setEditModalOpen(false);
      message.success('Knowledge base updated successfully');
    } catch {
      // Error handled by store
    }
  };

  const handleDelete = async () => {
    try {
      await deleteKnowledgeBase(kbId);
      message.success('Knowledge base deleted successfully');
      router.push('/knowledge-bases');
    } catch {
      // Error handled by store
    }
  };

  const handleUpload = async (file: File) => {
    await uploadDocument(kbId, file);
  };

  const handleDeleteDocument = async (docId: number) => {
    await deleteDocument(docId);
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString();
  };

  if (loading && !currentKB) {
    return (
      <div className="flex items-center justify-center h-[calc(100vh-56px)]">
        <Spin size="large" />
      </div>
    );
  }

  if (!currentKB) {
    return (
      <div className="flex items-center justify-center h-[calc(100vh-56px)]">
        <Text>Knowledge base not found</Text>
      </div>
    );
  }

  return (
    <div className="h-[calc(100vh-56px)] flex flex-col">
      {/* Page Header */}
      <div className="px-6 py-4 border-b border-gray-200 bg-white">
        <div className="flex items-center gap-4">
          <Button
            type="text"
            icon={<ArrowLeftOutlined />}
            onClick={() => router.push('/knowledge-bases')}
          />
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2">
              <Title level={4} className="mb-0 truncate">
                {currentKB.name}
              </Title>
              {currentKB.is_public ? (
                <Tag icon={<GlobalOutlined />} color="blue">
                  Public
                </Tag>
              ) : (
                <Tag icon={<LockOutlined />} color="default">
                  Private
                </Tag>
              )}
            </div>
            <Text type="secondary" className="text-sm">
              {currentKB.description || 'No description'}
            </Text>
          </div>
          <div className="flex gap-2">
            <Button icon={<EditOutlined />} onClick={handleEdit}>
              Edit
            </Button>
            <Button danger icon={<DeleteOutlined />} onClick={() => setDeleteModalOpen(true)}>
              Delete
            </Button>
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-auto p-6">
        <Tabs
          defaultActiveKey="documents"
          items={[
            {
              key: 'documents',
              label: (
                <span>
                  <FileTextOutlined />
                  Documents
                </span>
              ),
              children: (
                <Card>
                  <DocumentUpload
                    knowledgeBaseId={kbId}
                    documents={documents}
                    onUpload={handleUpload}
                    onDelete={handleDeleteDocument}
                    uploading={loading}
                  />
                </Card>
              ),
            },
            {
              key: 'settings',
              label: (
                <span>
                  <BookOutlined />
                  Settings
                </span>
              ),
              children: (
                <Card>
                  <Descriptions column={2} bordered>
                    <Descriptions.Item label="Name">{currentKB.name}</Descriptions.Item>
                    <Descriptions.Item label="Status">
                      <Tag color={currentKB.is_active ? 'green' : 'red'}>
                        {currentKB.is_active ? 'Active' : 'Inactive'}
                      </Tag>
                    </Descriptions.Item>
                    <Descriptions.Item label="Chunk Size">
                      {currentKB.chunk_size} tokens
                    </Descriptions.Item>
                    <Descriptions.Item label="Chunk Overlap">
                      {currentKB.chunk_overlap} tokens
                    </Descriptions.Item>
                    <Descriptions.Item label="Document Count">
                      {currentKB.document_count}
                    </Descriptions.Item>
                    <Descriptions.Item label="Chunk Count">
                      {currentKB.chunk_count}
                    </Descriptions.Item>
                    <Descriptions.Item label="Created At">
                      {formatDate(currentKB.created_at)}
                    </Descriptions.Item>
                    <Descriptions.Item label="Updated At">
                      {formatDate(currentKB.updated_at)}
                    </Descriptions.Item>
                    <Descriptions.Item label="Description" span={2}>
                      {currentKB.description || '-'}
                    </Descriptions.Item>
                  </Descriptions>
                </Card>
              ),
            },
          ]}
        />
      </div>

      {/* Edit Modal */}
      <Modal
        title="Edit Knowledge Base"
        open={editModalOpen}
        onOk={() => form.submit()}
        onCancel={() => setEditModalOpen(false)}
        confirmLoading={loading}
        okText="Save"
      >
        <Form form={form} layout="vertical" onFinish={handleUpdate}>
          <Form.Item
            name="name"
            label="Name"
            rules={[
              { required: true, message: 'Please enter a name' },
              { max: 255, message: 'Name cannot exceed 255 characters' },
            ]}
          >
            <Input />
          </Form.Item>
          <Form.Item name="description" label="Description">
            <TextArea rows={3} showCount maxLength={1000} />
          </Form.Item>
          <Form.Item label="Chunk Settings">
            <div className="flex gap-4">
              <Form.Item name="chunk_size" className="mb-0">
                <InputNumber min={100} max={2000} step={100} />
              </Form.Item>
              <Form.Item name="chunk_overlap" className="mb-0">
                <InputNumber min={0} max={500} step={10} />
              </Form.Item>
            </div>
          </Form.Item>
          <Form.Item name="is_public" label="Public Access" valuePropName="checked">
            <Switch checkedChildren="Public" unCheckedChildren="Private" />
          </Form.Item>
        </Form>
      </Modal>

      {/* Delete Confirmation Modal */}
      <Modal
        title="Delete Knowledge Base"
        open={deleteModalOpen}
        onOk={handleDelete}
        onCancel={() => setDeleteModalOpen(false)}
        okText="Delete"
        okButtonProps={{ danger: true, loading }}
      >
        <Text>
          Are you sure you want to delete &quot;{currentKB.name}&quot;? This action cannot be
          undone and all associated documents will be removed.
        </Text>
      </Modal>
    </div>
  );
}
