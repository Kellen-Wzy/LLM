#!/bin/bash
# ============================================================
# 案例一：使用 cURL 调用大模型 API（最基础的方式）
# ============================================================
# 这个脚本演示如何用最原始的 HTTP 请求（curl）调用大模型。
# 不依赖任何 SDK，帮你理解 API 的本质就是一个 HTTP 接口。
#
# 前置条件：
#   1. 已设置环境变量 LLM_API_KEY 和 LLM_BASE_URL
#   2. 系统已安装 curl 和 jq（用于格式化 JSON）
#
# 使用方法：
#   source ../env.sh        # 先加载环境变量
#   bash demo1_curl.sh      # 运行本脚本
# ============================================================

# --- 1. 检查环境变量是否已设置 ---
if [ -z "$LLM_API_KEY" ]; then
    echo "❌ 错误：未找到环境变量 LLM_API_KEY"
    echo "   请先运行: source ../env.sh"
    exit 1
fi

if [ -z "$LLM_BASE_URL" ]; then
    echo "❌ 错误：未找到环境变量 LLM_BASE_URL"
    echo "   请先运行: source ../env.sh"
    exit 1
fi

echo "✅ 环境变量已就绪"
echo "📡 API 地址: $LLM_BASE_URL"
echo ""

# --- 2. 构建请求体 (JSON) ---
# Anthropic Messages API 的请求格式：
#   - model:       模型名称（如 claude-sonnet-4-20250514）
#   - max_tokens:  最大生成 token 数
#   - messages:    对话消息数组，每条包含 role（角色）和 content（内容）
#     - role "user"      : 用户说的话
#     - role "assistant"  : AI 之前的回复（用于多轮对话）

REQUEST_BODY=$(cat <<'EOF'
{
    "model": "claude-sonnet-4-20250514",
    "max_tokens": 1024,
    "messages": [
        {
            "role": "user",
            "content": "用一句话解释什么是大语言模型（LLM）。"
        }
    ]
}
EOF
)

echo "📤 发送请求..."
echo "请求体: $REQUEST_BODY"
echo ""

# --- 3. 发送 HTTP POST 请求 ---
# curl 参数说明：
#   -s                          : 静默模式，不显示进度条
#   -X POST                     : 使用 POST 方法
#   -H "Content-Type: ..."      : 设置请求头，告诉服务器我们发送的是 JSON
#   -H "x-api-key: ..."         : Anthropic API 要求的认证头
#   -H "anthropic-version: ..." : API 版本号
#   -d "$REQUEST_BODY"          : 发送的请求体数据
#   "$LLM_BASE_URL/v1/messages": API 端点地址

RESPONSE=$(curl -s -X POST \
    -H "Content-Type: application/json" \
    -H "x-api-key: $LLM_API_KEY" \
    -H "anthropic-version: 2023-06-01" \
    -d "$REQUEST_BODY" \
    "$LLM_BASE_URL/v1/messages")

# --- 4. 解析响应 ---
# API 返回的 JSON 结构大致如下：
# {
#   "id": "msg_xxx",
#   "type": "message",
#   "role": "assistant",
#   "content": [
#     {
#       "type": "text",
#       "text": "大语言模型是..."
#     }
#   ],
#   "model": "claude-sonnet-4-20250514",
#   "stop_reason": "end_turn",
#   "usage": {
#     "input_tokens": 25,
#     "output_tokens": 42
#   }
# }

echo "📥 收到响应（原始 JSON）："
echo "$RESPONSE" | jq . 2>/dev/null || echo "$RESPONSE"
echo ""

# 提取 AI 回复的文本内容
# jq 说明：.content[0].text 表示取 content 数组第一个元素的 text 字段
AI_REPLY=$(echo "$RESPONSE" | jq -r '.content[0].text' 2>/dev/null)

if [ -n "$AI_REPLY" ] && [ "$AI_REPLY" != "null" ]; then
    echo "🤖 AI 回复："
    echo "-----------------------------------"
    echo "$AI_REPLY"
    echo "-----------------------------------"
    
    # 提取 token 使用量
    INPUT_TOKENS=$(echo "$RESPONSE" | jq -r '.usage.input_tokens' 2>/dev/null)
    OUTPUT_TOKENS=$(echo "$RESPONSE" | jq -r '.usage.output_tokens' 2>/dev/null)
    echo ""
    echo "📊 Token 用量：输入 $INPUT_TOKENS / 输出 $OUTPUT_TOKENS"
else
    echo "❌ 请求失败，响应内容："
    echo "$RESPONSE"
    exit 1
fi

echo ""
echo "✅ 案例一完成！你已经成功用 curl 调用了大模型 API。"
