@echo off
chcp 65001 >nul 2>&1
:: 获取当前脚本所在目录（解决cd路径问题）
set "BAT_DIR=%~dp0"
set "FRONTEND_DIR=%BAT_DIR%frontend"

echo ==============================================
echo 正在启动后端服务 (chaoxing环境)
echo ==============================================
:: 激活conda环境并启动后端
call conda activate chaoxing
start cmd /k "cd /d %BAT_DIR% && echo 后端服务启动中... && python run_web.py"

echo ==============================================
echo 正在启动前端服务
echo ==============================================
:: 检查frontend文件夹是否存在
if not exist "%FRONTEND_DIR%" (
    echo 错误: 未找到frontend文件夹！路径：%FRONTEND_DIR%
    pause
    exit /b 1
)

:: 检查node_modules是否存在，不存在则安装依赖
if not exist "%FRONTEND_DIR%\node_modules" (
    echo 首次运行，安装前端依赖...
    cd /d "%FRONTEND_DIR%" && npm install
)
start cmd /k "cd /d %FRONTEND_DIR% && echo 启动前端服务... && npm run dev"

echo ==============================================
echo 后端和前端服务已启动！
echo 关闭此窗口不会影响已启动的服务
echo ==============================================
pause
