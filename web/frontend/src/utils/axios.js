import axios from 'axios'

const apiClient = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

let activeRequests = 0

function startLoading() {
  activeRequests++
  if (activeRequests === 1) {
    window.dispatchEvent(new CustomEvent('loading-change', { detail: true }))
  }
}

function stopLoading() {
  activeRequests = Math.max(0, activeRequests - 1)
  if (activeRequests === 0) {
    window.dispatchEvent(new CustomEvent('loading-change', { detail: false }))
  }
}

function notifyUser(message, type = 'error') {
  try {
    import('../stores/toast.js').then(({ useToastStore }) => {
      useToastStore().show(message, type)
    }).catch(() => {
      console.error(`[API ${type}]: ${message}`)
    })
  } catch {
    console.error(`[API ${type}]: ${message}`)
  }
}

apiClient.interceptors.request.use(
  config => {
    if (config.silent !== true) startLoading()
    return config
  },
  error => {
    stopLoading()
    return Promise.reject(error)
  }
)

apiClient.interceptors.response.use(
  response => {
    stopLoading()
    return response
  },
  error => {
    stopLoading()
    const config = error.config || {}
    if (config.silent) {
      return Promise.reject(error)
    }

    if (error.response) {
      const status = error.response.status
      const detail = error.response.data?.detail || ''
      const messages = {
        400: `请求参数错误${detail ? ': ' + detail : ''}`,
        401: '未授权，请重新登录',
        403: '禁止访问',
        404: `资源不存在${detail ? ': ' + detail : ''}`,
        500: '服务器内部错误，请稍后重试',
        502: '网关错误，服务可能正在重启',
        503: '服务暂时不可用'
      }
      notifyUser(messages[status] || `请求失败 (${status})`)
    } else if (error.request) {
      notifyUser('网络连接失败，请检查网络', 'warning')
    } else {
      notifyUser('请求配置错误: ' + error.message)
    }
    return Promise.reject(error)
  }
)

export default apiClient
