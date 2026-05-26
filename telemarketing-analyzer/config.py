# MiMo API 配置
API_BASE_URL = "https://token-plan-cn.xiaomimimo.com/anthropic"
API_KEY = os.environ.get("LLM_API_KEY", "")
MODEL_NAME = "mimo-v2.5"

# 服务配置
HOST = "127.0.0.1"
PORT = 5000
DEBUG = True

# 文件配置
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
UPLOAD_FOLDER = "uploads"
OUTPUT_FOLDER = "outputs"
ALLOWED_EXTENSIONS = {"csv", "xlsx", "xls", "pdf", "txt"}
