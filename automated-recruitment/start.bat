@echo off
echo ========================================
echo   ResumeAgent 简历智能筛选系统
echo ========================================
echo.
echo 启动说明:
echo   1. 后端服务: http://localhost:8000
echo   2. 前端界面: http://localhost:3000
echo   3. API 文档: http://localhost:8000/docs
echo.
echo 请分别在两个命令行窗口中运行:
echo   - start-backend.bat  (后端)
echo   - start-frontend.bat (前端)
echo.
echo 按任意键打开启动说明...
pause > nul

start cmd /k "start-backend.bat"
timeout /t 2 > nul
start cmd /k "start-frontend.bat"

echo.
echo 服务启动中，请稍候...
echo 后端启动后访问: http://localhost:3000
pause
