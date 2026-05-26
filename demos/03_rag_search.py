#!/usr/bin/env python3
"""
============================================================
案例三：智能文档搜索助手（基于大模型的 RAG 入门）
============================================================

这个脚本演示如何让大模型"读懂"你的文档，并基于文档内容回答问题。
这就是当前最火的 RAG（检索增强生成）技术的最简实现。

核心思路：
  1. 把文档加载到内存
  2. 用户提问时，先用关键词从文档中检索相关段落
  3. 把相关段落 + 用户问题一起发给大模型
  4. 大模型基于文档内容生成回答

前置条件：
  1. 已设置环境变量 LLM_API_KEY 和 LLM_BASE_URL
  2. 已安装 Python 3.7+
  3. 已安装 requests：pip install requests

使用方法：
  source ../env.sh
  python3 demo3_doc_search.py              # 交互模式
  python3 demo3_doc_search.py --demo       # 自动演示模式
  python3 demo3_doc_search.py --index docs # 指定文档目录
"""

import os
import sys
import json
import re
import glob
import argparse
import requests
from typing import Optional


# ============================================================
# 第一部分：配置与初始化
# ============================================================

API_KEY = os.environ.get("LLM_API_KEY")
BASE_URL = os.environ.get("LLM_BASE_URL")

if not API_KEY or not BASE_URL:
    print("❌ 错误：未找到环境变量 LLM_API_KEY 或 LLM_BASE_URL")
    print("   请先运行: source ../env.sh")
    sys.exit(1)


# ============================================================
# 第二部分：文档加载器
# ============================================================
# 支持的文件格式：.txt, .md, .py, .json, .csv, .log
# 原理：读取文件内容，按段落切分，存入内存列表

class Document:
    """表示一个文档段落。"""
    
    def __init__(self, content: str, source: str, chunk_id: int):
        """
        参数：
            content:  段落文本内容
            source:   来源文件路径
            chunk_id: 段落在文件中的序号
        """
        self.content = content
        self.source = source
        self.chunk_id = chunk_id
    
    def __repr__(self):
        preview = self.content[:50].replace('\n', ' ')
        return f"Document({self.source}#{self.chunk_id}: {preview}...)"


def load_documents(directory: str) -> list:
    """
    从指定目录加载所有支持格式的文档。
    
    加载流程：
      1. 扫描目录下所有支持的文件
      2. 逐个读取文件内容
      3. 按空行（段落）切分
      4. 过滤掉太短的段落（< 20 字符）
      5. 返回 Document 对象列表
    
    参数：
        directory: 文档目录路径
    
    返回：
        Document 对象列表
    """
    
    # 支持的文件扩展名
    supported_extensions = {'.txt', '.md', '.py', '.json', '.csv', '.log'}
    
    documents = []
    
    if not os.path.isdir(directory):
        print(f"❌ 目录不存在: {directory}")
        return documents
    
    # 遍历目录下所有文件
    for filepath in sorted(glob.glob(os.path.join(directory, "*"))):
        # 检查文件扩展名
        _, ext = os.path.splitext(filepath)
        if ext.lower() not in supported_extensions:
            continue
        
        filename = os.path.basename(filepath)
        print(f"  📄 加载文件: {filename}")
        
        try:
            # 读取文件内容
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
        except Exception as e:
            print(f"  ⚠️  读取失败: {e}")
            continue
        
        # 按段落切分（以连续空行为分隔符）
        # 原理：连续两个换行符 = 段落分隔
        paragraphs = re.split(r'\n\s*\n', content)
        
        chunk_id = 0
        for para in paragraphs:
            para = para.strip()
            # 过滤掉太短的段落（噪音）
            if len(para) < 20:
                continue
            
            documents.append(Document(
                content=para,
                source=filename,
                chunk_id=chunk_id
            ))
            chunk_id += 1
    
    print(f"  ✅ 共加载 {len(documents)} 个文档段落")
    return documents


