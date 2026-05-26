#!/usr/bin/env python3
"""
============================================================
案例二：使用 Python 调用大模型 API（多轮对话 + 流式输出）
============================================================

这个脚本演示两个核心能力：
  1. 多轮对话 —— 让 AI 记住上下文，连续交流
  2. 流式输出 —— 像 ChatGPT 一样逐字显示回复

前置条件：
  1. 已设置环境变量 LLM_API_KEY 和 LLM_BASE_URL
  2. 已安装 Python 3.7+
  3. 已安装 requests 库：pip install requests

使用方法：
  source ../env.sh          # 先加载环境变量
  python3 demo2_python.py   # 运行本脚本
"""

import os
import sys
import json
import requests


# ============================================================
# 第一部分：从环境变量读取配置
# ============================================================
# 环境变量的好处：
#   - 密钥不写死在代码里，更安全
#   - 不同环境（开发/测试/生产）可以用不同配置
#   - 方便 CI/CD 管道注入 secrets

API_KEY = os.environ.get("LLM_API_KEY")
BASE_URL = os.environ.get("LLM_BASE_URL")

if not API_KEY or not BASE_URL:
    print("❌ 错误：未找到环境变量 LLM_API_KEY 或 LLM_BASE_URL")
    print("   请先运行: source ../env.sh")
    sys.exit(1)

print(f"✅ 环境变量已就绪")
print(f"📡 API 地址: {BASE_URL}")
print()


# ============================================================
# 第二部分：定义调用大模型的函数
# ============================================================

def call_llm(messages: list, stream: bool = False) -> str:
    """
    调用大模型 API（兼容 Anthropic Messages 格式）。
    
    参数：
        messages: 对话历史，格式为 [{"role": "user"/"assistant", "content": "..."}]
        stream:   是否启用流式输出（逐字返回）
    
    返回：
        AI 回复的文本内容（字符串）
    
    API 请求格式说明：
        ┌─────────────────────────────────────────────┐
        │ POST /v1/messages                           │
        │                                             │
        │ Headers:                                    │
        │   Content-Type: application/json            │
        │   x-api-key: <你的 API Key>                 │
        │   anthropic-version: 2023-06-01             │
        │                                             │
        │ Body (JSON):                                │
        │   {                                         │
        │     "model": "claude-sonnet-4-20250514",    │
        │     "max_tokens": 1024,                     │
        │     "stream": true/false,                   │
        │     "messages": [                           │
        │       {"role": "user", "content": "你好"},   │
        │       {"role": "assistant", "content": "..."},│
        │       {"role": "user", "content": "继续"}    │
        │     ]                                       │
        │   }                                         │
        └─────────────────────────────────────────────┘
    """
    
    # 构建请求头
    headers = {
        "Content-Type": "application/json",
        "x-api-key": API_KEY,
        "anthropic-version": "2023-06-01",
    }
    
    # 构建请求体
    payload = {
        "model": "claude-sonnet-4-20250514",  # 模型名称
        "max_tokens": 1024,                    # 最大输出 token 数
        "messages": messages,                  # 对话历史
        "stream": stream,                      # 是否流式
    }
    
    url = f"{BASE_URL}/v1/messages"
    
    # --- 模式一：流式输出 ---
    if stream:
        return _call_stream(url, headers, payload)
    
    # --- 模式二：普通输出（等待完整回复） ---
    response = requests.post(url, headers=headers, json=payload, timeout=60)
    response.raise_for_status()  # 如果 HTTP 状态码不是 2xx，抛出异常
    
    data = response.json()
    
    # 提取回复文本
    # 响应结构：{"content": [{"type": "text", "text": "..."}], ...}
    reply = data["content"][0]["text"]
    
    # 打印 token 用量信息
    usage = data.get("usage", {})
    print(f"\n📊 Token 用量：输入 {usage.get('input_tokens', '?')} / 输出 {usage.get('output_tokens', '?')}")
    
    return reply


def _call_stream(url: str, headers: dict, payload: dict) -> str:
    """
    流式调用大模型 API。
    
    流式输出的原理：
      1. 服务器不等生成完再返回，而是生成一个 token 就发一个
      2. 客户端通过 Server-Sent Events (SSE) 逐块接收
      3. 每个数据块格式：data: {"type": "...", "delta": {...}}
    
    常见的 SSE 事件类型：
      - message_start    : 消息开始
      - content_block_start : 内容块开始
      - content_block_delta : 内容增量（实际的文本片段）
      - content_block_stop  : 内容块结束
      - message_stop     : 消息结束
    """
    
    # requests 的 stream=True 表示不立即下载全部响应，
    # 而是逐块读取（适合长时间运行的流式请求）
    response = requests.post(
        url, headers=headers, json=payload, stream=True, timeout=120
    )
    response.raise_for_status()
    
    full_text = ""
    
    # 逐行读取 SSE 数据流
    for line in response.iter_lines(decode_unicode=True):
        if not line:
            continue  # 跳过空行
        
        # SSE 格式：每行以 "data: " 开头
        if not line.startswith("data: "):
            continue
        
        # 提取 JSON 部分（去掉 "data: " 前缀）
        json_str = line[6:]  # len("data: ") == 6
        
        # 流结束标志
        if json_str.strip() == "[DONE]":
            break
        
        try:
            event = json.loads(json_str)
        except json.JSONDecodeError:
            continue
        
        # 处理内容增量事件
        # delta 格式示例：{"type": "text_delta", "text": "你好"}
        if event.get("type") == "content_block_delta":
            delta = event.get("delta", {})
            text_chunk = delta.get("text", "")
            print(text_chunk, end="", flush=True)  # 逐字打印，不换行
            full_text += text_chunk
        
        # 处理消息结束事件，提取用量信息
        elif event.get("type") == "message_delta":
            usage = event.get("usage", {})
            if usage:
                print(f"\n📊 Token 用量：输出 {usage.get('output_tokens', '?')}")
    
    print()  # 最后换行
    return full_text


