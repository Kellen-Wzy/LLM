"""FastAPI 主入口"""

import sys
from pathlib import Path

# 添加 backend 目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent))

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from config import HOST, PORT, DEBUG, UPLOAD_DIR, EXPORT_DIR
from database import init_db, close_db
from routers import upload, tasks, results, export, email


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化数据库
    await init_db()
    print(f"数据库初始化完成")
    yield
    # 关闭时清理资源
    await close_db()
    print("数据库连接已关闭")


# 创建 FastAPI 应用
app = FastAPI(
    title="ResumeAgent - 简历智能筛选系统",
    description="集成 LLM 和 OCR 能力的简历自动化筛选系统",
    version="1.0.0",
    lifespan=lifespan
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发环境允许所有来源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件目录
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")
app.mount("/exports", StaticFiles(directory=str(EXPORT_DIR)), name="exports")

# 注册路由
app.include_router(upload.router, prefix="/api", tags=["上传"])
app.include_router(tasks.router, prefix="/api", tags=["任务"])
app.include_router(results.router, prefix="/api", tags=["结果"])
app.include_router(export.router, prefix="/api", tags=["导出"])
app.include_router(email.router, prefix="/api", tags=["邮件"])


@app.get("/")
async def root():
    """健康检查"""
    return {
        "name": "ResumeAgent",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/api/config")
async def get_config():
    """获取当前配置"""
    from config import (
        MIMO_MODEL, LLM_MAX_CONCURRENCY, LLM_REQUEST_TIMEOUT,
        MAX_FILE_SIZE_MB, MAX_FILES_PER_TASK, SUPPORTED_EXTENSIONS
    )
    return {
        "model": MIMO_MODEL,
        "max_concurrency": LLM_MAX_CONCURRENCY,
        "request_timeout": LLM_REQUEST_TIMEOUT,
        "max_file_size_mb": MAX_FILE_SIZE_MB,
        "max_files_per_task": MAX_FILES_PER_TASK,
        "supported_extensions": list(SUPPORTED_EXTENSIONS)
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=HOST, port=PORT, reload=DEBUG)