# ============================================================
# 第三部分：检索器（搜索引擎）
# ============================================================
# 这是最简化的"搜索引擎"——基于关键词匹配。
#
# 原理：
#   1. 把用户问题分词（按空格和标点拆分）
#   2. 对每个文档段落计算"匹配分数"
#      - 分数 = 命中的关键词数 / 总关键词数
#   3. 按分数排序，返回 Top-K 个最相关的段落
#
# 专业的 RAG 系统会用向量数据库（如 FAISS、Chroma），
# 这里用关键词匹配是为了演示核心概念。

def extract_keywords(text: str) -> set:
    """
    从文本中提取关键词。
    
    策略：
      1. 转小写
      2. 按空格和标点分词
      3. 过滤停用词（常见的无意义词）
      4. 过滤太短的词（< 2 个字符）
    """
    
    # 常见停用词（中英文）
    stopwords = {
        '的', '了', '是', '在', '我', '有', '和', '就', '不', '人',
        '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去',
        '你', '会', '着', '没有', '看', '好', '自己', '这', '他', '她',
        '它', '们', '那', '些', '什么', '怎么', '如何', '为什么', '可以',
        '请', '帮', '吗', '呢', '吧', '啊', '嗯',
        'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been',
        'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
        'would', 'could', 'should', 'may', 'might', 'can', 'shall',
        'i', 'you', 'he', 'she', 'it', 'we', 'they', 'me', 'him',
        'her', 'us', 'them', 'my', 'your', 'his', 'its', 'our', 'their',
        'this', 'that', 'these', 'those', 'what', 'which', 'who', 'whom',
        'and', 'but', 'or', 'nor', 'not', 'so', 'yet', 'both', 'either',
        'neither', 'each', 'every', 'all', 'any', 'few', 'more', 'most',
        'other', 'some', 'such', 'no', 'only', 'own', 'same', 'than',
        'too', 'very', 'just', 'because', 'as', 'until', 'while', 'of',
        'at', 'by', 'for', 'with', 'about', 'against', 'between', 'through',
        'during', 'before', 'after', 'above', 'below', 'to', 'from',
        'up', 'down', 'in', 'out', 'on', 'off', 'over', 'under',
        'again', 'further', 'then', 'once', 'here', 'there', 'when',
        'where', 'why', 'how', 'if', 'else',
    }
    
    # 分词：用正则提取单词（英文）和单个中文字符
    # \w+ 匹配英文单词，[\u4e00-\u9fff] 匹配中文字符
    tokens = re.findall(r'[\w]{2,}|[\u4e00-\u9fff]', text.lower())
    
    # 过滤停用词和太短的词
    keywords = {t for t in tokens if t not in stopwords and len(t) >= 2}
    
    return keywords


def search_documents(documents: list, query: str, top_k: int = 3) -> list:
    """
    从文档列表中检索与查询最相关的段落。
    
    检索算法：
      1. 提取查询的关键词
      2. 对每个文档段落计算匹配分数
         分数 = 命中关键词数 / 查询关键词总数
      3. 按分数降序排列
      4. 返回前 top_k 个结果
    
    参数：
        documents: 文档段落列表
        query:     用户查询文本
        top_k:     返回前 K 个结果
    
    返回：
        按相关度排序的 Document 列表
    """
    
    if not documents:
        return []
    
    # 提取查询关键词
    query_keywords = extract_keywords(query)
    
    if not query_keywords:
        # 如果没有有效关键词，返回文档的前几段
        return documents[:top_k]
    
    # 计算每个文档的匹配分数
    scored_docs = []
    for doc in documents:
        doc_keywords = extract_keywords(doc.content)
        
        # 计算交集（命中的关键词）
        matched = query_keywords & doc_keywords
        
        # 分数 = 命中数 / 查询关键词总数
        score = len(matched) / len(query_keywords)
        
        if score > 0:  # 只保留有命中的
            scored_docs.append((score, matched, doc))
    
    # 按分数降序排列
    scored_docs.sort(key=lambda x: x[0], reverse=True)
    
    # 返回 Top-K 结果
    results = []
    for score, matched, doc in scored_docs[:top_k]:
        results.append(doc)
    
    return results


