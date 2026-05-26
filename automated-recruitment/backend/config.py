"""配置管理模块 - 从环境变量加载配置"""

import os
from pathlib import Path
from dotenv import load_dotenv

# 加载 .env 文件
env_path = Path(__file__).parent.parent / "config.env"
load_dotenv(env_path)


# MiMo API 配置
MIMO_API_KEY = os.getenv("MIMO_API_KEY", "")
MIMO_BASE_URL = os.getenv("MIMO_BASE_URL", "https://token-plan-cn.xiaomimimo.com/anthropic")
MIMO_MODEL = os.getenv("MIMO_MODEL", "mimo-v2.5")

# OCR 配置（火山引擎）
OCR_API_KEY = os.getenv("OCR_API_KEY", "")
OCR_BASE_URL = os.getenv("OCR_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3")
OCR_ENDPOINT_ID = os.getenv("OCR_ENDPOINT_ID", "ep-20250124144553-8l824")

# 服务配置
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))
DEBUG = os.getenv("DEBUG", "true").lower() == "true"

# 文件存储配置
BASE_DIR = Path(__file__).parent.parent
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(BASE_DIR / "uploads")))
EXPORT_DIR = Path(os.getenv("EXPORT_DIR", str(BASE_DIR / "exports")))
DATABASE_PATH = BASE_DIR / "data" / "resume_agent.db"

MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "50"))
MAX_FILES_PER_TASK = int(os.getenv("MAX_FILES_PER_TASK", "200"))

# 并发控制
LLM_MAX_CONCURRENCY = int(os.getenv("LLM_MAX_CONCURRENCY", "5"))
LLM_REQUEST_TIMEOUT = int(os.getenv("LLM_REQUEST_TIMEOUT", "60"))
LLM_MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "3"))

# 邮件配置
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.qq.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "465"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_AUTH_CODE = os.getenv("SMTP_AUTH_CODE", "")
SMTP_FROM_NAME = os.getenv("SMTP_FROM_NAME", "ResumeAgent招聘系统")

# 支持的文件格式
SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".doc", ".txt", ".png", ".jpg", ".jpeg", ".bmp"}
ARCHIVE_EXTENSIONS = {".zip", ".rar", ".7z"}

# 确保目录存在
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
EXPORT_DIR.mkdir(parents=True, exist_ok=True)
DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
