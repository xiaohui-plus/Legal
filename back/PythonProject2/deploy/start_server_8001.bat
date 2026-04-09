@echo off
REM 在8001端口启动法律AI服务器
REM 使用方法: 双击运行或在命令行执行 start_server_8001.bat

echo ========================================
echo 法律AI服务器启动脚本
echo ========================================
echo.

REM 设置环境变量
set SERVER_PORT=8001
set PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK=True

echo [1/3] 检查Python环境...
python --version
if errorlevel 1 (
    echo 错误: 未找到Python，请先安装Python
    pause
    exit /b 1
)

echo.
echo [2/3] 检查配置文件...
if not exist "config.yaml" (
    echo 错误: 未找到config.yaml配置文件
    pause
    exit /b 1
)

if not exist ".env" (
    echo 警告: 未找到.env文件，请确保环境变量已正确配置
)

echo.
echo [3/3] 启动服务器...
echo 服务地址: http://localhost:8001
echo API文档: http://localhost:8001/docs
echo 健康检查: http://localhost:8001/health
echo.
echo 按 Ctrl+C 停止服务器
echo ========================================
echo.

REM 启动服务器
python api/main.py

pause
