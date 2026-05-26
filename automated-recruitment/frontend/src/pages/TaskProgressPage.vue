<template>
  <div class="progress-page">
    <div class="page-card">
      <h2 class="page-title">任务处理中</h2>

      <div v-if="loading" class="loading-container">
        <el-icon :size="48" class="is-loading"><Loading /></el-icon>
        <p>加载中...</p>
      </div>

      <template v-else-if="task">
        <!-- 任务信息 -->
        <div class="task-info">
          <el-descriptions :column="2" border>
            <el-descriptions-item label="任务ID">
              {{ task.id }}
            </el-descriptions-item>
            <el-descriptions-item label="目标岗位">
              {{ task.job_position }}
            </el-descriptions-item>
            <el-descriptions-item label="文件总数">
              {{ task.total_files }}
            </el-descriptions-item>
            <el-descriptions-item label="创建时间">
              {{ formatTime(task.created_at) }}
            </el-descriptions-item>
          </el-descriptions>
        </div>

        <!-- 进度条 -->
        <div class="progress-section">
          <div class="progress-header">
            <span class="progress-label">处理进度</span>
            <span class="progress-value">{{ task.progress || 0 }}%</span>
          </div>
          <el-progress
            :percentage="task.progress || 0"
            :status="progressStatus"
            :stroke-width="12"
          />

          <div class="status-counts">
            <el-tag type="info">待处理: {{ task.status_counts?.pending || 0 }}</el-tag>
            <el-tag type="warning">解析中: {{ task.status_counts?.parsed || 0 }}</el-tag>
            <el-tag type="success">已完成: {{ task.status_counts?.scored || 0 }}</el-tag>
            <el-tag type="danger">失败: {{ task.status_counts?.error || 0 }}</el-tag>
          </div>
        </div>

        <!-- 处理日志 -->
        <div class="log-section">
          <h3>处理日志</h3>
          <div class="log-list">
            <div v-for="(log, index) in logs" :key="index" class="log-item">
              <el-icon :class="log.type">
                <CircleCheckFilled v-if="log.type === 'success'" />
                <CircleCloseFilled v-else-if="log.type === 'error'" />
                <Loading v-else />
              </el-icon>
              <span class="log-time">{{ log.time }}</span>
              <span class="log-message">{{ log.message }}</span>
            </div>
          </div>
        </div>

        <!-- 操作按钮 -->
        <div class="action-section">
          <el-button
            v-if="task.status === 'completed'"
            type="primary"
            size="large"
            @click="goToResults"
          >
            <el-icon><View /></el-icon>
            查看结果
          </el-button>
          <el-button
            v-if="task.status === 'failed'"
            type="danger"
            size="large"
            @click="goBack"
          >
            返回重试
          </el-button>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { getTaskDetail } from '../api'

const router = useRouter()
const route = useRoute()

const taskId = route.params.id as string
const task = ref<any>(null)
const loading = ref(true)
let pollTimer: number | null = null

const logs = ref<Array<{ time: string; message: string; type: string }>>([])

const progressStatus = computed(() => {
  if (!task.value) return ''
  switch (task.value.status) {
    case 'completed': return 'success'
    case 'failed': return 'exception'
    default: return ''
  }
})

const formatTime = (time: string) => {
  if (!time) return '-'
  return new Date(time).toLocaleString('zh-CN')
}

const addLog = (message: string, type: string = 'info') => {
  const time = new Date().toLocaleTimeString('zh-CN')
  logs.value.unshift({ time, message, type })
  if (logs.value.length > 50) {
    logs.value.pop()
  }
}

const fetchTask = async () => {
  try {
    const data = await getTaskDetail(taskId)
    const prevStatus = task.value?.status
    task.value = data

    // 添加日志
    if (!prevStatus) {
      addLog('任务已创建，开始处理', 'info')
    }

    if (data.status === 'completed' && prevStatus !== 'completed') {
      addLog('所有文件处理完成！', 'success')
      stopPolling()
    } else if (data.status === 'failed' && prevStatus !== 'failed') {
      addLog('任务处理失败', 'error')
      stopPolling()
    }
  } catch (error) {
    addLog('获取任务状态失败', 'error')
  } finally {
    loading.value = false
  }
}

const startPolling = () => {
  fetchTask()
  pollTimer = window.setInterval(fetchTask, 2000)
}

const stopPolling = () => {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

const goToResults = () => {
  router.push(`/results/${taskId}`)
}

const goBack = () => {
  router.push('/')
}

onMounted(() => {
  startPolling()
})

onUnmounted(() => {
  stopPolling()
})
</script>

<style lang="scss" scoped>
.progress-page {
  max-width: 800px;
  margin: 0 auto;
}

.task-info {
  margin-bottom: 24px;
}

.progress-section {
  margin-bottom: 24px;
  padding: 20px;
  background: var(--bg-hover);
  border-radius: var(--radius-md);

  .progress-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;

    .progress-label {
      font-size: 14px;
      color: var(--text-regular);
    }

    .progress-value {
      font-size: 24px;
      font-weight: 600;
      color: var(--primary-color);
    }
  }

  .status-counts {
    display: flex;
    gap: 12px;
    margin-top: 16px;
  }
}

.log-section {
  margin-bottom: 24px;

  h3 {
    font-size: 16px;
    font-weight: 600;
    margin-bottom: 12px;
  }

  .log-list {
    max-height: 300px;
    overflow-y: auto;
    background: var(--bg-white);
    border: 1px solid var(--border-color);
    border-radius: var(--radius-md);
    padding: 12px;
  }

  .log-item {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 8px 0;
    font-size: 14px;
    border-bottom: 1px solid var(--border-light);

    &:last-child {
      border-bottom: none;
    }

    .el-icon {
      font-size: 16px;

      &.success { color: var(--success-color); }
      &.error { color: var(--danger-color); }
      &.info { color: var(--primary-color); }
    }

    .log-time {
      color: var(--text-secondary);
      font-size: 12px;
      min-width: 80px;
    }

    .log-message {
      color: var(--text-regular);
    }
  }
}

.action-section {
  display: flex;
  justify-content: center;
  gap: 16px;

  .el-button {
    min-width: 160px;
  }
}
</style>