# ============================================================
# 第三部分：演示多轮对话
# ============================================================
# 多轮对话的核心原理：
#
#   大模型没有"记忆"，它的上下文完全靠你传入的 messages 数组。
#   所以要实现多轮对话，你需要：
#     1. 维护一个 messages 列表
#     2. 每轮对话把用户的新消息追加进去
#     3. 把 AI 的回复也追加进去
#     4. 下次请求时把完整的 messages 发给 API
#
#   对话流程示意：
#   ┌──────────────────────────────────────────────────────┐
#   │ 第1轮请求：                                           │
#   │   messages = [                                       │
#   │     {role: "user", content: "什么是 Python？"}         │
#   │   ]                                                  │
#   │                                                      │
#   │ 第2轮请求（包含历史）：                                  │
#   │   messages = [                                       │
#   │     {role: "user", content: "什么是 Python？"},        │
#   │     {role: "assistant", content: "Python 是..."},     │
#   │     {role: "user", content: "它适合做什么？"}           │
#   │   ]                                                  │
#   │                                                      │
#   │ 第3轮请求（继续累积历史）：                              │
#   │   messages = [                                       │
#   │     ...前4条...                                      │
#   │     {role: "assistant", content: "Python 适合..."},   │
#   │     {role: "user", content: "给我一个例子"}            │
#   │   ]                                                  │
#   └──────────────────────────────────────────────────────┘


def demo_multi_turn():
    """演示多轮对话：连续问 3 个问题，AI 能记住上下文。"""
    
    print("=" * 60)
    print("📝 演示：多轮对话（AI 能记住上下文）")
    print("=" * 60)
    
    # 初始化对话历史（空列表）
    conversation_history = []
    
    # 预设的多轮问题（模拟用户连续提问）
    questions = [
        "你好！请用一句话介绍你自己。",
        "我正在学 Python，你觉得最难的概念是什么？",
        "能给我一个那个概念的简单代码例子吗？",
    ]
    
    for i, question in enumerate(questions, 1):
        print(f"\n👤 用户 [第{i}轮]：{question}")
        print(f"🤖 AI：", end="")
        
        # 把用户消息加入对话历史
        conversation_history.append({
            "role": "user",
            "content": question
        })
        
        # 调用 API（传入完整对话历史）
        reply = call_llm(conversation_history, stream=True)
        
        # 把 AI 回复也加入对话历史（供下一轮使用）
        conversation_history.append({
            "role": "assistant",
            "content": reply
        })
    
    # 打印完整的对话历史长度
    print(f"\n📋 对话历史共 {len(conversation_history)} 条消息")
    print("✅ 多轮对话演示完成！")


# ============================================================
# 第四部分：演示流式 vs 非流式对比
# ============================================================

def demo_stream_comparison():
    """对比流式输出和非流式输出的区别。"""
    
    print("\n" + "=" * 60)
    print("⚡ 演示：流式 vs 非流式输出对比")
    print("=" * 60)
    
    test_message = [{"role": "user", "content": "用3个词形容人工智能。"}]
    
    # --- 非流式 ---
    print("\n--- 非流式（等待完整回复后一次性显示）---")
    print("🤖 AI：", end="")
    reply = call_llm(test_message, stream=False)
    print(reply)
    
    # --- 流式 ---
    print("\n--- 流式（逐字显示，体验更好）---")
    print("🤖 AI：", end="")
    reply = call_llm(test_message, stream=True)
    # 流式模式下，文字已经在 _call_stream 中逐字打印了


# ============================================================
# 主程序入口
# ============================================================

if __name__ == "__main__":
    print("🚀 大模型 API 入门案例二：Python 多轮对话 + 流式输出\n")
    
    # 运行多轮对话演示
    demo_multi_turn()
    
    # 运行流式对比演示
    demo_stream_comparison()
    
    print("\n" + "=" * 60)
    print("🎉 全部演示完成！")
    print("=" * 60)
    print("""
📖 学到了什么：
  1. 大模型 API 本质就是 HTTP 接口，发 JSON 收 JSON
  2. 多轮对话 = 维护 messages 列表，每轮追加历史
  3. 流式输出 = SSE 协议，逐块接收 token
  4. 环境变量保护密钥，不要硬编码在代码里
""")
