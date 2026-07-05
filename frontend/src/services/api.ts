import axios from 'axios';
import { showToast } from '../utils/toast';

const API_BASE_URL =
  import.meta.env.VITE_API_URL ||
  'http://127.0.0.1:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

const handleAxiosError = (error: any) => {
  if (error.response) {
    const status = error.response.status;
    const detail = error.response.data?.detail;
    const message = typeof detail === 'string' ? detail : (error.response.data?.message || error.message);

    if (status === 401) {
      localStorage.removeItem('insight_os_token');
      showToast(message || 'Session expired. Please log in again.', 'warning');
      
      if (!window.location.pathname.includes('/login') && !window.location.pathname.includes('/register')) {
        setTimeout(() => {
          window.location.href = '/login';
        }, 1500);
      }
    } else if (status === 500) {
      showToast(message || 'Internal Server Error. Please contact support.', 'error');
    } else {
      showToast(message || `Error: ${status}`, 'error');
    }
  } else if (error.request) {
    showToast('Network error: Unable to connect to the backend server. Please verify if it is running.', 'error');
  } else {
    showToast(error.message || 'An unexpected error occurred.', 'error');
  }
  return Promise.reject(error);
};

// Request Interceptor: Inject JWT token into headers if stored in localStorage
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('insight_os_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response Interceptor: Logout if unauthorized (401 status)
api.interceptors.response.use(
  (response) => response,
  handleAxiosError
);

// Set default configuration for global axios calls
axios.defaults.baseURL = API_BASE_URL;
axios.interceptors.response.use(
  (response) => response,
  handleAxiosError
);

export default api;
