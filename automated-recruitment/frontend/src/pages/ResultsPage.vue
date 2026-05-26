<template>
  <div class="results-page">
    <div class="page-card">
      <div class="page-header">
        <h2 class="page-title">评分结果</h2>
        <div class="header-actions">
          <el-button @click="exportExcel">
            <el-icon><Download /></el-icon>
            导出 Excel
          </el-button>
          <el-button @click="exportCSV">
            <el-icon><Document /></el-icon>
            导出 CSV
          </el-button>
          <el-button type="success" :disabled="selectedRows.length === 0" @click="handleSendSelected">
            <el-icon><Message /></el-icon>
            发送邮件 ({{ selectedRows.length }})
          </el-button>
        </div>
      </div>

      <div v-if="loading" class="loading-container">
        <el-icon :size="48" class="is-loading"><Loading /></el-icon>
        <p>加载中...</p>
      </div>

      <template v-else>
        <!-- 统计卡片 -->
        <div class="stats-cards">
          <div class="stat-card">
            <div class="stat-value">{{ results.length }}</div>
            <div class="stat-label">候选人总数</div>
          </div>
          <div class="stat-card success">
            <div class="stat-value">{{ strongYesCount + yesCount }}</div>
            <div class="stat-label">推荐候选人</div>
          </div>
          <div class="stat-card warning">
            <div class="stat-value">{{ maybeCount }}</div>
            <div class="stat-label">待定候选人</div>
          </div>
          <div class="stat-card danger">
            <div class="stat-value">{{ noCount + strongNoCount }}</div>
            <div class="stat-label">不推荐</div>
          </div>
        </div>

        <!-- 筛选工具栏 -->
        <div class="filter-bar">
          <el-input
            v-model="searchText"
            placeholder="搜索姓名、学校、技能..."
            clearable
            class="search-input"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>

          <el-select v-model="recommendFilter" placeholder="推荐等级" clearable>
            <el-option label="强烈推荐" value="strong_yes" />
            <el-option label="推荐" value="yes" />
            <el-option label="待定" value="maybe" />
            <el-option label="不推荐" value="no" />
            <el-option label="强烈不推荐" value="strong_no" />
          </el-select>
        </div>

        <!-- 结果表格 -->
        <el-table
          ref="tableRef"
          :data="filteredResults"
          stripe
          highlight-current-row
          @row-click="handleRowClick"
          @selection-change="handleSelectionChange"
          class="results-table"
        >
          <el-table-column type="selection" width="50" />

          <el-table-column prop="rank" label="排名" width="70" align="center">
            <template #default="{ row }">
              <div class="rank-cell" :class="{ 'top-3': row.rank <= 3 }">
                {{ row.rank }}
              </div>
            </template>
          </el-table-column>

          <el-table-column prop="name" label="姓名" width="100">
            <template #default="{ row }">
              <span class="name-cell">{{ row.name || '未知' }}</span>
            </template>
          </el-table-column>

          <el-table-column prop="total_score" label="总分" width="80" align="center">
            <template #default="{ row }">
              <span class="score-cell" :class="getScoreClass(row.total_score)">
                {{ row.total_score }}
              </span>
            </template>
          </el-table-column>

          <el-table-column prop="recommendation" label="推荐等级" width="120" align="center">
            <template #default="{ row }">
              <el-tag :type="getRecommendType(row.recommendation)">
                {{ getRecommendText(row.recommendation) }}
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column label="七维评分" min-width="300">
            <template #default="{ row }">
              <div class="score-bars">
                <div class="score-bar-item" v-for="(value, key) in row.scores" :key="key">
                  <span class="bar-label">{{ getScoreLabel(key) }}</span>
                  <el-progress
                    :percentage="(value / 15) * 100"
                    :stroke-width="6"
                    :show-text="false"
                    :color="getScoreColor(value)"
                  />
                  <span class="bar-value">{{ value }}</span>
                </div>
              </div>
            </template>
          </el-table-column>

          <el-table-column prop="school" label="学校" width="150" show-overflow-tooltip />
          <el-table-column prop="degree" label="学历" width="80" />
          <el-table-column prop="source_file" label="来源文件" width="120" show-overflow-tooltip />

          <el-table-column label="操作" width="180" fixed="right">
            <template #default="{ row }">
              <el-button text type="primary" @click.stop="goToDetail(row)">
                详情
              </el-button>
              <el-button
                text
                type="success"
                :loading="row._sending"
                @click.stop="handleSendEmail(row)"
              >
                {{ row._sent ? '已发送' : '邮件' }}
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getTaskResults, exportResults, sendSingleEmail, sendBatchEmail } from '../api'