# ============================================================
# 第四部分：大模型调用
# ============================================================

def call_llm(messages: list, stream: bool = True) -> str:
    """
    调用大模型 API（与案例二相同的函数）。
    
    参数：
        messages: 对话历史
        stream:   是否流式输出
    返回：
        AI 回复文本
    """
    
    headers = {
        "Content-Type": "application/json",
        "x-api-key": API_KEY,
        "anthropic-version": "2023-06-01",
    }
    
    payload = {
        "model": "claude-sonnet-4-20250514",
        "max_tokens": 1024,
        "messages": messages,
        "stream": stream,
    }
    
    url = f"{BASE_URL}/v1/messages"
    
    if stream:
        return _call_stream(url, headers, payload)
    
    response = requests.post(url, headers=headers, json=payload, timeout=60)
    response.raise_for_status()
    data = response.json()
    return data["content"][0]["text"]


def _call_stream(url: str, headers: dict, payload: dict) -> str:
    """流式调用（与案例二相同）。"""
    response = requests.post(url, headers=headers, json=payload, stream=True, timeout=120)
    response.raise_for_status()
    
    full_text = ""
    for line in response.iter_lines(decode_unicode=True):
        if not line or not line.startswith("data: "):
            continue
        
        json_str = line[6:]
        if json_str.strip() == "[DONE]":
            break
        
        try:
            event = json.loads(json_str)
        except json.JSONDecodeError:
            continue
        
        if event.get("type") == "content_block_delta":
            text_chunk = event.get("delta", {}).get("text", "")
            print(text_chunk, end="", flush=True)
            full_text += text_chunk
        elif event.get("type") == "message_delta":
            usage = event.get("usage", {})
            if usage:
                print(f"\n📊 Token 用量：输出 {usage.get('output_tokens', '?')}")
    
    print()
    return full_text


# ============================================================
# 第五部分：RAG 核心 —— 检索增强生成
# ============================================================
# RAG (Retrieval-Augmented Generation) 的完整流程：
#
#   ┌──────────┐     ┌──────────┐     ┌──────────┐
#   │ 用户提问  │ ──→ │ 检索文档  │ ──→ │ 构建 Prompt │
#   └──────────┘     └──────────┘     └──────────┘
#                                           │
#                                           ▼
#                                    ┌──────────┐
#                                    │ 调用大模型 │
#                                    └──────────┘
#                                           │
#                                           ▼
#                                    ┌──────────┐
#                                    │ 返回答案  │
#                                    └──────────┘
#
# 为什么需要 RAG？
#   - 大模型的知识有截止日期，不知道你公司的内部文档
#   - 大模型可能"幻觉"（编造不存在的信息）
#   - RAG 让大模型基于真实文档回答，更准确、更可靠

def build_rag_prompt(query: str, relevant_docs: list) -> list:
    """
    构建 RAG Prompt：把检索到的文档段落和用户问题组合成消息。
    
    Prompt 结构：
      [系统提示]  告诉 AI 它的角色和规则
      [文档内容]  检索到的相关段落
      [用户问题]  实际的提问
    
    参数：
        query:         用户问题
        relevant_docs: 检索到的相关文档列表
    
    返回：
        messages 列表（可直接传给 call_llm）
    """
    
    # 构建文档上下文
    # 把每个段落标注来源，方便 AI 引用
    context_parts = []
    for i, doc in enumerate(relevant_docs, 1):
        context_parts.append(
            f"【文档片段 {i}】来源：{doc.source}（第 {doc.chunk_id + 1} 段）\n"
            f"{doc.content}"
        )
    
    context_text = "\n\n".join(context_parts)
    
    # 系统提示词（System Prompt）
    # 这是 RAG 的核心——告诉 AI 如何利用文档回答问题
    system_prompt = f"""你是一个智能文档搜索助手。你的任务是根据提供的文档内容回答用户的问题。

规则：
1. 只根据下方提供的文档内容回答问题，不要编造信息
2. 如果文档中没有相关信息，明确说"文档中未找到相关信息"
3. 回答时尽量引用文档原文，并标注来源
4. 回答要简洁、准确、有条理
5. 如果问题模糊，基于文档给出最可能的解读

以下是检索到的相关文档内容：

{context_text}
"""

    messages = [
        {"role": "user", "content": f"{system_prompt}\n\n用户问题：{query}"}
    ]
    
    return messages


