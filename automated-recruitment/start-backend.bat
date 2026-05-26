@echo off
echo ========================================
echo   ResumeAgent 后端启动
echo ========================================

cd /d "%~dp0"

echo [1/3] 检查 Python 环境...
python --version
if errorlevel 1 (
    echo 错误: 未找到 Python，请先安装 Python 3.10+
    pause
    exit /b 1
)

echo [2/3] 安装依赖...
cd backend
pip install -r ../requirements.txt -q

echo [3/3] 启动后端服务...
echo 服务地址: http://localhost:8000
echo API 文档: http://localhost:8000/docs
echo.
python main.py
