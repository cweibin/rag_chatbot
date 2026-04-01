'use client';

import React, { useState } from 'react';
import { Modal, Form, Input, InputNumber, Switch, Typography } from 'antd';
import { KnowledgeBaseCreate } from '@/types';

const { TextArea } = Input;
const { Text } = Typography;

interface KBCreateModalProps {
  open: boolean;
  onSubmit: (data: KnowledgeBaseCreate) => Promise<void>;
  onCancel: () => void;
  loading?: boolean;
}

export function KBCreateModal({
  open,
  onSubmit,
  onCancel,
  loading,
}: KBCreateModalProps) {
  const [form] = Form.useForm();

  const handleSubmit = async () => {
    try {
      const values = await form.validateFields();
      await onSubmit(values);
      form.resetFields();
    } catch (error) {
      // Form validation error
      console.error('Validation failed:', error);
    }
  };

  const handleCancel = () => {
    form.resetFields();
    onCancel();
  };

  return (
    <Modal
      title="Create Knowledge Base"
      open={open}
      onOk={handleSubmit}
      onCancel={handleCancel}
      confirmLoading={loading}
      okText="Create"
      width={520}
      destroyOnClose
    >
      <Form
        form={form}
        layout="vertical"
        initialValues={{
          chunk_size: 500,
          chunk_overlap: 50,
          is_public: false,
        }}
      >
        <Form.Item
          name="name"
          label="Name"
          rules={[
            { required: true, message: 'Please enter a name' },
            { max: 255, message: 'Name cannot exceed 255 characters' },
          ]}
        >
          <Input placeholder="Enter knowledge base name" />
        </Form.Item>

        <Form.Item name="description" label="Description">
          <TextArea
            placeholder="Enter description (optional)"
            rows={3}
            showCount
            maxLength={1000}
          />
        </Form.Item>

        <Form.Item label="Chunk Settings">
          <div className="flex gap-4">
            <Form.Item
              name="chunk_size"
              label={<Text type="secondary">Chunk Size</Text>}
              tooltip="The size of each text chunk (in tokens)"
              className="mb-0"
            >
              <InputNumber min={100} max={2000} step={100} />
            </Form.Item>
            <Form.Item
              name="chunk_overlap"
              label={<Text type="secondary">Overlap</Text>}
              tooltip="Overlap between consecutive chunks"
              className="mb-0"
            >
              <InputNumber min={0} max={500} step={10} />
            </Form.Item>
          </div>
        </Form.Item>

        <Form.Item
          name="is_public"
          label="Public Access"
          valuePropName="checked"
          tooltip="Allow other users to access this knowledge base"
        >
          <Switch checkedChildren="Public" unCheckedChildren="Private" />
        </Form.Item>
      </Form>
    </Modal>
  );
}

export default KBCreateModal;
