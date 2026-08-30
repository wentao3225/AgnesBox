import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:9000';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 300000, // 5分钟超时，因为图片和视频生成可能需要时间
  headers: {
    'Content-Type': 'application/json',
  },
});

// 图片生成API
export const imageAPI = {
  generate: async (data) => {
    const response = await api.post('/api/image/generate', data);
    return response.data;
  },
};

// 视频生成API
export const videoAPI = {
  generate: async (data) => {
    const response = await api.post('/api/video/generate', data);
    return response.data;
  },
  getStatus: async (taskId) => {
    const response = await api.get(`/api/video/status/${taskId}`);
    return response.data;
  },
};

// 历史记录API
export const historyAPI = {
  getList: async (params) => {
    const response = await api.get('/api/history/list', { params });
    return response.data;
  },
  getDetail: async (taskId) => {
    const response = await api.get(`/api/history/detail/${taskId}`);
    return response.data;
  },
  getStatistics: async () => {
    const response = await api.get('/api/history/statistics');
    return response.data;
  },
  delete: async (taskId) => {
    const response = await api.delete(`/api/history/${taskId}`);
    return response.data;
  },
  batchDelete: async (taskIds) => {
    const response = await api.post('/api/history/batch-delete', { task_ids: taskIds });
    return response.data;
  },
};

export default api;