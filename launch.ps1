# 法律AI助手启动脚本
$backendPath = "$PSScriptRoot\backend"
$frontendPath = "$PSScriptRoot\frontend"

# 启动后端服务
Write-Host "启动后端服务..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$backendPath'; .\venv\Scripts\python main.py" -WindowStyle Normal

Start-Sleep -Seconds 3

# 启动前端HTTP服务器
Write-Host "启动前端服务..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$frontendPath'; python -m http.server 3000" -WindowStyle Normal

Start-Sleep -Seconds 2

# 打开浏览器
Write-Host "打开浏览器..." -ForegroundColor Green
Start-Process "http://localhost:3000"

Write-Host "`n服务已启动！" -ForegroundColor Green
Write-Host "后端: http://localhost:8001" -ForegroundColor Cyan
Write-Host "前端: http://localhost:3000" -ForegroundColor Cyan
Write-Host "`n关闭 PowerShell 窗口即可停止服务" -ForegroundColor Yellow
