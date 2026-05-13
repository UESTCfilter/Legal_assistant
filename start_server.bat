@echo off
chcp 65001 >nul
cd /d "%~dp0\backend"
echo 正在启动法律AI助手后端服务...
echo 服务地址: http://localhost:8001
echo 按 Ctrl+C 停止服务
echo.
.\venv\Scripts\python.exe main.py
pause
