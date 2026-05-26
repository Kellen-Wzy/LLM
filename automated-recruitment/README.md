# ResumeAgent - 简历智能筛选系统

## 快速开始

### 环境要求
- Python 3.10+
- Node.js 16+
- npm 或 yarn

### 启动方式

**方式一：一键启动（Windows）**
```
双击 start.bat
```

**方式二：手动启动**

1. 启动后端服务
```bash
cd backend
pip install -r ../requirements.txt
python main.py
```

2. 启动前端服务（新终端）
```bash
cd frontend
npm install
npm run dev
```

3. 访问系统
- 前端界面: http://localhost:3000
- API 文档: http://localhost:8000/docs

## 功能特性

- **多格式支持**: PDF、DOCX、TXT、PNG、JPG
- **压缩包处理**: ZIP、RAR、7Z 自动解压
- **AI 智能提取**: 结构化简历信息提取
- **七维评分**: 简历美观度、技能匹配度、项目经历、工作经验、英语能力、个人评价、最高学历
- **结果导出**: Excel/CSV 格式导出

## 技术栈

- **后端**: Python + FastAPI + SQLite
- **前端**: Vue 3 + Element Plus + ECharts
- **AI**: MiMo API (LLM) + 火山引擎 API (OCR)

## 配置说明

配置文件位于 `config.env`，包含：
- MiMo API 配置（LLM 结构化提取 + 多模态识别）
- OCR 配置（火山引擎/豆包 API）
- 服务配置（端口、文件大小限制等）

## 目录结构

```
Automated-recruitment/
├── backend/                # 后端服务
│   ├── main.py            # FastAPI 入口
│   ├── config.py          # 配置加载
│   ├── database.py        # 数据库操作
│   ├── routers/           # API 路由
│   ├── services/          # 业务逻辑
│   ├── prompts/           # Prompt 模板
│   └── utils/             # 工具函数
├── frontend/              # 前端应用
│   ├── src/
│   │   ├── pages/         # 页面组件
│   │   ├── components/    # 公共组件
│   │   ├── api/           # API 封装
│   │   └── styles/        # 样式文件
│   └── package.json
├── uploads/               # 上传文件存储
├── exports/               # 导出文件存储
├── data/                  # 数据库文件
└── config.env             # 环境配置
```

## Redis 升级方案

当前使用 FastAPI BackgroundTasks 处理异步任务。如需升级为 Redis 方案：

```python
# 1. 安装依赖
pip install celery redis

# 2. 创建 celery_app.py
from celery import Celery
celery_app = Celery('resume_agent', broker='redis://localhost:6379/0')

# 3. 定义任务
@celery_app.task
def process_resumes(task_id: str, file_paths: list):
    # 处理逻辑
    pass

# 4. 修改路由调用方式
@router.post("/api/upload")
async def upload(files: List[UploadFile]):
    task_id = create_task()
    process_resumes.delay(task_id, file_paths)  # 异步调用
    return {"task_id": task_id}

# 5. 启动 Celery Worker
celery -A celery_app worker --loglevel=info
```
