import axios, { AxiosRequestConfig } from 'axios'

// Create axios instance with default config
const axiosInstance = axios.create({
  baseURL: '/api',
  timeout: 10000
})

// Request interceptor
axiosInstance.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Response interceptor - unwrap data
axiosInstance.interceptors.response.use(
  (response) => response.data,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token')
    }
    return Promise.reject(error)
  }
)

// Custom request function that returns response.data (not AxiosResponse)
async function request<T = any>(config: AxiosRequestConfig): Promise<T> {
  return axiosInstance(config) as Promise<T>
}

// Convenience methods with proper return types
export const get = <T = any>(url: string, config?: AxiosRequestConfig): Promise<T> => {
  return axiosInstance.get(url, config) as Promise<T>
}

export const post = <T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T> => {
  return axiosInstance.post(url, data, config) as Promise<T>
}

export const put = <T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T> => {
  return axiosInstance.put(url, data, config) as Promise<T>
}

export const del = <T = any>(url: string, config?: AxiosRequestConfig): Promise<T> => {
  return axiosInstance.delete(url, config) as Promise<T>
}

export const patch = <T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T> => {
  return axiosInstance.patch(url, data, config) as Promise<T>
}

// Default export for backward compatibility
export default {
  get,
  post,
  put,
  delete: del,
  del,
  patch,
  request
}
