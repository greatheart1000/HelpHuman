/**
 * 网络请求封装
 * 统一处理请求拦截、响应拦截、错误处理
 */

// API基础配置
const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'https://api.helpnet.example.com/v1'
const TIMEOUT = 15000

// 请求配置接口
interface RequestConfig {
  url: string
  method?: 'GET' | 'POST' | 'PUT' | 'DELETE'
  data?: any
  header?: Record<string, string>
  timeout?: number
}

// 响应接口
interface Response<T = any> {
  code: number
  message: string
  data: T
  timestamp: number
}

// 获取Token
function getToken(): string {
  return uni.getStorageSync('token') || ''
}

// 请求拦截器
function requestInterceptor(config: RequestConfig): RequestConfig {
  // 添加Token
  const token = getToken()
  if (token) {
    config.header = {
      ...config.header,
      'Authorization': `Bearer ${token}`
    }
  }

  // 添加通用请求头
  config.header = {
    'Content-Type': 'application/json',
    'X-Request-ID': generateRequestId(),
    'X-Client-Version': '1.0.0',
    ...config.header
  }

  console.log('【请求】', config.method || 'GET', config.url, config.data)
  return config
}

// 响应拦截器
function responseInterceptor<T>(response: any): Response<T> {
  const { statusCode, data } = response

  console.log('【响应】', statusCode, data)

  // HTTP状态码检查
  if (statusCode >= 200 && statusCode < 300) {
    // 业务状态码检查
    if (data.code === 0) {
      return data
    } else {
      // 业务错误处理
      handleBusinessError(data.code, data.message)
      return Promise.reject(data)
    }
  } else {
    // HTTP错误处理
    handleHttpError(statusCode)
    return Promise.reject(new Error(`HTTP Error: ${statusCode}`))
  }
}

// 生成请求ID
function generateRequestId(): string {
  return `${Date.now()}-${Math.random().toString(36).substring(2, 15)}`
}

// 业务错误处理
function handleBusinessError(code: number, message: string) {
  switch (code) {
    case 10002: // 未登录
      uni.showToast({
        title: '请先登录',
        icon: 'none'
      })
      // 跳转到登录页
      uni.navigateTo({
        url: '/src/pages/login/index'
      })
      break
    case 10003: // 无权限
      uni.showToast({
        title: '无权限访问',
        icon: 'none'
      })
      break
    case 10005: // 请求过于频繁
      uni.showToast({
        title: '操作太频繁了，请稍后再试',
        icon: 'none'
      })
      break
    default:
      uni.showToast({
        title: message || '请求失败',
        icon: 'none'
      })
  }
}

// HTTP错误处理
function handleHttpError(statusCode: number) {
  let message = '网络请求失败'
  switch (statusCode) {
    case 400:
      message = '请求参数错误'
      break
    case 401:
      message = '未授权，请重新登录'
      break
    case 403:
      message = '拒绝访问'
      break
    case 404:
      message = '请求资源不存在'
      break
    case 500:
      message = '服务器错误'
      break
    case 502:
      message = '网关错误'
      break
    case 503:
      message = '服务不可用'
      break
    case 504:
      message = '网关超时'
      break
  }
  uni.showToast({
    title: message,
    icon: 'none'
  })
}

// 封装请求方法
export function request<T = any>(config: RequestConfig): Promise<Response<T>> {
  return new Promise((resolve, reject) => {
    // 请求拦截
    const interceptedConfig = requestInterceptor({
      timeout: TIMEOUT,
      ...config
    })

    uni.request({
      url: BASE_URL + interceptedConfig.url,
      method: interceptedConfig.method || 'GET',
      data: interceptedConfig.data,
      header: interceptedConfig.header,
      timeout: interceptedConfig.timeout,
      success: (res) => {
        try {
          const response = responseInterceptor<T>(res)
          resolve(response)
        } catch (error) {
          reject(error)
        }
      },
      fail: (err) => {
        console.error('【请求失败】', err)
        uni.showToast({
          title: '网络连接失败',
          icon: 'none'
        })
        reject(err)
      }
    })
  })
}

// GET请求
export function get<T = any>(url: string, data?: any, header?: Record<string, string>): Promise<Response<T>> {
  return request<T>({
    url,
    method: 'GET',
    data,
    header
  })
}

// POST请求
export function post<T = any>(url: string, data?: any, header?: Record<string, string>): Promise<Response<T>> {
  return request<T>({
    url,
    method: 'POST',
    data,
    header
  })
}

// PUT请求
export function put<T = any>(url: string, data?: any, header?: Record<string, string>): Promise<Response<T>> {
  return request<T>({
    url,
    method: 'PUT',
    data,
    header
  })
}

// DELETE请求
export function del<T = any>(url: string, data?: any, header?: Record<string, string>): Promise<Response<T>> {
  return request<T>({
    url,
    method: 'DELETE',
    data,
    header
  })
}

// 文件上传
export function upload<T = any>(url: string, filePath: string, formData?: Record<string, string>): Promise<Response<T>> {
  return new Promise((resolve, reject) => {
    const token = getToken()
    uni.uploadFile({
      url: BASE_URL + url,
      filePath,
      name: 'file',
      formData,
      header: {
        'Authorization': token ? `Bearer ${token}` : ''
      },
      success: (res) => {
        if (res.statusCode === 200) {
          const data = JSON.parse(res.data)
          resolve(data)
        } else {
          reject(new Error(`上传失败: ${res.statusCode}`))
        }
      },
      fail: (err) => {
        console.error('【上传失败】', err)
        uni.showToast({
          title: '上传失败',
          icon: 'none'
        })
        reject(err)
      }
    })
  })
}

export default {
  request,
  get,
  post,
  put,
  delete: del,
  upload
}