const router = useRouter()
const route = useRoute()
const taskId = route.params.id as string

const tableRef = ref()
const results = ref<any[]>([])
const loading = ref(true)
const searchText = ref('')
const recommendFilter = ref('')
const selectedRows = ref<any[]>([])

const strongYesCount = computed(() => results.value.filter(r => r.recommendation === 'strong_yes').length)
const yesCount = computed(() => results.value.filter(r => r.recommendation === 'yes').length)
const maybeCount = computed(() => results.value.filter(r => r.recommendation === 'maybe').length)
const noCount = computed(() => results.value.filter(r => r.recommendation === 'no').length)
const strongNoCount = computed(() => results.value.filter(r => r.recommendation === 'strong_no').length)

const filteredResults = computed(() => {
  let data = [...results.value]

  if (searchText.value) {
    const text = searchText.value.toLowerCase()
    data = data.filter(r =>
      (r.name || '').toLowerCase().includes(text) ||
      (r.school || '').toLowerCase().includes(text) ||
      (r.major || '').toLowerCase().includes(text)
    )
  }

  if (recommendFilter.value) {
    data = data.filter(r => r.recommendation === recommendFilter.value)
  }

  return data
})

const getScoreClass = (score: number) => {
  if (score >= 85) return 'score-high'
  if (score >= 50) return 'score-medium'
  return 'score-low'
}

const getRecommendType = (recommend: string) => {
  const map: Record<string, string> = {
    strong_yes: 'success',
    yes: 'success',
    maybe: 'warning',
    no: 'danger',
    strong_no: 'info'
  }
  return map[recommend] || 'info'
}

const getRecommendText = (recommend: string) => {
  const map: Record<string, string> = {
    strong_yes: '强烈推荐',
    yes: '推荐',
    maybe: '待定',
    no: '不推荐',
    strong_no: '强烈不推荐'
  }
  return map[recommend] || '未知'
}

const getScoreLabel = (key: string) => {
  const map: Record<string, string> = {
    aesthetics: '美观',
    skill: '技能',
    project: '项目',
    work: '工作',
    english: '英语',
    eval: '评价',
    edu: '学历'
  }
  return map[key] || key
}

const getScoreColor = (score: number) => {
  if (score >= 12) return '#00B578'
  if (score >= 8) return '#2B5AED'
  if (score >= 5) return '#FF6A00'
  return '#F54A45'
}

const fetchResults = async () => {
  try {
    const data = await getTaskResults(taskId)
    results.value = data.results
  } catch (error) {
    ElMessage.error('获取结果失败')
  } finally {
    loading.value = false
  }
}

const goToDetail = (row: any) => {
  router.push(`/detail/${taskId}/${row.resume_id}`)
}

const exportExcel = async () => {
  try {
    const blob = await exportResults(taskId, 'xlsx')
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `简历筛选结果_${new Date().toISOString().slice(0, 10)}.xlsx`
    a.click()
    window.URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } catch (error) {
    ElMessage.error('导出失败')
  }
}

const exportCSV = async () => {
  try {
    const blob = await exportResults(taskId, 'csv')
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `简历筛选结果_${new Date().toISOString().slice(0, 10)}.csv`
    a.click()
    window.URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } catch (error) {
    ElMessage.error('导出失败')
  }
}

const handleSelectionChange = (selection: any[]) => {
  selectedRows.value = selection
}

