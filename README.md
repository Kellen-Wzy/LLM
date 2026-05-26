# LLM 实战项目集

> 从入门到实战，涵盖大模型 API 调用、RAG、Agent、中间件等核心概念。

---

## 项目概览

```
llm-demo/
├── demos/                      ← 入门教程（4个循序渐进的案例）
├── automated-recruitment/      ← 简历智能筛选系统
├── telemarketing-analyzer/     ← 电话营销数据分析
└── customs-declaration/        ← 海关报关分析 Agent
```

---

## demos/ - 入门教程

从零开始理解大模型 API 的调用方式。

| 案例 | 文件 | 内容 |
|------|------|------|
| 01 | `01_curl_basic.sh` | 用 curl 调用 API，理解 HTTP 接口本质 |
| 02 | `02_python_stream.py` | Python 多轮对话 + 流式输出 |
| 03 | `03_rag_search.py` | RAG 文档搜索系统入门 |
| 04 | `04_langchain_middleware.py` | LangChain 中间件（PII、HITL、重试） |

**快速开始：**
```bash
cd demos
cp ../env.example.sh ../env.sh  # 编辑填入 API Key
source ../env.sh
bash 01_curl_basic.sh
```

---

## automated-recruitment/ - 简历智能筛选系统

基于 AI 的简历自动筛选，支持多格式上传、智能评分、结果导出。

**技术栈：** Vue 3 + FastAPI + SQLite

**核心功能：**
- 多格式支持：PDF、DOCX、TXT、PNG、JPG
- 压缩包处理：ZIP、RAR、7Z 自动解压
- AI 智能提取：结构化简历信息
- 七维评分：美观度、技能匹配、项目经历等
- 结果导出：Excel/CSV 格式

**快速开始：**
```bash
cd automated-recruitment
# 方式一：Windows 双击 start.bat
# 方式二：手动启动
cd backend && pip install -r ../requirements.txt && python main.py
cd frontend && npm install && npm run dev
```

---

## telemarketing-analyzer/ - 电话营销数据分析

上传通话数据，AI 自动分析并生成可视化报告。

**技术栈：** Flask + Matplotlib + AI API

**核心功能：**
- 文件解析：支持 CSV、Excel
- 数据统计：通话时长、转化率等
- AI 深度分析：话术评估、客户画像
- 图表生成：10+ 种可视化图表
- 报告导出：TXT、PDF、PPT 格式

**快速开始：**
```bash
cd telemarketing-analyzer
pip install -r requirements.txt
python app.py
# 访问 http://localhost:5000
```

---

## customs-declaration/ - 海关报关分析 Agent

上传报关单图片，自动识别商品信息并匹配 HS 编码。

**技术栈：** FastAPI + ChromaDB + 火山引擎 OCR + Mimo LLM

**核心流程：**
```
图片上传 → OCR识别 → 多模态理解 → RAG检索 → LLM综合判断 → 结构化输出
```

**核心功能：**
- 报关单 OCR 识别
- 多商品批量提取
- HS 编码智能匹配
- 人工修正回写知识库
- Excel 导出

**快速开始：**
```bash
cd customs-declaration/code
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --port 8001
# 访问 http://localhost:8001
```

---

## 环境配置

1. 复制环境变量模板：
```bash
cp env.example.sh env.sh
```

2. 编辑 `env.sh`，填入你的 API Key：
```bash
export LLM_API_KEY="your-api-key-here"
export LLM_BASE_URL="https://your-api-endpoint.com/anthropic"
```

3. 加载环境变量：
```bash
source env.sh
```

---

## 安全须知

1. **不要把 API Key 提交到公开仓库**
2. **不要把 Key 分享给他人**
3. Key 泄露后请立即到控制台重新生成
4. 本项目的 `env.sh` 已加入 `.gitignore`

---

## 技术栈汇总

| 技术 | 用途 |
|------|------|
| Python | 后端开发 |
| FastAPI / Flask | Web 框架 |
| Vue 3 | 前端框架 |
| ChromaDB | 向量数据库 |
| 火山引擎 OCR | 文字识别 |
| Mimo LLM | 大语言模型 |
| Matplotlib | 图表生成 |
| Pandas | 数据处理 |

---

## 常见问题

**Q: 如何获取 API Key？**
A: 访问你的 LLM 服务商控制台，创建 API Key。

**Q: 报错 "401 Unauthorized" 怎么办？**
A: 检查 API Key 是否正确设置。运行 `echo $LLM_API_KEY` 确认。

**Q: 如何更换模型？**
A: 在各项目的配置文件中修改模型名称。
