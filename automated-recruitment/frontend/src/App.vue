<template>
  <el-config-provider :locale="zhCn">
    <div class="app-container">
      <!-- 顶部导航 -->
      <header class="app-header">
        <div class="header-left">
          <div class="logo">
            <el-icon :size="24"><Document /></el-icon>
            <span class="logo-text">ResumeAgent</span>
          </div>
          <span class="subtitle">简历智能筛选系统</span>
        </div>
        <div class="header-right">
          <el-button text @click="router.push('/')">
            <el-icon><HomeFilled /></el-icon>
            <span>首页</span>
          </el-button>
          <el-button text @click="router.push('/history')">
            <el-icon><Clock /></el-icon>
            <span>历史任务</span>
          </el-button>
        </div>
      </header>

      <!-- 主内容区 -->
      <main class="app-main">
        <router-view />
      </main>
    </div>
  </el-config-provider>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'
import zhCn from 'element-plus/es/locale/lang/zh-cn'

const router = useRouter()
</script>

<style lang="scss">
.app-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background-color: var(--bg-color);
}

.app-header {
  height: 56px;
  background: #fff;
  border-bottom: 1px solid var(--border-color);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  position: sticky;
  top: 0;
  z-index: 100;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04);

  .header-left {
    display: flex;
    align-items: center;
    gap: 16px;

    .logo {
      display: flex;
      align-items: center;
      gap: 8px;
      color: var(--primary-color);

      .logo-text {
        font-size: 18px;
        font-weight: 600;
      }
    }

    .subtitle {
      color: var(--text-secondary);
      font-size: 14px;
    }
  }

  .header-right {
    display: flex;
    align-items: center;
    gap: 4px;

    .el-button {
      display: flex;
      align-items: center;
      gap: 4px;
      color: var(--text-regular);

      &:hover {
        color: var(--primary-color);
      }
    }
  }
}

.app-main {
  flex: 1;
  padding: 24px;
  max-width: 1400px;
  width: 100%;
  margin: 0 auto;
}
</style>
