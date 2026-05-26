import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 60000
})

// 上传简历
export const uploadFiles = async (files: File[], jobPosition: string = 'AI开发应用工程师') => {
  const formData = new FormData()
  files.forEach(file => formData.append('files', file))
  formData.append('job_position', jobPosition)

  const { data } = await api.post('/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
  return data
}

// 获取任务列表
export const getTasks = async () => {
  const { data } = await api.get('/tasks')
  return data
}

// 获取任务详情
export const getTaskDetail = async (taskId: string) => {
  const { data } = await api.get(`/tasks/${taskId}`)
  return data
}

// 删除任务
export const deleteTask = async (taskId: string) => {
  const { data } = await api.delete(`/tasks/${taskId}`)
  return data
}

// 获取任务结果
export const getTaskResults = async (taskId: string) => {
  const { data } = await api.get(`/tasks/${taskId}/results`)
  return data
}

// 获取简历详情
export const getResumeDetail = async (taskId: string, resumeId: string) => {
  const { data } = await api.get(`/tasks/${taskId}/results/${resumeId}`)
  return data
}

// 导出结果
export const exportResults = async (taskId: string, format: 'xlsx' | 'csv' = 'xlsx') => {
  const response = await api.get(`/tasks/${taskId}/export`, {
    params: { format },
    responseType: 'blob'
  })
  return response.data
}

// 发送单封邮件
export const sendSingleEmail = async (
  taskId: string,
  resumeId: string,
  toEmail: string,
  candidateName: string,
  jobPosition: string = 'AI开发应用工程师'
) => {
  const { data } = await api.post(`/tasks/${taskId}/send-email/${resumeId}`, {
    to_email: toEmail,
    candidate_name: candidateName,
    job_position: jobPosition
  })
  return data
}

// 批量发送邮件
export const sendBatchEmail = async (
  taskId: string,
  emails: Array<{ to_email: string; candidate_name: string; job_position?: string }>
) => {
  const { data } = await api.post(`/tasks/${taskId}/send-email-batch`, {
    emails
  })
  return data
}

// 给所有人发送邮件
export const sendEmailToAll = async (taskId: string, jobPosition: string = 'AI开发应用工程师') => {
  const { data } = await api.post(`/tasks/${taskId}/send-email-all`, null, {
    params: { job_position: jobPosition }
  })
  return data
}

export default api
