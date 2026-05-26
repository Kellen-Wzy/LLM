<template>
  <div class="detail-page">
    <div class="page-card">
      <div class="page-header">
        <el-button @click="goBack">
          <el-icon><ArrowLeft /></el-icon>
          返回列表
        </el-button>
        <h2 class="page-title">候选人详情</h2>
      </div>

      <div v-if="loading" class="loading-container">
        <el-icon :size="48" class="is-loading"><Loading /></el-icon>
        <p>加载中...</p>
      </div>

      <template v-else-if="detail">
        <div class="detail-layout">
          <!-- 左侧：基本信息和评分 -->
          <div class="detail-left">
            <!-- 基本信息 -->
            <div class="info-card">
              <h3>基本信息</h3>
              <el-descriptions :column="1" border size="small">
                <el-descriptions-item label="姓名">
                  {{ detail.structured_info?.basic_info?.name || '未知' }}
                </el-descriptions-item>
                <el-descriptions-item label="电话">
                  {{ detail.structured_info?.basic_info?.phone || '-' }}
                </el-descriptions-item>
                <el-descriptions-item label="邮箱">
                  {{ detail.structured_info?.basic_info?.email || '-' }}
                </el-descriptions-item>
                <el-descriptions-item label="所在城市">
                  {{ detail.structured_info?.basic_info?.location || '-' }}
                </el-descriptions-item>
                <el-descriptions-item label="来源文件">
                  {{ detail.source_file }}
                </el-descriptions-item>
                <el-descriptions-item label="解析置信度">
                  <el-tag :type="getConfidenceType(detail.parse_confidence)">
                    {{ getConfidenceText(detail.parse_confidence) }}
                  </el-tag>
                </el-descriptions-item>
              </el-descriptions>
            </div>

            <!-- 教育经历 -->
            <div class="info-card" v-if="detail.structured_info?.education?.length">
              <h3>教育经历</h3>
              <div v-for="(edu, index) in detail.structured_info.education" :key="index" class="edu-item">
                <div class="edu-school">{{ edu.school }}</div>
                <div class="edu-detail">
                  {{ edu.major }} | {{ edu.degree }} | {{ edu.start_date }} - {{ edu.end_date }}
                </div>
                <div class="edu-tags">
                  <el-tag v-if="edu.is_985" type="success" size="small">985</el-tag>
                  <el-tag v-if="edu.is_211" type="warning" size="small">211</el-tag>
                </div>
              </div>
            </div>

            <!-- 工作经历 -->
            <div class="info-card" v-if="detail.structured_info?.work_experience?.length">
              <h3>工作经历</h3>
              <div v-for="(work, index) in detail.structured_info.work_experience" :key="index" class="work-item">
                <div class="work-header">
                  <span class="work-company">{{ work.company }}</span>
                  <span class="work-position">{{ work.position }}</span>
                </div>
                <div class="work-time">
                  {{ work.start_date }} - {{ work.end_date }} ({{ work.duration_months }}个月)
                </div>
                <ul class="work-responsibilities">
                  <li v-for="(resp, i) in work.responsibilities" :key="i">{{ resp }}</li>
                </ul>
              </div>
            </div>

            <!-- 技能 -->
            <div class="info-card" v-if="detail.structured_info?.skills">
              <h3>技能</h3>
              <div class="skills-section">
                <div v-if="detail.structured_info.skills.programming_languages?.length">
                  <h4>编程语言</h4>
                  <el-tag v-for="skill in detail.structured_info.skills.programming_languages" :key="skill">
                    {{ skill }}
                  </el-tag>
                </div>
                <div v-if="detail.structured_info.skills.ai_ml_frameworks?.length">
                  <h4>AI/ML 框架</h4>
                  <el-tag v-for="skill in detail.structured_info.skills.ai_ml_frameworks" :key="skill" type="success">
                    {{ skill }}
                  </el-tag>
                </div>
                <div v-if="detail.structured_info.skills.llm_related?.length">
                  <h4>LLM 相关</h4>
                  <el-tag v-for="skill in detail.structured_info.skills.llm_related" :key="skill" type="warning">
                    {{ skill }}
                  </el-tag>
                </div>
              </div>
            </div>
          </div>

          <!-- 右侧：评分详情 -->
          <div class="detail-right">
            <!-- 总分卡片 -->
            <div class="score-summary">
              <div class="total-score">
                <span class="score-value">{{ detail.scoring.total_score }}</span>
                <span class="score-label">/ 105</span>
              </div>
              <el-tag :type="getRecommendType(detail.scoring.recommendation)" size="large">
                {{ getRecommendText(detail.scoring.recommendation) }}
              </el-tag>
            </div>

            <!-- 雷达图 -->
            <div class="radar-chart">
              <h3>七维评分雷达图</h3>
              <div ref="radarChartRef" class="chart-container"></div>
            </div>

            <!-- 评分详情 -->
            <div class="score-details">
              <h3>评分详情</h3>
              <div v-for="(item, key) in detail.scoring.details" :key="key" class="score-detail-item">
                <div class="detail-header">
                  <span class="detail-label">{{ getScoreLabel(key) }}</span>
                  <span class="detail-score" :class="getScoreClass(item.score)">
                    {{ item.score }} / 15
                  </span>
                </div>
                <el-progress
                  :percentage="(item.score / 15) * 100"
                  :stroke-width="8"
                  :show-text="false"
                  :color="getScoreColor(item.score)"
                />
                <div class="detail-reason" v-if="item.reason">{{ item.reason }}</div>
              </div>
            </div>

            <!-- 综合评价 -->
            <div class="evaluation-card">
              <h3>综合评价</h3>
              <p class="overall-comment">{{ detail.scoring.overall_comment }}</p>

              <div class="strengths" v-if="detail.scoring.strengths?.length">
                <h4>优势</h4>
                <ul>
                  <li v-for="(item, index) in detail.scoring.strengths" :key="index">
                    <el-icon><CircleCheckFilled /></el-icon>
                    {{ item }}
                  </li>
                </ul>
              </div>

              <div class="concerns" v-if="detail.scoring.concerns?.length">
                <h4>风险点</h4>
                <ul>
                  <li v-for="(item, index) in detail.scoring.concerns" :key="index">
                    <el-icon><WarningFilled /></el-icon>
                    {{ item }}
                  </li>
                </ul>
              </div>
            </div>

            <!-- 原始文本预览 -->
            <div class="raw-text-card" v-if="detail.raw_text_preview">
              <h3>原始文本预览</h3>
              <el-input
                type="textarea"
                :model-value="detail.raw_text_preview"
                :rows="6"
                readonly
              />
            </div>
          </div>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import * as echarts from 'echarts'