def rag_query(documents: list, query: str, top_k: int = 3) -> str:
    """
    执行一次 RAG 查询（完整流程）。
    
    流程：
      1. 检索相关文档段落
      2. 构建 RAG Prompt
      3. 调用大模型生成回答
    
    参数：
        documents: 全部文档段落列表
        query:     用户问题
        top_k:     检索 Top-K 个相关段落
    
    返回：
        AI 基于文档的回答
    """
    
    # 步骤 1：检索
    print(f"\n🔍 检索中...（关键词匹配）")
    relevant_docs = search_documents(documents, query, top_k=top_k)
    
    if not relevant_docs:
        print("⚠️  未找到相关文档段落，将直接询问 AI（无文档上下文）")
        messages = [{"role": "user", "content": query}]
    else:
        print(f"📎 找到 {len(relevant_docs)} 个相关段落：")
        for i, doc in enumerate(relevant_docs, 1):
            preview = doc.content[:80].replace('\n', ' ')
            print(f"   [{i}] {doc.source}#{doc.chunk_id}: {preview}...")
        
        # 步骤 2：构建 Prompt
        messages = build_rag_prompt(query, relevant_docs)
    
    # 步骤 3：调用大模型
    print(f"\n🤖 AI 回答：")
    print("─" * 50)
    answer = call_llm(messages, stream=True)
    print("─" * 50)
    
    return answer


# ============================================================
# 第六部分：示例文档生成
# ============================================================
# 为了让演示能直接运行，我们自动生成一些示例文档。

