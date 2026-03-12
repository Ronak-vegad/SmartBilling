import axios from 'axios';

const api = axios.create({
    baseURL: '/api',
    headers: { 'Content-Type': 'application/json' },
});

// ── Bills ──
export const uploadBill = (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post('/bills/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
    });
};

export const confirmBill = (data) => api.post('/bills/confirm', data);
export const getBills = (params) => api.get('/bills', { params });
export const getBill = (id) => api.get(`/bills/${id}`);
export const deleteBill = (id) => api.delete(`/bills/${id}`);
export const reprocessBill = (id) => api.post(`/bills/${id}/reprocess`);
export const downloadBillPdf = (id) => `/api/bills/${id}/pdf`;

// ── Categories ──
export const getCategories = () => api.get('/categories');
export const createCategory = (data) => api.post('/categories', data);
export const updateCategory = (id, data) => api.put(`/categories/${id}`, data);
export const deleteCategory = (id) => api.delete(`/categories/${id}`);

// ── Stores ──
export const getStores = () => api.get('/stores');
export const createStore = (data) => api.post('/stores', data);
export const getStoreSuggestions = () => api.get('/stores/suggestions');
export const deleteStore = (id) => api.delete(`/stores/${id}`);

// ── Analytics ──
export const getOverview = () => api.get('/analytics/overview');
export const getTrends = (months = 12) => api.get('/analytics/trends', { params: { months } });
export const getCategoryBreakdown = () => api.get('/analytics/category-breakdown');
export const getTopItems = (limit = 20) => api.get('/analytics/top-items', { params: { limit } });
export const getStoreFrequency = () => api.get('/analytics/store-frequency');
export const getUnusualSpending = () => api.get('/analytics/unusual-spending');
export const getPredictions = () => api.get('/analytics/predictions');
export const getBudgetStatus = () => api.get('/analytics/budget-status');
export const updateBudget = (data) => api.put('/analytics/budget', data);

// ── Search ──
export const semanticSearch = (query, limit = 10) =>
    api.post('/search', { query, limit });

// ── Health ──
export const healthCheck = () => api.get('/health');

export default api;
