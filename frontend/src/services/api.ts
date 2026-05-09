import axios from 'axios';

// 开发环境使用 Vite proxy 转发到后端，避免 hostname 不一致问题
const isDev = import.meta.env.DEV;
const api = axios.create({
  baseURL: isDev ? '/api' : `http://${window.location.hostname}:8005`,
});

// 题目相关
export const questionApi = {
  list: (params?: { subject?: string; type?: string }) =>
    api.get('/questions/', { params }),
  get: (id: number) => api.get(`/questions/${id}`),
  stats: () => api.get('/questions/stats/overview'),
  delete: (id: number) => api.delete(`/questions/${id}`),
};

// 练习相关
export const practiceApi = {
  getNext: (limit = 20, subject?: string, source?: string) =>
    api.get('/practice/next', { params: { limit, subject, source } }),
  getMistakes: (limit = 20, subject?: string, source?: string) =>
    api.get('/practice/mistakes', { params: { limit, subject, source } }),
  answer: (data: { question_id: number; user_answer: string; time_spent?: number }) =>
    api.post('/practice/answer', data),
  recordAnswer: (data: { question_id: number; user_answer: string; time_spent?: number }) =>
    api.post('/practice/record-answer', data),
  rate: (data: { question_id: number; rating: number }) =>
    api.post('/practice/rate', data),
  dashboard: () => api.get('/practice/dashboard'),
  getSummary: (data: { question_ids: number[]; start_time: string }) =>
    api.post('/practice/summary', data),
  markIgnored: (questionId: number) =>
    api.post(`/practice/ignore/${questionId}`),
};

// 导入相关
export const importApi = {
  docx: (file: File, subject: string) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('subject', subject);
    return api.post('/import/docx', formData);
  },
  docxPair: (questionFile: File, answerFile: File, subject: string) => {
    const formData = new FormData();
    formData.append('question_file', questionFile);
    formData.append('answer_file', answerFile);
    formData.append('subject', subject);
    return api.post('/import/docx-pair', formData);
  },
  sources: () => api.get('/import/sources'),
  deleteSource: (source: string) => api.delete(`/import/source/${source}`),
  // PDF 导入相关
  strategies: () => api.get('/import/strategies'),
  pdf: (
    file: File,
    subject: string,
    strategy: string = 'llm',
    source?: string,
    customTemplate?: Record<string, string>
  ) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('subject', subject);
    formData.append('strategy', strategy);
    if (source) formData.append('source', source);
    if (customTemplate) formData.append('custom_template', JSON.stringify(customTemplate));
    return api.post('/import/pdf', formData);
  },
};

export default api;