const handleRowClick = (row: any) => {
  tableRef.value?.toggleRowSelection(row)
}

const handleSendEmail = async (row: any) => {
  if (row._sent) {
    ElMessage.info('该候选人邮件已发送')
    return
  }

  try {
    await ElMessageBox.confirm(
      `确定要给 ${row.name || '该候选人'} 发送面试邀请邮件吗？`,
      '确认发送',
      { type: 'info' }
    )
  } catch {
    return
  }

  // 从详情中获取邮箱
  const detail = results.value.find((r: any) => r.resume_id === row.resume_id)
  if (!detail) {
    ElMessage.error('未找到候选人信息')
    return
  }

  // 需要从后端获取邮箱信息
  try {
    row._sending = true
    const response = await sendSingleEmail(
      taskId,
      row.resume_id,
      '',  // 邮箱需要从详情获取
      row.name || '候选人',
      'AI开发应用工程师'
    )
    row._sent = true
    ElMessage.success('邮件发送成功')
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '邮件发送失败')
  } finally {
    row._sending = false
  }
}

const handleSendSelected = async () => {
  if (selectedRows.value.length === 0) {
    ElMessage.warning('请先选择要发送邮件的候选人')
    return
  }

  try {
    await ElMessageBox.confirm(
      `确定要给选中的 ${selectedRows.value.length} 位候选人发送面试邀请邮件吗？`,
      '确认批量发送',
      { type: 'warning' }
    )
  } catch {
    return
  }

  try {
    loading.value = true

    // 构建邮件列表
    const emails = selectedRows.value.map((row: any) => ({
      to_email: row.email || '',
      candidate_name: row.name || '候选人',
      job_position: 'AI开发应用工程师'
    })).filter((item: any) => item.to_email)

    if (emails.length === 0) {
      ElMessage.warning('选中的候选人没有邮箱地址')
      return
    }

    const response = await sendBatchEmail(taskId, emails)
    ElMessage.success(response.message)

    // 标记已发送
    selectedRows.value.forEach((row: any) => { row._sent = true })

    // 清空选择
    tableRef.value?.clearSelection()
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '批量发送失败')
  } finally {
    loading.value = false
  }
}

onMounted(fetchResults)
</script>

<style lang="scss" scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;

  .page-title {
    margin-bottom: 0;
  }
}

.stats-cards {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 24px;

  .stat-card {
    padding: 16px;
    background: var(--bg-white);
    border-radius: var(--radius-md);
    border: 1px solid var(--border-color);
    text-align: center;

    &.success {
      border-color: var(--success-color);
      background: var(--success-light);
    }

    &.warning {
      border-color: var(--warning-color);
      background: var(--warning-light);
    }

    &.danger {
      border-color: var(--danger-color);
      background: var(--danger-light);
    }

    .stat-value {
      font-size: 32px;
      font-weight: 600;
      color: var(--text-primary);
    }

    .stat-label {
      font-size: 14px;
      color: var(--text-secondary);
      margin-top: 4px;
    }
  }
}

.filter-bar {
  display: flex;
  gap: 16px;
  margin-bottom: 16px;

  .search-input {
    width: 300px;
  }
}

.results-table {
  width: 100%;

  .rank-cell {
    font-weight: 600;

    &.top-3 {
      color: var(--primary-color);
      font-size: 18px;
    }
  }

  .name-cell {
    font-weight: 500;
  }

  .score-cell {
    font-weight: 600;
    font-size: 16px;
  }

  .score-bars {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;

    .score-bar-item {
      display: flex;
      align-items: center;
      gap: 4px;
      width: calc(50% - 4px);
      min-width: 120px;

      .bar-label {
        font-size: 12px;
        color: var(--text-secondary);
        min-width: 30px;
      }

      .el-progress {
        flex: 1;
      }

      .bar-value {
        font-size: 12px;
        font-weight: 500;
        min-width: 20px;
        text-align: right;
      }
    }
  }
}
</style>
