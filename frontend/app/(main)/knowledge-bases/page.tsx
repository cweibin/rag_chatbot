'use client';

import React, { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import {
  Typography,
  Button,
  Empty,
  Spin,
  message,
  Modal,
  Pagination,
  Row,
  Col,
} from 'antd';
import { PlusOutlined, BookOutlined } from '@ant-design/icons';
import { KBCard, KBCreateModal } from '@/components/knowledge-base';
import {
  useKBStore,
  useKnowledgeBases,
  useKBLoading,
  useKBError,
  useCurrentKB,
} from '@/stores/kbStore';
import { KnowledgeBaseCreate, KnowledgeBase } from '@/types';

const { Title, Text } = Typography;

export default function KnowledgeBasesPage() {
  const router = useRouter();
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [deleteModalOpen, setDeleteModalOpen] = useState(false);
  const [kbToDelete, setKBToDelete] = useState<number | null>(null);

  const {
    fetchKnowledgeBases,
    createKnowledgeBase,
    deleteKnowledgeBase,
    setCurrentKB,
    clearError,
  } = useKBStore();

  const knowledgeBases = useKnowledgeBases();
  const loading = useKBLoading();
  const error = useKBError();
  const currentPage = useKBStore((state) => state.currentPage);
  const totalPages = useKBStore((state) => state.totalPages);

  useEffect(() => {
    fetchKnowledgeBases();
  }, [fetchKnowledgeBases]);

  useEffect(() => {
    if (error) {
      message.error(error);
      clearError();
    }
  }, [error, clearError]);

  const handleCreate = async (data: KnowledgeBaseCreate) => {
    try {
      const newKB = await createKnowledgeBase(data);
      setCreateModalOpen(false);
      message.success('Knowledge base created successfully');
      router.push(`/knowledge-bases/${newKB.id}`);
    } catch {
      // Error is handled by store
    }
  };

  const handleCardClick = (kb: KnowledgeBase) => {
    setCurrentKB(kb);
    router.push(`/knowledge-bases/${kb.id}`);
  };

  const handleDeleteClick = (kbId: number) => {
    setKBToDelete(kbId);
    setDeleteModalOpen(true);
  };

  const handleConfirmDelete = async () => {
    if (kbToDelete) {
      try {
        await deleteKnowledgeBase(kbToDelete);
        message.success('Knowledge base deleted successfully');
      } catch {
        // Error is handled by store
      }
    }
    setDeleteModalOpen(false);
    setKBToDelete(null);
  };

  const handlePageChange = (page: number) => {
    fetchKnowledgeBases(page);
  };

  return (
    <div className="h-[calc(100vh-56px)] flex flex-col">
      {/* Page Header */}
      <div className="px-6 py-4 border-b border-gray-200 bg-white">
        <div className="flex items-center justify-between">
          <div>
            <Title level={4} className="mb-0">
              Knowledge Bases
            </Title>
            <Text type="secondary" className="text-sm">
              Manage your document collections for RAG
            </Text>
          </div>
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={() => setCreateModalOpen(true)}
          >
            New Knowledge Base
          </Button>
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-auto p-6">
        {loading && knowledgeBases.length === 0 ? (
          <div className="flex items-center justify-center h-full">
            <Spin size="large" />
          </div>
        ) : knowledgeBases.length === 0 ? (
          <div className="flex items-center justify-center h-full">
            <Empty
              image={<BookOutlined className="text-6xl text-gray-300" />}
              description={
                <div className="text-center">
                  <Text strong>No knowledge bases yet</Text>
                  <br />
                  <Text type="secondary">
                    Create your first knowledge base to start uploading documents
                  </Text>
                </div>
              }
            >
              <Button
                type="primary"
                icon={<PlusOutlined />}
                onClick={() => setCreateModalOpen(true)}
              >
                Create Knowledge Base
              </Button>
            </Empty>
          </div>
        ) : (
          <>
            <Row gutter={[16, 16]}>
              {knowledgeBases.map((kb) => (
                <Col key={kb.id} xs={24} sm={12} lg={8} xl={6}>
                  <KBCard
                    knowledgeBase={kb}
                    onClick={() => handleCardClick(kb)}
                    onDelete={() => handleDeleteClick(kb.id)}
                  />
                </Col>
              ))}
            </Row>

            {totalPages > 1 && (
              <div className="flex justify-center mt-6">
                <Pagination
                  current={currentPage}
                  total={totalPages * 20}
                  pageSize={20}
                  onChange={handlePageChange}
                  showSizeChanger={false}
                />
              </div>
            )}
          </>
        )}
      </div>

      {/* Create Modal */}
      <KBCreateModal
        open={createModalOpen}
        onSubmit={handleCreate}
        onCancel={() => setCreateModalOpen(false)}
        loading={loading}
      />

      {/* Delete Confirmation Modal */}
      <Modal
        title="Delete Knowledge Base"
        open={deleteModalOpen}
        onOk={handleConfirmDelete}
        onCancel={() => {
          setDeleteModalOpen(false);
          setKBToDelete(null);
        }}
        okText="Delete"
        okButtonProps={{ danger: true, loading }}
      >
        <Text>
          Are you sure you want to delete this knowledge base? This action cannot be undone
          and all associated documents will be removed.
        </Text>
      </Modal>
    </div>
  );
}
