#!/bin/bash
# ============================================================
# 环境变量配置模板
# ============================================================
# 使用方法：
#   1. 复制此文件：cp env.example.sh env.sh
#   2. 编辑 env.sh，填入你的真实 API Key
#   3. 加载环境变量：source env.sh
#
# ⚠️ 安全提示：
#   - 不要把 env.sh 提交到公开的 Git 仓库
#   - 不要把 API Key 分享给他人
#   - 如果 Key 泄露，请立即到控制台重新生成
# ============================================================

# API 密钥（用于身份认证）
export LLM_API_KEY="your-api-key-here"

# API 访问地址（你的服务商提供的端点）
export LLM_BASE_URL="https://your-api-endpoint.com/anthropic"

echo "✅ 环境变量已设置："
echo "   LLM_API_KEY  = ${LLM_API_KEY:0:10}...（已隐藏完整值）"
echo "   LLM_BASE_URL = $LLM_BASE_URL"
