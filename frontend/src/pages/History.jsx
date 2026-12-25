import React, { useState, useEffect, useCallback } from 'react';
import { Table, Tag, Card, Row, Col, Statistic, Button, Modal, message, Select, Alert, Typography } from 'antd';
import { DeleteOutlined, EyeOutlined, ClearOutlined } from '@ant-design/icons';
import { historyAPI } from '../services/api';
import dayjs from 'dayjs';

const { Option } = Select;

const STATUS_MAP = {
  completed: { color: 'success', label: '已完成' },
  failed: { color: 'error', label: '失败' },
  queued: { color: 'processing', label: '排队中' },
  in_progress: { color: 'processing', label: '生成中' },
  processing: { color: 'processing', label: '处理中' },
  pending: { color: 'default', label: '等待中' },
};

const parseInputImages = (record) => {
  if (!record || record.type !== 'image' || !record.input_images) return [];
  try {
    const urls = JSON.parse(record.input_images);
    return Array.isArray(urls) ? urls : [];
  } catch {
    return [];
  }
};

const History = () => {
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(false);
  const [statistics, setStatistics] = useState(null);
  const [pagination, setPagination] = useState({ current: 1, pageSize: 20, total: 0 });
  const [filters, setFilters] = useState({ type: null, status: null });
  const [detailModalVisible, setDetailModalVisible] = useState(false);
  const [currentRecord, setCurrentRecord] = useState(null);
  const [selectedRowKeys, setSelectedRowKeys] = useState([]);

  const fetchRecords = useCallback(async (page = 1, pageSize = 20, currentFilters = filters) => {
    setLoading(true);
    try {
      const response = await historyAPI.getList({
        page,
        page_size: pageSize,
        type: currentFilters.type,
        status: currentFilters.status,
      });
      setRecords(response.items);
      setPagination({ current: page, pageSize, total: response.total });
    } catch {
      message.error('获取记录失败');
    } finally {
      setLoading(false);
    }
  }, []);

  const fetchStatistics = useCallback(async () => {
    try {
      const response = await historyAPI.getStatistics();
      setStatistics(response);
    } catch {
      console.error('获取统计信息失败');
    }
  }, []);

  useEffect(() => {
    fetchRecords(1, pagination.pageSize, filters);
    fetchStatistics();
  }, [filters, fetchRecords, fetchStatistics, pagination.pageSize]);

  const handleDelete = (taskId) => {
    Modal.confirm({
      title: '确认删除',
      content: '确定要删除这条记录吗？',
      onOk: async () => {
        try {
          await historyAPI.delete(taskId);
          message.success('删除成功');
          fetchRecords(pagination.current, pagination.pageSize, filters);
          fetchStatistics();
        } catch {
          message.error('删除失败');
        }
      },
    });
  };

  const handleBatchDelete = () => {
    if (selectedRowKeys.length === 0) {
      message.warning('请选择要删除的记录');
      return;
    }
    Modal.confirm({
      title: '确认批量删除',
      content: `确定要删除选中的 ${selectedRowKeys.length} 条记录吗？`,
      onOk: async () => {
        try {
          await historyAPI.batchDelete(selectedRowKeys);
          message.success(`已删除 ${selectedRowKeys.length} 条记录`);
          setSelectedRowKeys([]);
          fetchRecords(pagination.current, pagination.pageSize, filters);
          fetchStatistics();
        } catch {
          message.error('批量删除失败');
        }
      },
    });
  };

  const handleClearFailed = () => {
    const count = statistics?.failed_count ?? 0;
    if (count === 0) {
      message.info('当前没有失败记录');
      return;
    }
    Modal.confirm({
      title: '确认清除失败记录',
      content: `确定要清除全部 ${count} 条失败记录吗？此操作不可恢复。`,
      okText: '清除',
      okType: 'danger',
      cancelText: '取消',
      onOk: async () => {
        try {
          const res = await historyAPI.clearFailed();
          message.success(res.message);
          setSelectedRowKeys([]);
          fetchRecords(1, pagination.pageSize, filters);
          fetchStatistics();
        } catch {
          message.error('清除失败记录失败');
        }
      },
    });
  };

  const handleViewDetail = async (record) => {
    try {
      const detail = await historyAPI.getDetail(record.task_id);
      setCurrentRecord(detail);
    } catch {
      setCurrentRecord(record);
    }
    setDetailModalVisible(true);
  };

  const columns = [
    { title: '任务ID', dataIndex: 'task_id', key: 'task_id', ellipsis: true, width: 150 },
    {
      title: '类型', dataIndex: 'type', key: 'type', width: 80,
      render: (type) => <Tag color={type === 'image' ? 'blue' : 'green'}>{type === 'image' ? '图片' : '视频'}</Tag>,
    },
    { title: '模型', dataIndex: 'model', key: 'model', width: 150 },
    { title: '提示词', dataIndex: 'prompt', key: 'prompt', ellipsis: true },
    {
      title: '状态', dataIndex: 'status', key: 'status', width: 100,
      render: (status) => {
        const info = STATUS_MAP[status] || { color: 'default', label: status };
        return <Tag color={info.color}>{info.label}</Tag>;
      },
    },
    {
      title: '创建时间', dataIndex: 'created_at', key: 'created_at', width: 160,
      render: (date) => date ? dayjs(date).format('YYYY-MM-DD HH:mm:ss') : '-',
    },
    {
      title: '操作', key: 'action', width: 120,
      render: (_, record) => (
        <div>
          <Button type="link" icon={<EyeOutlined />} onClick={() => handleViewDetail(record)} style={{ padding: 0, marginRight: 8 }} />
          <Button type="link" icon={<DeleteOutlined />} onClick={() => handleDelete(record.task_id)} style={{ padding: 0, color: '#ff4d4f' }} />
        </div>
      ),
    },
  ];

  return (
    <div className="history-container">
      <Alert
        type="info"
        showIcon
        style={{ marginBottom: 16 }}
        message="历史记录仅保留最近 30 天，超过的记录会自动清理。"
      />
      {statistics && (
        <Card className="statistics-card">
          <Row gutter={16}>
            <Col xs={12} sm={8}><Statistic title="总记录数" value={statistics.total_count} /></Col>
            <Col xs={12} sm={8}><Statistic title="图片生成" value={statistics.image_count} /></Col>
            <Col xs={12} sm={8}><Statistic title="视频生成" value={statistics.video_count} /></Col>
          </Row>
          <Row gutter={16} style={{ marginTop: 16 }}>
            <Col xs={12} sm={8}><Statistic title="成功" value={statistics.completed_count ?? 0} /></Col>
            <Col xs={12} sm={8}><Statistic title="失败" value={statistics.failed_count ?? 0} /></Col>
            <Col xs={12} sm={8}>
              <Statistic
                title="平均生成耗时"
                value={statistics.avg_processing_time ?? '-'}
                suffix={statistics.avg_processing_time != null ? '秒' : ''}
              />
            </Col>
          </Row>
        </Card>
      )}

      <Card>
        <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8 }}>
          <div>
            <Select
              placeholder="筛选类型"
              style={{ width: 120, marginRight: 16 }}
              allowClear
              onChange={(value) => setFilters((prev) => ({ ...prev, type: value }))}
            >
              <Option value="image">图片</Option>
              <Option value="video">视频</Option>
            </Select>
            <Select
              placeholder="筛选状态"
              style={{ width: 120 }}
              allowClear
              onChange={(value) => setFilters((prev) => ({ ...prev, status: value }))}
            >
              <Option value="queued">排队中</Option>
              <Option value="in_progress">生成中</Option>
              <Option value="completed">已完成</Option>
              <Option value="failed">失败</Option>
            </Select>
          </div>
          <div>
            {selectedRowKeys.length > 0 && (
              <Button type="primary" danger icon={<DeleteOutlined />} onClick={handleBatchDelete} style={{ marginRight: 16 }}>
                删除选中 ({selectedRowKeys.length})
              </Button>
            )}
            <Button danger icon={<ClearOutlined />} onClick={handleClearFailed} style={{ marginRight: 16 }}>
              清除失败{statistics?.failed_count ? ` (${statistics.failed_count})` : ''}
            </Button>
            <Button onClick={() => fetchRecords(pagination.current, pagination.pageSize, filters)}>刷新</Button>
          </div>
        </div>

        <Table
          rowSelection={{ selectedRowKeys, onChange: setSelectedRowKeys }}
          columns={columns}
          dataSource={records}
          loading={loading}
          rowKey="task_id"
          scroll={{ x: 900 }}
          pagination={{
            ...pagination,
            showSizeChanger: true,
            showQuickJumper: true,
            showTotal: (total) => `共 ${total} 条记录`,
            onChange: (page, pageSize) => fetchRecords(page, pageSize, filters),
          }}
        />
      </Card>

      <Modal title="记录详情" open={detailModalVisible} onCancel={() => setDetailModalVisible(false)} footer={null} width={800}>
        {currentRecord && (
          <div>
            <p><strong>任务ID:</strong> {currentRecord.task_id}</p>
            <p><strong>类型:</strong> {currentRecord.type === 'image' ? '图片' : '视频'}</p>
            <p><strong>模型:</strong> {currentRecord.model}</p>
            <p><strong>提示词:</strong> {currentRecord.prompt}</p>
            <p><strong>状态:</strong> {STATUS_MAP[currentRecord.status]?.label || currentRecord.status}</p>
            {currentRecord.type === 'image' && currentRecord.image_size && (
              <p><strong>尺寸:</strong> {currentRecord.image_size}</p>
            )}
            {currentRecord.type === 'video' && (
              <>
                <p><strong>时长:</strong> {currentRecord.video_duration?.toFixed(1)}秒</p>
                <p><strong>画幅:</strong> {currentRecord.video_resolution}</p>
              </>
            )}
            {parseInputImages(currentRecord).length > 0 && (
              <div style={{ marginTop: 8 }}>
                <strong>参考图片:</strong>
                <div style={{ display: 'flex', gap: 8, marginTop: 8, flexWrap: 'wrap' }}>
                  {parseInputImages(currentRecord).map((url, index) => (
                    <img
                      key={index}
                      src={url}
                      alt={`参考图${index + 1}`}
                      style={{ maxWidth: 120, maxHeight: 120, borderRadius: 4 }}
                    />
                  ))}
                </div>
              </div>
            )}
            <p><strong>处理时间:</strong> {
              currentRecord.processing_time
                ? `${currentRecord.processing_time.toFixed(2)}秒`
                : (currentRecord.created_at && currentRecord.completed_at
                    ? `${((new Date(currentRecord.completed_at) - new Date(currentRecord.created_at)) / 1000).toFixed(1)}秒`
                    : '-')
            }</p>
            <p><strong>创建时间:</strong> {dayjs(currentRecord.created_at).format('YYYY-MM-DD HH:mm:ss')}</p>
            {currentRecord.completed_at && (
              <p><strong>完成时间:</strong> {dayjs(currentRecord.completed_at).format('YYYY-MM-DD HH:mm:ss')}</p>
            )}
            {currentRecord.result_url && (
              <div style={{ marginTop: 16 }}>
                <strong>结果:</strong>
                {currentRecord.type === 'image' ? (
                  <img src={currentRecord.result_url} alt="生成的图片" style={{ maxWidth: '100%', marginTop: 8, borderRadius: 4 }} />
                ) : (
                  <video
                    key={currentRecord.task_id}
                    controls
                    className="result-video"
                    style={{ maxWidth: '100%', marginTop: 8 }}
                  >
                    <source src={currentRecord.result_url} type="video/mp4" />
                  </video>
                )}
                <Typography.Text
                  copyable={{ text: currentRecord.result_url }}
                  style={{ display: 'block', marginTop: 8, fontFamily: 'var(--font-mono)', fontSize: 12, wordBreak: 'break-all', color: 'var(--ink)' }}
                >
                  {currentRecord.result_url}
                </Typography.Text>
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
};

export default History;
