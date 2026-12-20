import axios from 'axios';

// 打包后前端由后端托管，使用相对路径（同源请求）
// 开发时 Vite 代理 /api → localhost:9000，也用相对路径即可
const api = axios.create({
  baseURL: '/api',
  timeout: 300000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 图片生成API
export const imageAPI = {
  generate: async (data) => {
    const response = await api.post('/image/generate', data);
    return response.data;
  },
};

// 视频生成API
export const videoAPI = {
  generate: async (data) => {
    const response = await api.post('/video/generate', data);
    return response.data;
  },
  getStatus: async (taskId) => {
    const response = await api.get(`/video/status/${taskId}`);
    return response.data;
  },
};

// 灵感建议API
export const suggestionsAPI = {
  get: async (type) => {
    const response = await api.get(`/suggestions/${type}`);
    return response.data;
  },
};

// 额度API
export const quotaAPI = {
  getTeleai: async () => {
    const response = await api.get('/quota/teleai');
    return response.data;
  },
};

// 历史记录API
export const historyAPI = {
  getList: async (params) => {
    const response = await api.get('/history/list', { params });
    return response.data;
  },
  getDetail: async (taskId) => {
    const response = await api.get(`/history/detail/${taskId}`);
    return response.data;
  },
  getStatistics: async () => {
    const response = await api.get('/history/statistics');
    return response.data;
  },
  delete: async (taskId) => {
    const response = await api.delete(`/history/${taskId}`);
    return response.data;
  },
  batchDelete: async (taskIds) => {
    const response = await api.post('/history/batch-delete', { task_ids: taskIds });
    return response.data;
  },
  clearFailed: async () => {
    const response = await api.post('/history/clear-failed');
    return response.data;
  },
};

export default api;