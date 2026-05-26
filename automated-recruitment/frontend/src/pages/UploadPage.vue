<template>
  <div class="upload-page">
    <div class="page-card">
      <h2 class="page-title">上传简历</h2>

      <!-- 步骤指示器 -->
      <el-steps :active="currentStep" finish-status="success" align-center class="steps">
        <el-step title="上传文件" description="选择简历文件" />
        <el-step title="解析处理" description="AI 自动分析" />
        <el-step title="评分结果" description="七维智能评分" />
        <el-step title="导出报表" description="Excel/CSV 导出" />
      </el-steps>

      <!-- 上传区域 -->
      <div class="upload-section">
        <el-upload
          ref="uploadRef"
          class="upload-dragger"
          drag
          multiple
          :auto-upload="false"
          :file-list="fileList"
          :on-change="handleFileChange"
          :on-remove="handleFileRemove"
          accept=".pdf,.docx,.doc,.txt,.png,.jpg,.jpeg,.bmp,.zip,.rar,.7z"
        >
          <div class="upload-content">
            <el-icon :size="48" class="upload-icon"><UploadFilled /></el-icon>
            <div class="upload-text">
              <p class="primary-text">拖拽文件到此处，或 <em>点击上传</em></p>
              <p class="secondary-text">支持 PDF、DOCX、TXT、PNG、JPG 格式，以及 ZIP、RAR、7Z 压缩包</p>
            </div>
          </div>
        </el-upload>

        <!-- 配置选项 -->
        <div class="config-section" v-if="fileList.length > 0">
          <el-form :model="config" label-width="100px">
            <el-form-item label="目标岗位">
              <el-input v-model="config.jobPosition" placeholder="默认：AI开发应用工程师" />
            </el-form-item>
          </el-form>
        </div>

        <!-- 文件列表 -->
        <div class="file-list" v-if="fileList.length > 0">
          <div class="file-list-header">
            <span>已选择 {{ fileList.length }} 个文件</span>
            <el-button text type="danger" @click="clearFiles">清空</el-button>
          </div>
        </div>

        <!-- 开始处理按钮 -->
        <div class="action-section" v-if="fileList.length > 0">
          <el-button
            type="primary"
            size="large"
            :loading="uploading"
            @click="startProcess"
          >
            <el-icon><VideoPlay /></el-icon>
            开始处理
          </el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { UploadFile, UploadFiles } from 'element-plus'
import { uploadFiles } from '../api'

const router = useRouter()
const uploadRef = ref()
const fileList = ref<UploadFile[]>([])
const uploading = ref(false)
const currentStep = ref(0)

const config = reactive({
  jobPosition: 'AI开发应用工程师'
})

const handleFileChange = (file: UploadFile, files: UploadFiles) => {
  fileList.value = files
}

const handleFileRemove = (file: UploadFile, files: UploadFiles) => {
  fileList.value = files
}

const clearFiles = () => {
  fileList.value = []
  uploadRef.value?.clearFiles()
}

const startProcess = async () => {
  if (fileList.value.length === 0) {
    ElMessage.warning('请先选择文件')
    return
  }

  try {
    await ElMessageBox.confirm(
      `确定要处理 ${fileList.value.length} 个文件吗？`,
      '确认处理',
      { type: 'info' }
    )
  } catch {
    return
  }

  uploading.value = true

  try {
    const files = fileList.value.map(f => f.raw!)
    const result = await uploadFiles(files, config.jobPosition)

    ElMessage.success(`任务创建成功，共 ${result.total_files} 个文件`)

    // 跳转到进度页面
    router.push(`/task/${result.task_id}`)
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '上传失败')
  } finally {
    uploading.value = false
  }
}
</script>

<style lang="scss" scoped>
.upload-page {
  max-width: 800px;
  margin: 0 auto;
}

.steps {
  margin-bottom: 32px;
}

.upload-section {
  .upload-dragger {
    width: 100%;

    :deep(.el-upload-dragger) {
      padding: 40px;
      border-radius: var(--radius-lg);
      border-color: var(--border-color);
      background: var(--bg-white);
      transition: all 0.2s;

      &:hover {
        border-color: var(--primary-color);
        background: var(--primary-bg);
      }
    }
  }

  .upload-content {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 16px;

    .upload-icon {
      color: var(--text-placeholder);
    }

    .upload-text {
      text-align: center;

      .primary-text {
        font-size: 16px;
        color: var(--text-regular);
        margin-bottom: 8px;

        em {
          color: var(--primary-color);
          font-style: normal;
          cursor: pointer;
        }
      }

      .secondary-text {
        font-size: 14px;
        color: var(--text-secondary);
      }
    }
  }
}

.config-section {
  margin-top: 24px;
  padding: 16px;
  background: var(--bg-hover);
  border-radius: var(--radius-md);
}

.file-list {
  margin-top: 16px;

  .file-list-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 12px 0;
    font-size: 14px;
    color: var(--text-regular);
  }
}

.action-section {
  margin-top: 24px;
  display: flex;
  justify-content: center;

  .el-button {
    min-width: 200px;
    height: 48px;
    font-size: 16px;
  }
}
</style>
