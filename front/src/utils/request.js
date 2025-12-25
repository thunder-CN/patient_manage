import axios from 'axios'
import { ElMessage } from 'element-plus'

// 创建 axios 实例
const request = axios.create({
  baseURL: 'http://localhost:5000/api/patient_manage', // 后端接口前缀
  timeout: 10000, // 请求超时时间
  headers: {
    'Content-Type': 'application/json;charset=utf-8'
  }
})

// 请求拦截器（可选，如添加 token）
request.interceptors.request.use(
  (config) => {
    // 从本地存储获取登录信息（如有）
    const token = localStorage.getItem('patient_manage_token')
    if (token) {
      config.headers['token'] = token // 后端如需 token 验证可启用
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// 响应拦截器（统一处理返回结果）
request.interceptors.response.use(
  (response) => {
    const res = response.data
    // 成功状态码
    if (res.code === 200) {
      return res
    } else {
      // 业务错误提示
      ElMessage.error(res.msg || '请求失败')
      return Promise.reject(res)
    }
  },
  (error) => {
    // 网络/服务器错误
    ElMessage.error(error.message || '服务器异常')
    return Promise.reject(error)
  }
)

export default request