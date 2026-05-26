# 海关报关分析Agent

上传报关单图片，自动识别商品信息并匹配HS编码，支持导出Excel和人工修正回写知识库。

## 项目结构

```
code/
├── backend/
│   ├── __init__.py
│   ├── requirements.txt      # Python依赖
│   ├── main.py               # FastAPI入口，3个API接口
│   ├── models.py             # Pydantic数据模型
│   ├── ocr_service.py        # 火山引擎OCR封装
│   ├── llm_service.py        # Mimo-2.5大模型调用（纯文本+多模态）
│   ├── rag_service.py        # ChromaDB向量检索 + 本地Embedding
│   ├── agent.py              # 核心流程编排
│   └── hs_data.py            # HS编码种子数据（25条）
├── frontend/
│   ├── index.html            # Vue 3 CDN单页应用
│   └── app.js                # 前端逻辑
├── uploads/                  # 上传文件暂存目录
├── chroma_data/              # ChromaDB持久化存储
├── README.md                 # 本文件
├── design.md                 # 项目开发文档
└── OCR接入文档.md             # 火山引擎OCR API文档
```

## 技术栈

| 模块       | 技术                          | 说明                          |
| :--------- | :---------------------------- | :---------------------------- |
| 后端框架   | Python FastAPI                | REST API服务                  |
| OCR        | 火山引擎视觉智能              | 识别报关单图片中的文字        |
| LLM        | 小米 Mimo-2.5                 | 多模态理解 + 综合判断         |
| Embedding  | shibing624/text2vec-base-chinese | 本地sentence-transformers  |
| 向量数据库 | ChromaDB                      | 持久化存储，支持相似度检索    |
| 前端       | Vue 3 CDN                     | 上传、可编辑表格、导出        |

## 环境要求

- Python >= 3.11
- pip

## 安装依赖

```bash
cd code
pip install -r backend/requirements.txt
```

首次安装会下载 PyTorch（约 120MB）和 Embedding 模型（约 400MB），请耐心等待。

## 启动服务

```bash
cd code
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8001
```

启动时会自动：
1. 加载本地 Embedding 模型（首次约 30 秒）
2. 将 25 条 HS 编码种子数据导入 ChromaDB

看到 `Application startup complete.` 即表示启动成功。

## 使用方式

1. 浏览器打开 `http://localhost:8001`
2. 点击或拖拽上传报关单图片（支持 JPG、PNG、BMP）
3. 点击「开始分析」，等待识别结果
4. 在可编辑表格中修改数据（品名、HS编码、税率等均可编辑）
5. 点击「导出Excel」下载结果
6. 点击「确认提交」将修正数据回写知识库

## API 接口

| 方法 | 路径       | 说明                       |
| :--- | :--------- | :------------------------- |
| POST | `/upload`  | 上传图片，返回结构化分析结果 |
| POST | `/export`  | 接收JSON数据，返回Excel文件 |
| POST | `/feedback`| 修正数据回写知识库           |

## 注意事项

- AK/SK 和 API Key 已硬编码在代码中，切勿上传到公开仓库
- Embedding 模型首次加载较慢，后续启动会使用缓存
- ChromaDB 数据持久化在 `chroma_data/` 目录，删除后需重新导入种子数据
- 火山引擎 OCR 仅支持图片，暂不支持 PDF