import { getResumeDetail } from '../api'

const router = useRouter()
const route = useRoute()
const taskId = route.params.taskId as string
const resumeId = route.params.resumeId as string

const detail = ref<any>(null)
const loading = ref(true)
const radarChartRef = ref<HTMLElement>()

const getConfidenceType = (confidence: string) => {
  const map: Record<string, string> = {
    high: 'success',
    medium: 'warning',
    low: 'danger'
  }
  return map[confidence] || 'info'
}

const getConfidenceText = (confidence: string) => {
  const map: Record<string, string> = {
    high: '高置信度',
    medium: '中置信度',
    low: '低置信度'
  }
  return map[confidence] || confidence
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
    resume_aesthetics: '简历美观度',
    aesthetics: '简历美观度',
    skill_match: '技能匹配度',
    skill: '技能匹配度',
    project_experience: '项目经历',
    project: '项目经历',
    work_experience: '工作经验',
    work: '工作经验',
    english_ability: '英语能力',
    english: '英语能力',
    personal_evaluation: '个人评价',
    eval: '个人评价',
    education: '最高学历',
    edu: '最高学历'
  }
  return map[key] || key
}

const getScoreClass = (score: number) => {
  if (score >= 12) return 'score-high'
  if (score >= 8) return 'score-medium'
  return 'score-low'
}

const getScoreColor = (score: number) => {
  if (score >= 12) return '#00B578'
  if (score >= 8) return '#2B5AED'
  if (score >= 5) return '#FF6A00'
  return '#F54A45'
}

const initRadarChart = () => {
  if (!radarChartRef.value || !detail.value) {
    console.log('Radar chart init skipped: ref or detail not ready')
    return
  }

  // 检查容器尺寸
  const container = radarChartRef.value
  console.log('Radar chart container size:', container.offsetWidth, container.offsetHeight)

  if (container.offsetWidth === 0 || container.offsetHeight === 0) {
    console.warn('Radar chart container has zero size, retrying...')
    setTimeout(initRadarChart, 100)
    return
  }

  const chart = echarts.init(container)
  const scores = detail.value.scoring.details

  // 使用后端返回的完整键名
  const scoreValues = [
    scores.resume_aesthetics?.score || 0,
    scores.skill_match?.score || 0,
    scores.project_experience?.score || 0,
    scores.work_experience?.score || 0,
    scores.english_ability?.score || 0,
    scores.personal_evaluation?.score || 0,
    scores.education?.score || 0
  ]

  console.log('Radar chart scores:', scoreValues)
  console.log('Full scores object:', scores)

  const option = {
    radar: {
      indicator: [
        { name: '美观度', max: 15 },
        { name: '技能匹配', max: 15 },
        { name: '项目经历', max: 15 },
        { name: '工作经验', max: 15 },
        { name: '英语能力', max: 15 },
        { name: '个人评价', max: 15 },
        { name: '最高学历', max: 15 }
      ],
      shape: 'circle',
      splitNumber: 3,
      axisName: {
        color: '#4E5969',
        fontSize: 12
      },
      splitLine: {
        lineStyle: {
          color: '#E5E6EB'
        }
      },
      splitArea: {
        show: true,
        areaStyle: {
          color: ['rgba(43, 90, 237, 0.02)', 'rgba(43, 90, 237, 0.04)']
        }
      }
    },
    series: [{
      type: 'radar',
      data: [{
        value: scoreValues,
        name: '评分',
        areaStyle: {
          color: 'rgba(43, 90, 237, 0.2)'
        },
        lineStyle: {
          color: '#2B5AED',
          width: 2
        },
        itemStyle: {
          color: '#2B5AED'
        }
      }]
    }]
  }

  chart.setOption(option)

  window.addEventListener('resize', () => chart.resize())
}

