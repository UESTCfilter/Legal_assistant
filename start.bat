@echo off
chcp 65001 >nul
echo ========================================
echo      法律AI助手 - 启动脚本
echo ========================================
echo.

cd /d "%~dp0"

:: 启动后端服务
echo [1/2] 正在启动后端服务 (端口: 8001)...
start "后端服务" cmd /k "cd backend && .\venv\Scripts\python main.py"

timeout /t 3 /nobreak >nul

:: 启动前端服务
echo [2/2] 正在启动前端服务 (端口: 3000)...
start "前端服务" cmd /k "cd frontend && python -m http.server 3000"

timeout /t 2 /nobreak >nul

:: 打开浏览器
echo 正在打开浏览器...
start http://localhost:3000

echo.
echo ========================================
echo  服务已启动！
echo  前端: http://localhost:3000
echo  后端: http://localhost:8001
echo ========================================
echo.
echo 关闭命令行窗口即可停止服务
echo.
pause