def create_sample_docs(directory: str):
    """
    创建示例文档目录和文件。
    这些文档模拟了"公司内部知识库"的场景。
    """
    
    os.makedirs(directory, exist_ok=True)
    
    # 文档 1：Python 编程指南
    doc1 = """# Python 编程入门指南

## 1. Python 简介

Python 是一种高级编程语言，由 Guido van Rossum 于 1991 年发布。
Python 的设计哲学强调代码的可读性和简洁性。
Python 支持多种编程范式：面向对象、函数式、过程式。

## 2. 安装 Python

访问 python.org 下载最新版本。
安装时勾选 "Add Python to PATH"。
验证安装：在终端运行 python3 --version。

## 3. 基本数据类型

Python 有以下基本数据类型：
- int（整数）：如 42, -1, 0
- float（浮点数）：如 3.14, -0.5
- str（字符串）：如 "hello", 'world'
- bool（布尔值）：True 或 False
- list（列表）：如 [1, 2, 3]
- dict（字典）：如 {"name": "Alice", "age": 25}

## 4. 控制流

if-elif-else 用于条件判断。
for 循环用于遍历可迭代对象。
while 循环用于条件循环。
break 用于跳出循环，continue 用于跳过当前迭代。

## 5. 函数定义

使用 def 关键字定义函数。
函数可以有默认参数值。
使用 *args 接收任意数量的位置参数。
使用 **kwargs 接收任意数量的关键字参数。
lambda 表达式可以创建匿名函数。

## 6. 异常处理

使用 try-except-else-finally 结构。
常见的异常类型：ValueError, TypeError, KeyError, FileNotFoundError。
可以使用 raise 抛出自定义异常。
"""
    
    # 文档 2：API 开发指南
    doc2 = """# RESTful API 开发指南

## 1. 什么是 API

API（Application Programming Interface）是应用程序编程接口。
REST（Representational State Transfer）是一种架构风格。
RESTful API 使用 HTTP 方法进行资源操作：
- GET：获取资源
- POST：创建资源
- PUT：更新资源（全量）
- PATCH：更新资源（部分）
- DELETE：删除资源

## 2. HTTP 状态码

常用状态码：
- 200 OK：请求成功
- 201 Created：资源创建成功
- 400 Bad Request：请求参数错误
- 401 Unauthorized：未认证
- 403 Forbidden：无权限
- 404 Not Found：资源不存在
- 500 Internal Server Error：服务器内部错误

## 3. 认证方式

常见的 API 认证方式：
- API Key：在请求头或参数中传递密钥
- Bearer Token：在 Authorization 头中传递 JWT
- OAuth 2.0：授权码模式、客户端模式等
- Basic Auth：用户名密码的 Base64 编码

## 4. 请求与响应格式

请求通常使用 JSON 格式（Content-Type: application/json）。
响应也通常返回 JSON 格式。
一个典型的响应结构：
{
    "code": 200,
    "message": "success",
    "data": { ... }
}

## 5. 分页与过滤

分页参数：
- page：页码（从 1 开始）
- page_size：每页数量（默认 20）
过滤参数：
- keyword：关键词搜索
- sort_by：排序字段
- order：排序方向（asc/desc）

## 6. 限流与缓存

API 限流防止滥用，常见策略：
- 固定窗口：每分钟最多 N 次请求
- 滑动窗口：更平滑的限流
- 令牌桶：允许突发流量
缓存策略：
- Cache-Control 头
- ETag 条件请求
- Redis 缓存热点数据
"""
    
    # 文档 3：数据库知识
    doc3 = """# 数据库基础知识

## 1. 关系型数据库

关系型数据库使用 SQL 语言操作数据。
常见的关系型数据库：MySQL, PostgreSQL, SQLite, Oracle。
数据以表（Table）的形式存储，表由行（Row）和列（Column）组成。
主键（Primary Key）唯一标识每一行。
外键（Foreign Key）建立表之间的关联。

## 2. SQL 基础

SELECT 语句用于查询数据。
INSERT 语句用于插入数据。
UPDATE 语句用于更新数据。
DELETE 语句用于删除数据。
JOIN 用于关联多张表查询。
GROUP BY 用于分组聚合。
HAVING 用于过滤分组结果。
ORDER BY 用于排序结果。

## 3. 索引优化

索引可以加速查询，但会降低写入性能。
常见的索引类型：
- B-Tree 索引：适用于等值查询和范围查询
- 哈希索引：适用于等值查询
- 全文索引：适用于文本搜索
- 复合索引：多列组合索引
索引设计原则：
- 选择性高的列优先
- 遵循最左前缀原则
- 避免过多索引

## 4. 事务与并发

事务的 ACID 特性：
- Atomicity（原子性）：要么全部成功，要么全部回滚
- Consistency（一致性）：事务前后数据保持一致
- Isolation（隔离性）：并发事务互不干扰
- Durability（持久性）：提交后的数据永久保存
隔离级别：
- READ UNCOMMITTED：可能脏读
- READ COMMITTED：避免脏读
- REPEATABLE READ：避免不可重复读
- SERIALIZABLE：完全隔离

## 5. NoSQL 数据库

NoSQL 数据库适用于非结构化数据。
常见类型：
- 文档数据库：MongoDB, CouchDB
- 键值数据库：Redis, DynamoDB
- 列族数据库：Cassandra, HBase
- 图数据库：Neo4j, ArangoDB
NoSQL 的优势：高扩展性、灵活的数据模型。
"""
    
    # 写入文件
    docs = {
        "python_guide.md": doc1,
        "api_development.md": doc2,
        "database_basics.md": doc3,
    }
    
    for filename, content in docs.items():
        filepath = os.path.join(directory, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"  📝 创建示例文档: {filename}")