const fetchDetail = async () => {
  try {
    detail.value = await getResumeDetail(taskId, resumeId)
    // 先设置 loading 为 false，让容器渲染
    loading.value = false
    // 等待 DOM 更新完成后再初始化图表
    await nextTick()
    // 再次 nextTick 确保容器完全渲染
    await nextTick()
    initRadarChart()
  } catch (error) {
    console.error('获取详情失败:', error)
    loading.value = false
  }
}

const goBack = () => {
  router.push(`/results/${taskId}`)
}

onMounted(fetchDetail)
</script>

<style lang="scss" scoped>
.page-header {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 24px;

  .page-title {
    margin-bottom: 0;
  }
}

.detail-layout {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 24px;

  @media (max-width: 1200px) {
    grid-template-columns: 1fr;
  }
}

.info-card {
  background: var(--bg-white);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: 16px;
  margin-bottom: 16px;

  h3 {
    font-size: 16px;
    font-weight: 600;
    margin-bottom: 12px;
    padding-bottom: 8px;
    border-bottom: 1px solid var(--border-light);
  }
}

.edu-item, .work-item {
  padding: 12px 0;
  border-bottom: 1px solid var(--border-light);

  &:last-child {
    border-bottom: none;
  }
}

.edu-school, .work-company {
  font-weight: 600;
  font-size: 15px;
  margin-bottom: 4px;
}

.edu-detail, .work-time {
  font-size: 14px;
  color: var(--text-secondary);
}

.edu-tags {
  margin-top: 8px;
  display: flex;
  gap: 8px;
}

.work-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.work-position {
  font-size: 14px;
  color: var(--primary-color);
}

.work-responsibilities {
  margin-top: 8px;
  padding-left: 20px;
  font-size: 14px;
  color: var(--text-regular);

  li {
    margin-bottom: 4px;
  }
}

.skills-section {
  h4 {
    font-size: 14px;
    color: var(--text-secondary);
    margin: 12px 0 8px;

    &:first-child {
      margin-top: 0;
    }
  }

  .el-tag {
    margin-right: 8px;
    margin-bottom: 8px;
  }
}

.score-summary {
  background: var(--primary-bg);
  border-radius: var(--radius-md);
  padding: 24px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;

  .total-score {
    .score-value {
      font-size: 48px;
      font-weight: 700;
      color: var(--primary-color);
    }

    .score-label {
      font-size: 20px;
      color: var(--text-secondary);
    }
  }
}

.radar-chart {
  background: var(--bg-white);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: 16px;
  margin-bottom: 16px;

  h3 {
    font-size: 16px;
    font-weight: 600;
    margin-bottom: 12px;
  }

  .chart-container {
    height: 300px;
  }
}

.score-details {
  background: var(--bg-white);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: 16px;
  margin-bottom: 16px;

  h3 {
    font-size: 16px;
    font-weight: 600;
    margin-bottom: 12px;
    padding-bottom: 8px;
    border-bottom: 1px solid var(--border-light);
  }
}

.score-detail-item {
  margin-bottom: 16px;

  &:last-child {
    margin-bottom: 0;
  }

  .detail-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;

    .detail-label {
      font-size: 14px;
      color: var(--text-regular);
    }

    .detail-score {
      font-weight: 600;
    }
  }

  .detail-reason {
    font-size: 13px;
    color: var(--text-secondary);
    margin-top: 4px;
  }
}

.evaluation-card {
  background: var(--bg-white);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: 16px;
  margin-bottom: 16px;

  h3 {
    font-size: 16px;
    font-weight: 600;
    margin-bottom: 12px;
    padding-bottom: 8px;
    border-bottom: 1px solid var(--border-light);
  }

  .overall-comment {
    font-size: 14px;
    color: var(--text-regular);
    line-height: 1.6;
    margin-bottom: 16px;
  }

  h4 {
    font-size: 14px;
    font-weight: 600;
    margin-bottom: 8px;
  }

  ul {
    list-style: none;
    padding: 0;

    li {
      display: flex;
      align-items: flex-start;
      gap: 8px;
      padding: 6px 0;
      font-size: 14px;
      color: var(--text-regular);

      .el-icon {
        margin-top: 2px;
        flex-shrink: 0;
      }
    }
  }

  .strengths {
    margin-bottom: 16px;

    .el-icon {
      color: var(--success-color);
    }
  }

  .concerns .el-icon {
    color: var(--warning-color);
  }
}

.raw-text-card {
  background: var(--bg-white);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: 16px;

  h3 {
    font-size: 16px;
    font-weight: 600;
    margin-bottom: 12px;
  }
}
</style>
