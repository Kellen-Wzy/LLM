@echo off
echo ========================================
echo   ResumeAgent 前端启动
echo ========================================

cd /d "%~dp0\frontend"

echo [1/3] 检查 Node.js 环境...
node --version
if errorlevel 1 (
    echo 错误: 未找到 Node.js，请先安装 Node.js 16+
    pause
    exit /b 1
)

echo [2/3] 安装依赖...
call npm install

echo [3/3] 启动开发服务器...
echo 前端地址: http://localhost:3000
echo.
call npm run dev
