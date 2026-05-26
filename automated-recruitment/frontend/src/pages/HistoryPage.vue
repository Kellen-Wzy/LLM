<template>
  <div class="history-page">
    <div class="page-card">
      <h2 class="page-title">历史任务</h2>

      <div v-if="loading" class="loading-container">
        <el-icon :size="48" class="is-loading"><Loading /></el-icon>
        <p>加载中...</p>
      </div>

      <template v-else>
        <div v-if="tasks.length === 0" class="empty-state">
          <el-icon><FolderOpened /></el-icon>
          <p>暂无历史任务</p>
          <el-button type="primary" @click="router.push('/')">创建新任务</el-button>
        </div>

        <div v-else class="task-list">
          <div v-for="task in tasks" :key="task.id" class="task-card" @click="goToTask(task)">
            <div class="task-header">
              <div class="task-info">
                <h3>{{ task.job_position }}</h3>
                <span class="task-id">{{ task.id }}</span>
              </div>
              <el-tag :type="getStatusType(task.status)">
                {{ getStatusText(task.status) }}
              </el-tag>
            </div>

            <div class="task-stats">
              <div class="stat">
                <span class="stat-value">{{ task.total_files }}</span>
                <span class="stat-label">文件总数</span>
              </div>
              <div class="stat">
                <span class="stat-value">{{ task.scored_count || 0 }}</span>
                <span class="stat-label">已完成</span>
              </div>
              <div class="stat">
                <span class="stat-value">{{ task.error_count || 0 }}</span>
                <span class="stat-label">失败</span>
              </div>
            </div>

            <div class="task-footer">
              <span class="task-time">{{ formatTime(task.created_at) }}</span>
              <div class="task-actions">
                <el-button
                  v-if="task.status === 'completed'"
                  text
                  type="primary"
                  @click.stop="goToResults(task)"
                >
                  查看结果
                </el-button>
                <el-button
                  text
                  type="danger"
                  @click.stop="handleDelete(task)"
                >
                  删除
                </el-button>
              </div>
            </div>
          </div>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getTasks, deleteTask } from '../api'

const router = useRouter()
const tasks = ref<any[]>([])
const loading = ref(true)

const getStatusType = (status: string) => {
  const map: Record<string, string> = {
    pending: 'info',
    processing: 'warning',
    completed: 'success',
    failed: 'danger'
  }
  return map[status] || 'info'
}

const getStatusText = (status: string) => {
  const map: Record<string, string> = {
    pending: '待处理',
    processing: '处理中',
    completed: '已完成',
    failed: '失败'
  }
  return map[status] || status
}

const formatTime = (time: string) => {
  if (!time) return '-'
  return new Date(time).toLocaleString('zh-CN')
}

const fetchTasks = async () => {
  try {
    tasks.value = await getTasks()
  } catch (error) {
    ElMessage.error('获取任务列表失败')
  } finally {
    loading.value = false
  }
}

const goToTask = (task: any) => {
  if (task.status === 'processing' || task.status === 'pending') {
    router.push(`/task/${task.id}`)
  } else if (task.status === 'completed') {
    router.push(`/results/${task.id}`)
  }
}

const goToResults = (task: any) => {
  router.push(`/results/${task.id}`)
}

const handleDelete = async (task: any) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除任务吗？此操作不可恢复。`,
      '确认删除',
      { type: 'warning' }
    )

    await deleteTask(task.id)
    ElMessage.success('删除成功')
    fetchTasks()
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

onMounted(fetchTasks)
</script>

<style lang="scss" scoped>
.task-list {
  display: grid;
  gap: 16px;
}

.task-card {
  background: var(--bg-white);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg);
  padding: 20px;
  cursor: pointer;
  transition: all 0.2s;

  &:hover {
    box-shadow: var(--shadow-md);
    border-color: var(--primary-light);
  }
}

.task-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 16px;

  .task-info {
    h3 {
      font-size: 18px;
      font-weight: 600;
      margin-bottom: 4px;
    }

    .task-id {
      font-size: 12px;
      color: var(--text-secondary);
    }
  }
}

.task-stats {
  display: flex;
  gap: 32px;
  margin-bottom: 16px;
  padding: 12px 0;
  border-top: 1px solid var(--border-light);
  border-bottom: 1px solid var(--border-light);

  .stat {
    text-align: center;

    .stat-value {
      display: block;
      font-size: 24px;
      font-weight: 600;
      color: var(--text-primary);
    }

    .stat-label {
      font-size: 13px;
      color: var(--text-secondary);
    }
  }
}

.task-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;

  .task-time {
    font-size: 13px;
    color: var(--text-secondary);
  }

  .task-actions {
    display: flex;
    gap: 8px;
  }
}
</style>