# ============================================================
# 第七部分：交互式问答循环
# ============================================================

def interactive_loop(documents: list):
    """
    交互式问答循环。
    用户可以持续提问，输入 quit/exit/退出 结束。
    """
    
    print("\n" + "=" * 60)
    print("💬 智能文档搜索助手已就绪！")
    print("=" * 60)
    print("提示：")
    print("  - 输入问题即可搜索文档并获取 AI 回答")
    print("  - 输入 'quit' 或 '退出' 结束对话")
    print("  - 输入 'docs' 查看已加载的文档列表")
    print("  - 输入 'search <关键词>' 只搜索不调用 AI")
    print("─" * 60)
    
    while True:
        try:
            query = input("\n👤 你：").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n👋 再见！")
            break
        
        if not query:
            continue
        
        # 退出命令
        if query.lower() in ('quit', 'exit', '退出', 'q'):
            print("👋 再见！")
            break
        
        # 查看文档列表
        if query.lower() == 'docs':
            print(f"\n📚 已加载 {len(documents)} 个文档段落：")
            for doc in documents:
                preview = doc.content[:60].replace('\n', ' ')
                print(f"  - {doc.source}#{doc.chunk_id}: {preview}...")
            continue
        
        # 纯搜索模式（不调用 AI）
        if query.lower().startswith('search '):
            keyword = query[7:].strip()
            print(f"\n🔍 搜索关键词：{keyword}")
            results = search_documents(documents, keyword, top_k=3)
            if results:
                for i, doc in enumerate(results, 1):
                    print(f"\n  [{i}] 来源：{doc.source}#{doc.chunk_id}")
                    print(f"      {doc.content[:200]}...")
            else:
                print("  未找到匹配内容。")
            continue
        
        # RAG 查询（检索 + AI 回答）
        rag_query(documents, query)


def demo_mode(documents: list):
    """
    自动演示模式：预设几个问题，自动展示 RAG 效果。
    """
    
    print("\n" + "=" * 60)
    print("🎯 自动演示模式")
    print("=" * 60)
    
    demo_questions = [
        "Python 有哪些基本数据类型？",
        "REST API 的认证方式有哪些？",
        "什么是数据库事务的 ACID 特性？",
        "如何优化数据库查询性能？",
    ]
    
    for i, question in enumerate(demo_questions, 1):
        print(f"\n{'━' * 60}")
        print(f"📝 演示问题 {i}/{len(demo_questions)}")
        print(f"{'━' * 60}")
        print(f"👤 用户：{question}")
        rag_query(documents, question)
        
        if i < len(demo_questions):
            input("\n按 Enter 继续下一个问题...")
    
    print("\n✅ 演示完成！")


# ============================================================
# 主程序入口
# ============================================================

def main():
    parser = argparse.ArgumentParser(description="智能文档搜索助手（RAG 入门案例）")
    parser.add_argument("--demo", action="store_true", help="运行自动演示模式")
    parser.add_argument("--index", type=str, default="docs", help="文档目录路径（默认：docs）")
    args = parser.parse_args()
    
    print("🚀 大模型 API 入门案例三：智能文档搜索（RAG）\n")
    
    doc_dir = args.index
    
    # 如果文档目录不存在，自动创建示例文档
    if not os.path.isdir(doc_dir):
        print(f"📁 文档目录 '{doc_dir}' 不存在，自动创建示例文档...\n")
        create_sample_docs(doc_dir)
        print()
    
    # 加载文档
    print(f"📚 正在加载文档目录：{doc_dir}")
    documents = load_documents(doc_dir)
    
    if not documents:
        print("❌ 未加载到任何文档，请检查目录。")
        sys.exit(1)
    
    # 运行演示或交互模式
    if args.demo:
        demo_mode(documents)
    else:
        interactive_loop(documents)


if __name__ == "__main__":
    main()
